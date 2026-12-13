"""Unit tests for Vizorise contracts, word-index anchoring, and QA."""

import pytest

from src.audio.word_sync import SceneTimingTrack, WordTiming
from src.config import (
    AnimationBeat,
    PersistentElement,
    SceneScript,
    SceneSpec,
    SceneStyleOverride,
    VideoStyle,
)
from src.director.creative_director import _resolve_beat_frames
from src.qa.scene_qa import audit_scene_spec


def test_style_override_resolution():
    base = VideoStyle()
    override = SceneStyleOverride(accent_primary="#38bdf8")
    resolved = override.resolve(base)
    assert resolved.bg_color == "#1e1e1e"
    assert resolved.accent_primary == "#38bdf8"


def test_beat_word_index_resolution():
    words = [
        WordTiming(word=w, start_ms=i * 300, end_ms=(i + 1) * 300)
        for i, w in enumerate(["Every", "new", "token", "reads", "cached", "keys"])
    ]
    track = SceneTimingTrack(
        scene_id="s1", fps=30, duration_ms=2000, total_frames=60, words=words
    )
    beats = _resolve_beat_frames(
        [
            {
                "beat_id": "b1",
                "word_index_start": 0,
                "word_index_end": 2,
                "active_elements": ["kv_grid"],
                "element_states": {"kv_grid": "init"},
                "visual_intent": "Intro",
            },
            {
                "beat_id": "b2",
                "word_index_start": 3,
                "word_index_end": 5,
                "active_elements": ["kv_grid"],
                "element_states": {"kv_grid": "cached"},
                "visual_intent": "Read cache",
            },
        ],
        track,
        segment_id="s1",
    )
    assert len(beats) == 2
    assert beats[0].start_frame == 0
    assert beats[1].start_frame > beats[0].end_frame
    assert beats[1].end_frame == 59


def test_scene_qa_catches_unknown_element_and_overlap():
    spec = SceneSpec(
        scene_id="s1",
        title="Test",
        objective="Obj",
        visual_metaphor="Matrix",
        renderer="remotion",
        persistent_elements=[PersistentElement(element_id="grid", kind="matrix")],
        duration_frames=120,
        beats=[
            AnimationBeat(
                beat_id="b1",
                segment_id="s1",
                word_index_start=0,
                word_index_end=2,
                start_frame=0,
                end_frame=60,
                active_elements=["unknown_el"],
                visual_intent="Bad ref",
            ),
            AnimationBeat(
                beat_id="b2",
                segment_id="s1",
                word_index_start=3,
                word_index_end=5,
                start_frame=50,
                end_frame=119,
                active_elements=["grid"],
                visual_intent="Overlap",
            ),
        ],
    )
    errs = audit_scene_spec(spec)
    assert any("unknown element" in e for e in errs)
    assert any("overlaps" in e for e in errs)
