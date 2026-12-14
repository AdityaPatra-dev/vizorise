"""
Vizorise Video Composer
-----------------------
FFmpeg-based A/V muxing, loudness normalization, encoder probing,
and multi-scene concatenation with smooth crossfades and zero A/V drift.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List


def run_ffmpeg(cmd: List[str], description: str = "") -> None:
    """Execute an FFmpeg command with clear error reporting."""
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        if description:
            print(f"✓ {description}")
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e.stderr or e.stdout}")
        raise


ENCODERS: dict[str, list[tuple[str, list[str]]]] = {
    "h264": [
        ("h264_nvenc", ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-pix_fmt", "yuv420p"]),
        ("libx264", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p"]),
        ("libopenh264", ["-c:v", "libopenh264", "-b:v", "12M", "-pix_fmt", "yuv420p"]),
    ],
}


def _verify_encoder(args: list[str]) -> bool:
    try:
        res = subprocess.run(
            ["ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.1:r=30", *args, "-f", "null", "-"],
            capture_output=True,
            timeout=10,
            check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def pick_h264_encoder() -> list[str]:
    """Pick the fastest verified H.264 encoder on this machine."""
    try:
        out = subprocess.run(["ffmpeg", "-encoders"], capture_output=True, text=True, check=True).stdout
        for name, flags in ENCODERS["h264"]:
            if name in out and _verify_encoder(flags):
                return flags
    except Exception:
        pass
    return ["-c:v", "mpeg4", "-q:v", "4"]


def probe_duration_ms(media_path: Path, stream_type: str = "") -> int:
    """Probe duration in ms for a stream ('v' or 'a') or container."""
    try:
        cmd = ["ffprobe", "-v", "error"]
        if stream_type:
            cmd.extend(["-select_streams", f"{stream_type}:0", "-show_entries", "stream=duration"])
        else:
            cmd.extend(["-show_entries", "format=duration"])
        cmd.extend(["-of", "default=noprint_wrappers=1:nokey=1", str(media_path)])
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
        if out and out != "N/A":
            return max(500, int(float(out) * 1000))
    except Exception:
        pass
    if stream_type:
        return probe_duration_ms(media_path, "")
    return 1000


def probe_resolution(video_path: Path) -> tuple[int, int]:
    """Probe (width, height) of the first video stream."""
    try:
        out = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height",
                "-of", "csv=s=x:p=0", str(video_path),
            ],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        w_s, h_s = out.split("x", 1)
        return int(w_s), int(h_s)
    except Exception:
        return 1920, 1080


def mux_video_audio(video_path: Path, audio_path: Path, output_path: Path) -> None:
    """Mux video and audio at 1920x1080@30fps + AAC with matched A/V duration."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    audio_ms = probe_duration_ms(audio_path)
    video_ms = probe_duration_ms(video_path)
    target_sec = (audio_ms + 200) / 1000.0
    af_filter = f"loudnorm=I=-20:TP=-2.0:LRA=11,apad,atrim=0:{target_sec:.3f},asetpts=PTS-STARTPTS"

    vf_parts: list[str] = []
    if video_ms < audio_ms + 200:
        diff_sec = (audio_ms + 200 - video_ms) / 1000.0
        vf_parts.append(f"tpad=stop_mode=clone:stop_duration={diff_sec:.3f}")
    vf_parts.extend([
        "scale=1920:1080:force_original_aspect_ratio=decrease",
        "pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "fps=30",
        f"trim=0:{target_sec:.3f}",
        "setpts=PTS-STARTPTS",
        "format=yuv420p",
    ])
    vf_filter = ",".join(vf_parts)

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(audio_path),
        "-vf", vf_filter,
        *pick_h264_encoder(),
        "-af", af_filter,
        "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{target_sec:.3f}",
        str(output_path),
    ]
    run_ffmpeg(cmd, f"Muxed {video_path.name} + {audio_path.name}")


XFADE_MAP = {
    "slide": "slideleft",
    "wipe": "wipeleft",
    "smooth": "smoothleft",
    "camera_zoom": "smoothup",
    "fade": "fade",
}


