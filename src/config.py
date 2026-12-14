"""
Vizorise Core Data Contracts & Incremental Scene Cache Helpers
------------------------------------------------------------
Versioned Pydantic schemas connecting:
- VideoStyle & SceneStyleOverride (shared editorial visual identity)
- TopicKnowledgeBase (researched, source-grounded topic facts & mental models)
- SceneScript (short, visualizable narration segments)
- AnimationBeat (word-index anchored visual beats synced to WordTimingTrack)
- SceneSpec (lightweight creative brief + persistent element continuity)
- VideoPlan (top-level project manifest)
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class VideoStyle(BaseModel):
    """Global editorial design tokens shared across Manim and Remotion."""

    bg_color: str = "#1e1e1e"
    surface_color: str = "#262626"
    border_color: str = "#3a3a3a"
    text_primary: str = "#f3f4f6"
    text_muted: str = "#9ca3af"
    accent_primary: str = "#f59e0b"  # Warm amber highlight
    semantic_palette: dict[str, str] = Field(
        default_factory=lambda: {
            "q": "#38bdf8",
            "k": "#a855f7",
            "v": "#22c55e",
            "warn": "#ef4444",
        }
    )
    font_sans: str = "Inter"
    font_mono: str = "JetBrains Mono"


class SceneStyleOverride(BaseModel):
    """Optional per-scene style overrides without breaking global VideoStyle."""

    bg_color: Optional[str] = None
    accent_primary: Optional[str] = None
    extra_tokens: dict[str, str] = Field(default_factory=dict)

    def resolve(self, base: VideoStyle) -> VideoStyle:
        """Return a merged VideoStyle applying any non-null overrides."""
        data = base.model_dump()
        if self.bg_color is not None:
            data["bg_color"] = self.bg_color
        if self.accent_primary is not None:
            data["accent_primary"] = self.accent_primary
        return VideoStyle(**data)


class VerifiedClaim(BaseModel):
    """A factual claim grounded in a source or reference."""

    statement: str
    source: str = "general_knowledge"
    verified: bool = True


class TopicKnowledgeBase(BaseModel):
    """Structured, source-grounded knowledge for explaining a topic."""

    topic: str
    audience: str = "technical_curious"
    claims: list[VerifiedClaim] = Field(default_factory=list)
    mental_models: list[str] = Field(default_factory=list)
    analogies: list[str] = Field(default_factory=list)
    equations: list[str] = Field(default_factory=list)
    misconceptions: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)
    running_example: str = ""


class SceneScript(BaseModel):
    """Short, visualizable narration segment (~15-45s) produced before TTS."""

    scene_id: str
    order: int = Field(..., ge=1)
    title: str
    narration_script: str
    rough_visual_idea: str
    preferred_renderer: Optional[Literal["manim", "remotion"]] = None
    visual_cues: list[str] = Field(default_factory=list)


class PersistentElement(BaseModel):
    """Visual object (or tiny sub-object) with a stable identity across beats in a macro-scene."""

    element_id: str
    kind: str  # e.g., "matrix", "equation", "token_row", "card_grid", "axes", "text_callout", "packet", "badge"
    label: Optional[str] = None
    zone: str = "center"  # "top_left" | "top_right" | "left" | "center" | "right" | "bottom" | "full"
    parent_id: Optional[str] = None
    enter_word_index: Optional[int] = None
    exit_word_index: Optional[int] = None


class CameraMoment(BaseModel):
    """Smooth camera pan/zoom keyframe anchored to a frame or speaker word."""

    frame: int = Field(..., ge=0)
    scale: float = 1.0
    translate_x: float = 0.0
    translate_y: float = 0.0
    focus_element: Optional[str] = None
    intent: str = ""


class AnimationBeat(BaseModel):
    """Meaningful visual event anchored to exact word indices in a TTS segment."""

    beat_id: str
    segment_id: str
    timing_track_version: str = "1.0"
    word_index_start: int = Field(..., ge=0)
    word_index_end: int = Field(..., ge=0)
    start_frame: int = Field(..., ge=0)
    end_frame: int = Field(..., gt=0)
    active_elements: list[str] = Field(default_factory=list)
    exit_elements: list[str] = Field(default_factory=list)
    element_states: dict[str, str] = Field(default_factory=dict)
    element_slots: dict[str, str] = Field(default_factory=dict)  # "main" | "dock_tl" | "dock_tr" | "dock_bl" | "dock_br" | "dock_top" | "dock_left" | "dock_right" | "hidden"
    element_positions: dict[str, dict[str, float]] = Field(default_factory=dict)
    visual_intent: str

    @model_validator(mode="after")
    def _check_ranges(self) -> "AnimationBeat":
        if self.word_index_end < self.word_index_start:
            raise ValueError("word_index_end must be >= word_index_start")
        if self.end_frame < self.start_frame:
            raise ValueError("end_frame must be >= start_frame")
        return self


class SceneSpec(BaseModel):
    """Versioned creative brief + timed beats for a single macro-scene."""

    schema_version: str = "1.0"
    scene_id: str
    title: str
    objective: str
    visual_metaphor: str
    renderer: Literal["manim", "remotion"]
    archetype: Optional[str] = None  # e.g., "token_matrix_sim", "comparison_split", "formula_substitution", "editorial_quote"
    visual_payload: dict[str, Any] = Field(default_factory=dict)
    transition_in: Literal["cut", "camera_zoom", "morph", "fade"] = "fade"
    transition_out: Literal["cut", "camera_zoom", "morph", "fade"] = "fade"
    style_override: Optional[SceneStyleOverride] = None
    persistent_elements: list[PersistentElement] = Field(default_factory=list)
    camera_moments: list[CameraMoment] = Field(default_factory=list)
    duration_frames: int = Field(..., gt=0)
    fps: int = Field(default=30, gt=0)
    narration_hash: str = ""
    beats: list[AnimationBeat] = Field(min_length=1)
    render_status: Literal["SUCCESS", "DEGRADED", "FAILED"] = "SUCCESS"
    degraded_reason: Optional[str] = None


class VideoPlan(BaseModel):
    """Top-level manifest for a generated Vizorise video."""

    project_id: str
    topic: str
    audience: str
    fps: int = 30
    video_style: VideoStyle = Field(default_factory=VideoStyle)
    scripts: list[SceneScript] = Field(default_factory=list)
    scenes: list[SceneSpec] = Field(default_factory=list)


def compute_content_hash(text: str) -> str:
    """Return a short deterministic SHA-256 hex digest for cache invalidation."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def get_scene_dir(output_root: Path, scene_id: str) -> Path:
    """Return and create the per-scene artifact directory."""
    scene_dir = output_root / "scenes" / scene_id
    scene_dir.mkdir(parents=True, exist_ok=True)
    return scene_dir
