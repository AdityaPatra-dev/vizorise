"""
Vizorise TTS Engine
-------------------
Synthesizes narration audio for a SceneScript using Edge TTS + word_sync,
caching `audio.mp3`, `timings.json`, and `narration.hash` inside the scene's
incremental cache directory.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from src.audio.word_sync import SceneTimingTrack, WordTiming, synthesize_with_word_timings
from src.config import SceneScript, compute_content_hash, get_scene_dir


def get_audio_duration_sec(audio_path: Path) -> Optional[float]:
    """Return exact duration of an audio file in seconds via ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return float(result.stdout.strip())
    except (subprocess.CalledProcessError, ValueError, FileNotFoundError):
        return None


_PAUSE_RE = re.compile(r"(\[pause:\s*(\d+(?:\.\d+)?)\s*s?\])", re.IGNORECASE)


def parse_pause_segments(text: str) -> list[tuple[str, float]]:
    """Split narration into ('text', 0.0) and ('pause', seconds) segments."""
    parts = _PAUSE_RE.split(text)
    segments: list[tuple[str, float]] = []
    i = 0
    while i < len(parts):
        chunk = parts[i].strip()
        if chunk:
            segments.append(("text", 0.0) if False else (chunk, 0.0))
        if i + 2 < len(parts):
            sec = max(0.2, min(6.0, float(parts[i + 2])))
            segments.append(("__PAUSE__", sec))
            i += 3
        else:
            i += 1
    return segments


async def _synthesize_with_pauses(
    text: str,
    audio_path: Path,
    timings_path: Path,
    voice: str,
    fps: int,
) -> SceneTimingTrack:
    segments = parse_pause_segments(text)
    if not any(kind == "__PAUSE__" for kind, _ in segments):
        return await synthesize_with_word_timings(
            text=text,
            output_mp3=audio_path,
            output_timings_json=timings_path,
            voice=voice,
            fps=fps,
        )

    audio_path.parent.mkdir(parents=True, exist_ok=True)
    all_words: list[WordTiming] = []
    cum_ms = 0

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        part_files: list[Path] = []
        for idx, (content, pause_sec) in enumerate(segments):
            part_mp3 = tmp / f"part_{idx:03d}.mp3"
            if content == "__PAUSE__":
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-f", "lavfi",
                        "-i", "anullsrc=r=44100:cl=stereo",
                        "-t", f"{pause_sec:.2f}",
                        "-c:a", "libmp3lame", "-b:a", "128k",
                        str(part_mp3),
                    ],
                    capture_output=True,
                    check=True,
                )
                cum_ms += int(round(pause_sec * 1000))
                part_files.append(part_mp3)
            else:
                sub_timings = tmp / f"part_{idx:03d}.json"
                sub_track = await synthesize_with_word_timings(
                    text=content,
                    output_mp3=part_mp3,
                    output_timings_json=sub_timings,
                    voice=voice,
                    fps=fps,
                )
                for w in sub_track.words:
                    s_ms = w.start_ms + cum_ms
                    e_ms = w.end_ms + cum_ms
                    all_words.append(
                        WordTiming(
                            word=w.word,
                            start_ms=s_ms,
                            end_ms=e_ms,
                            start_frame=int(s_ms * fps / 1000.0),
                            end_frame=max(int(s_ms * fps / 1000.0) + 1, int(e_ms * fps / 1000.0)),
                        )
                    )
                dur = get_audio_duration_sec(part_mp3)
                cum_ms += int(round(dur * 1000)) if dur else sub_track.duration_ms
                part_files.append(part_mp3)

        concat_list = tmp / "concat.txt"
        concat_list.write_text(
            "\n".join(f"file '{p.resolve()}'" for p in part_files),
            encoding="utf-8",
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-f", "concat", "-safe", "0",
                "-i", str(concat_list),
                "-c:a", "libmp3lame", "-b:a", "128k",
                str(audio_path),
            ],
            capture_output=True,
            check=True,
        )

    track = SceneTimingTrack(
        scene_id=audio_path.parent.name,
        fps=fps,
        duration_ms=cum_ms,
        total_frames=max(1, int(cum_ms * fps / 1000.0)),
        words=all_words,
    )
    timings_path.write_text(json.dumps(track.model_dump(), indent=2), encoding="utf-8")
    return track


async def synthesize_scene_audio(
    script: SceneScript,
    output_root: Path,
    voice: str = "en-US-AndrewNeural",
    fps: int = 30,
    force: bool = False,
) -> tuple[Path, SceneTimingTrack]:
    """Synthesize or load cached MP3 + SceneTimingTrack for a SceneScript."""
    scene_dir = get_scene_dir(output_root, script.scene_id)
    audio_path = scene_dir / "audio.mp3"
    timings_path = scene_dir / "timings.json"
    hash_path = scene_dir / "narration.hash"

    expected_hash = compute_content_hash(f"{script.narration_script}|{voice}|{fps}")

    if (
        not force
        and audio_path.exists()
        and timings_path.exists()
        and hash_path.exists()
        and hash_path.read_text(encoding="utf-8").strip() == expected_hash
    ):
        dur = get_audio_duration_sec(audio_path)
        if dur and dur > 0:
            track = SceneTimingTrack.model_validate_json(
                timings_path.read_text(encoding="utf-8")
            )
            return audio_path, track

    track = await _synthesize_with_pauses(
        text=script.narration_script,
        audio_path=audio_path,
        timings_path=timings_path,
        voice=voice,
        fps=fps,
    )
    # Ensure total_frames reflects actual ffprobe duration if available
    actual_dur = get_audio_duration_sec(audio_path)
    if actual_dur and actual_dur > 0:
        actual_ms = int(round(actual_dur * 1000))
        if actual_ms > track.duration_ms:
            track.duration_ms = actual_ms
            track.total_frames = max(1, int(actual_dur * fps))
            timings_path.write_text(
                json.dumps(track.model_dump(), indent=2), encoding="utf-8"
            )

    hash_path.write_text(expected_hash, encoding="utf-8")
    (scene_dir / "script.json").write_text(
        script.model_dump_json(indent=2), encoding="utf-8"
    )
    return audio_path, track
