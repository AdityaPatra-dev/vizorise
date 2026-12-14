"""
Vizorise Objective Scene QA
---------------------------
Checks:
1. SceneSpec temporal & persistent-element integrity
2. Rendered MP4 stream integrity & A/V duration sync
3. Sampled keyframe extraction & blank-frame check (plus optional VLM check)
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

from src.composer.video_composer import probe_duration_ms
from src.config import SceneSpec, get_scene_dir


class QAReport(BaseModel):
    scene_id: str
    passed: bool
    render_status: str = "SUCCESS"
    degraded_reason: Optional[str] = None
    temporal_errors: list[str] = Field(default_factory=list)
    media_errors: list[str] = Field(default_factory=list)
    visual_warnings: list[str] = Field(default_factory=list)
    sampled_keyframes: list[str] = Field(default_factory=list)


def audit_scene_spec(spec: SceneSpec) -> list[str]:
    """Validate SceneSpec temporal beats and persistent element references."""
    errors: list[str] = []
    known_ids = {e.element_id for e in spec.persistent_elements}
    for idx, beat in enumerate(spec.beats):
        if beat.end_frame < beat.start_frame:
            errors.append(f"Beat {beat.beat_id} end_frame < start_frame")
        if beat.end_frame >= spec.duration_frames:
            errors.append(
                f"Beat {beat.beat_id} end_frame {beat.end_frame} >= duration_frames {spec.duration_frames}"
            )
        for el in beat.active_elements:
            if known_ids and el not in known_ids:
                errors.append(f"Beat {beat.beat_id} references unknown element {el!r}")
        for el in beat.exit_elements:
            if known_ids and el not in known_ids:
                errors.append(f"Beat {beat.beat_id} exits unknown element {el!r}")
        if idx > 0 and beat.start_frame <= spec.beats[idx - 1].end_frame:
            errors.append(f"Beat {beat.beat_id} overlaps previous beat")
    for m_idx, moment in enumerate(spec.camera_moments):
        if moment.frame >= spec.duration_frames:
            errors.append(
                f"CameraMoment {m_idx} frame {moment.frame} >= duration_frames {spec.duration_frames}"
            )
    return errors


def check_frame_visual_density(frame_path: Path, bg_rgb: tuple[int, int, int] = (30, 30, 30), tol: int = 6) -> float:
    """Return the fraction (0.0..1.0) of non-background pixels in a rendered PNG."""
    from PIL import Image
    import numpy as np

    arr = np.asarray(Image.open(frame_path).convert("RGB"), dtype=np.int16)
    diff = np.abs(arr - np.array(bg_rgb, dtype=np.int16)).max(axis=2)
    return float((diff > tol).mean())


def extract_sample_keyframes(mp4_path: Path, out_dir: Path, count: int = 3) -> list[Path]:
    """Extract evenly spaced keyframes from a rendered MP4 for visual inspection."""
    out_dir.mkdir(parents=True, exist_ok=True)
    dur_sec = max(1.0, probe_duration_ms(mp4_path, "v") / 1000.0)
    frames: list[Path] = []
    for i in range(count):
        ts = min(dur_sec - 0.1, (i + 0.5) * (dur_sec / count))
        frame_path = out_dir / f"keyframe_{i + 1:02d}.png"
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{max(0.0, ts):.2f}",
                "-i", str(mp4_path),
                "-frames:v", "1",
                str(frame_path),
            ],
            capture_output=True,
            check=False,
        )
        if frame_path.exists() and frame_path.stat().st_size > 0:
            frames.append(frame_path)
    return frames


def verify_rendered_scene(
    spec: SceneSpec,
    muxed_mp4: Path,
    output_root: Path,
    audio_path: Optional[Path] = None,
) -> QAReport:
    """Run full objective QA on a rendered, muxed scene MP4 and save qa_report.json."""
    scene_dir = get_scene_dir(output_root, spec.scene_id)
    temporal_errors = audit_scene_spec(spec)
    media_errors: list[str] = []
    visual_warnings: list[str] = []

    if not muxed_mp4.exists() or muxed_mp4.stat().st_size < 1024:
        media_errors.append(f"Missing or empty MP4: {muxed_mp4}")
        report = QAReport(
            scene_id=spec.scene_id,
            passed=False,
            temporal_errors=temporal_errors,
            media_errors=media_errors,
        )
        (scene_dir / "qa_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
        return report

    v_ms = probe_duration_ms(muxed_mp4, "v")
    a_ms = probe_duration_ms(muxed_mp4, "a")
    if abs(v_ms - a_ms) > 350:
        media_errors.append(f"A/V duration mismatch: video={v_ms}ms vs audio={a_ms}ms")
    if audio_path and audio_path.exists():
        src_a_ms = probe_duration_ms(audio_path)
        if abs(v_ms - src_a_ms) > 400:
            media_errors.append(f"Video duration {v_ms}ms drifts from TTS audio {src_a_ms}ms")

    keyframes = extract_sample_keyframes(muxed_mp4, scene_dir / "keyframes", count=3)
    if len(keyframes) < 2:
        media_errors.append("Failed to extract representative keyframes from rendered MP4")
    elif len({k.read_bytes() for k in keyframes}) == 1:
        media_errors.append("All sampled keyframes are byte-identical (frozen or blank scene)")
    else:
        for kf in keyframes:
            density = check_frame_visual_density(kf)
            if density < 0.015:
                media_errors.append(
                    f"Keyframe {kf.name} is nearly empty ({density * 100:.1f}% non-background pixels)"
                )

    if spec.render_status == "DEGRADED":
        visual_warnings.append(f"DEGRADED render: {spec.degraded_reason or 'fallback used'}")

    passed = not temporal_errors and not media_errors and spec.render_status != "FAILED"
    report = QAReport(
        scene_id=spec.scene_id,
        passed=passed,
        render_status=spec.render_status,
        degraded_reason=spec.degraded_reason,
        temporal_errors=temporal_errors,
        media_errors=media_errors,
        visual_warnings=visual_warnings,
        sampled_keyframes=[str(k) for k in keyframes],
    )
    (scene_dir / "qa_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    return report