def _pick_xfade(transitions: list[str] | None, idx: int) -> str:
    if transitions and idx - 1 < len(transitions):
        raw = (transitions[idx - 1] or "").lower()
        if raw in XFADE_MAP:
            return XFADE_MAP[raw]
    cycle = ["smoothleft", "wipeleft", "smoothup", "slideleft"]
    return cycle[(idx - 1) % len(cycle)]


def concat_videos(
    input_paths: List[Path],
    output_path: Path,
    fade: float = 0.25,
    transitions: list[str] | None = None,
) -> None:
    """Concatenate muxed scene MP4s with directional transitions and zero A/V drift."""
    if not input_paths:
        raise ValueError("concat_videos called with empty input_paths")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if len(input_paths) == 1:
        shutil.copy2(input_paths[0], output_path)
        print(f"✓ Copied single scene to {output_path.name}")
        return

    batch_size = 10
    if len(input_paths) > batch_size:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_root = Path(tmp_dir)
            intermediates: List[Path] = []
            for b_idx in range(0, len(input_paths), batch_size):
                chunk = input_paths[b_idx : b_idx + batch_size]
                chunk_out = tmp_root / f"batch_{b_idx // batch_size:03d}.mp4"
                concat_videos(chunk, chunk_out, fade=fade)
                intermediates.append(chunk_out)
            concat_videos(intermediates, output_path, fade=fade)
            return

    durations = [
        min(probe_duration_ms(p, "v"), probe_duration_ms(p, "a")) / 1000.0
        for p in input_paths
    ]
    if fade > 0 and all(d > fade * 2.2 for d in durations):
        try:
            cmd = ["ffmpeg", "-y"]
            for p in input_paths:
                cmd.extend(["-i", str(p.resolve())])
            target_w, target_h = probe_resolution(input_paths[0])
            filters: list[str] = []
            for i, d in enumerate(durations):
                filters.append(
                    f"[{i}:v]fps=30,scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                    f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                    f"settb=AVTB,trim=0:{d:.3f},setpts=PTS-STARTPTS,format=yuv420p[vin{i}]"
                )
                filters.append(f"[{i}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS[ain{i}]")

            v_prev = "vin0"
            a_prev = "ain0"
            cum_dur = durations[0]
            for idx in range(1, len(input_paths)):
                offset = max(0.05, cum_dur - fade)
                v_out = f"v{idx}"
                a_out = f"a{idx}"
                xfade_name = _pick_xfade(transitions, idx)
                filters.append(
                    f"[{v_prev}][vin{idx}]xfade=transition={xfade_name}:duration={fade}:offset={offset:.3f}[{v_out}]"
                )
                filters.append(f"[{a_prev}][ain{idx}]acrossfade=d={fade}[{a_out}]")
                v_prev, a_prev = v_out, a_out
                cum_dur = offset + durations[idx]

            cmd.extend([
                "-filter_complex", ";".join(filters),
                "-map", f"[{v_prev}]", "-map", f"[{a_prev}]",
                *pick_h264_encoder(),
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
                str(output_path),
            ])
            run_ffmpeg(cmd, f"Composed {len(input_paths)} scenes -> {output_path.name}")
            return
        except Exception as exc:
            print(f"⚠ xfade fallback to concat filter: {exc}")

    cmd = ["ffmpeg", "-y"]
    for p in input_paths:
        cmd.extend(["-i", str(p.resolve())])
    target_w, target_h = probe_resolution(input_paths[0])
    filters = []
    concat_inputs = []
    for i, d in enumerate(durations):
        filters.append(
            f"[{i}:v]fps=30,scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
            f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"trim=0:{d:.3f},setpts=PTS-STARTPTS,format=yuv420p[vc{i}]"
        )
        filters.append(f"[{i}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS[ac{i}]")
        concat_inputs.append(f"[vc{i}][ac{i}]")
    filters.append(f"{''.join(concat_inputs)}concat=n={len(input_paths)}:v=1:a=1[vout][aout]")
    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        *pick_h264_encoder(),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "192k",
        str(output_path),
    ])
    run_ffmpeg(cmd, f"Concatenated {len(input_paths)} scenes -> {output_path.name}")
