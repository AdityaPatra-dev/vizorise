"""
Vizorise TTS Engine
-------------------
Synthesizes narration audio for a SceneScript using Edge TTS + word_sync,
caching `audio.mp3`, `timings.json`, and `narration.hash` inside the scene's
incremental cache directory.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Optional

from src.audio.word_sync import SceneTimingTrack, synthesize_with_word_timings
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

    track = await synthesize_with_word_timings(
        text=script.narration_script,
        output_mp3=audio_path,
        output_timings_json=timings_path,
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
