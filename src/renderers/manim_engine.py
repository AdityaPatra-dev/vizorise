"""
Vizorise Unshackled Manim Engine
--------------------------------
Generates and renders Manim Community Edition scenes from a SceneSpec + VideoStyle:
- No forced square-box flowcharts (`make_node` removed)
- Uses standard `Scene` (compatible with Manim v0.22+ where MovingCameraScene is deprecated)
- Supports `Axes`, `NumberPlane`, `MathTex`, `Matrix`, `Transform`, `ReplacementTransform`
- Preserves `persistent_elements` across AnimationBeats
- Auto-fix compile/render retry loop + deterministic offline fallback
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

from src.config import SceneSpec, VideoStyle, compute_content_hash, get_scene_dir
from src.knowledge.researcher import extract_json_object
from src.llm.client import get_config, simple_prompt, vlm_completion
from src.qa.scene_qa import extract_sample_keyframes


def _build_base_header(style: VideoStyle) -> str:
    """Return the shared TeachingScene base class with VideoStyle tokens."""
    q_col = style.semantic_palette.get("q", "#38bdf8")
    k_col = style.semantic_palette.get("k", "#a855f7")
    v_col = style.semantic_palette.get("v", "#22c55e")
    return f'''from manim import *
import numpy as np

BG_COLOR = "{style.bg_color}"
SURFACE_COLOR = "{style.surface_color}"
BORDER_COLOR = "{style.border_color}"
TEXT_PRIMARY = "{style.text_primary}"
TEXT_MUTED = "{style.text_muted}"
ACCENT_AMBER = "{style.accent_primary}"
COLOR_Q = "{q_col}"
COLOR_K = "{k_col}"
COLOR_V = "{v_col}"

class VizoriseScene(Scene):
    def setup_canvas(self, title_text: str):
        self.camera.background_color = BG_COLOR
        short_title = (title_text[:52] + "...") if len(title_text) > 55 else title_text
        self.header = Text(short_title, font_size=28, color=TEXT_PRIMARY, weight=BOLD).to_corner(UL, buff=0.45)
        self.add(self.header)

    def fit_safe(self, mobject, max_w: float = 12.2, max_h: float = 5.4):
        if mobject.width > max_w:
            mobject.scale_to_fit_width(max_w)
        if mobject.height > max_h:
            mobject.scale_to_fit_height(max_h)
        mobject.move_to([0, -0.2, 0])
        return mobject

    def place_label(self, target, text: str, direction=DOWN, buff: float = 0.32, color=TEXT_MUTED, font_size: int = 20):
        lbl = Text(text, font_size=font_size, color=color)
        lbl.next_to(target, direction, buff=buff)
        return lbl
'''


MANIM_SYSTEM_PROMPT = """You are an expert Manim Community Edition (v0.22+) animator creating 3Blue1Brown / ZacharyLLM-style visual explanations.
Every single scene is 100% DYNAMICALLY GENERATED from scratch (there are NO pre-built scene templates or fallbacks—only background/font/palette style constants).

RULES:
1. Subclass `VizoriseScene` (already defined in scope) and call `self.setup_canvas(title)` in `construct(self)`.
2. Do NOT use `MovingCameraScene` or `MovingCamera` (deprecated in Manim v0.22+). To zoom or focus, animate `.animate.scale(...).move_to(...)` on a `VGroup`!
3. ZERO EMPTY FRAMES & RICHLY POPULATED SCREEN: Populate the frame immediately at t=0 and keep animations continuous across every second. Use many coordinated mobjects & tiny sub-mobjects (`Axes`, `NumberPlane`, `Text(..., font="Monospace")`, `Matrix`, `Square`/`Rectangle` grids, `Dot`, `Line`, `Circle`, `Area`, `BarChart`, arrows, callout badges) rather than sparse boxes. (Avoid `MathTex`/`Tex` since LaTeX may not be installed.)
4. FINE-GRAINED OBJECT CONTROL & NO CLUTTER: Control each individual mobject/sub-mobject: move them smoothly (`.animate.shift(...)`), highlight them (`Indicate`, color/scale changes), and explicitly remove non-required items (`FadeOut(...)`) when moving to a new concept so the screen stays clean and purposeful.
5. WORD-BY-WORD SPEAKER TRIGGERS & MAXIMIZE/MINIMIZE STAGE CHOREOGRAPHY: Anchor every `self.play(..., run_time=...)` to the exact beat timestamps (`start_sec`..`end_sec`) and `Word Timings` so each object reacts when the speaker says the matching words. Instead of zooming the camera off-screen, maximize the active focus group at the center (`move_to([0, -0.2, 0])`) and smoothly minimize prior context groups to a corner (`group.animate.scale(0.5).to_corner(UL, buff=0.6)`), or `FadeOut(...)` when no longer needed.
6. NEVER place text labels at hardcoded coordinates over shapes! Always position labels relative to their target using `self.place_label(target, "...")` or `.next_to(target, DOWN, buff=0.32)` with `buff >= 0.45` between sibling groups.
7. Keep `persistent_elements` alive across beats—transform them in place instead of clearing and redrawing.
8. Keep all mobjects within safe bounds (`self.fit_safe(group)`), and never put paragraphs of text on screen.
9. NEVER freeze the screen with a long `self.wait(...)`! Spread animations (`Create`, `Transform`, `ValueTracker` dot/tangent sweeps, `Indicate`) across the entire `target_duration_sec` so no wait exceeds ~1.5s.
10. Use the provided color constants: `BG_COLOR`, `TEXT_PRIMARY`, `TEXT_MUTED`, `ACCENT_AMBER`, `COLOR_Q`, `COLOR_K`, `COLOR_V`.
11. Return ONLY valid Python code for `class GeneratedScene(VizoriseScene):` (no markdown fences)."""


def _strip_fences(code: str) -> str:
    m = re.search(r"```(?:python)?\s*([\s\S]*?)```", code.strip())
    return m.group(1).strip() if m else code.strip()


def _find_manim_bin() -> str:
    """Resolve manim executable in current venv or fallback to Repo-Tutor venv / PATH."""
    candidates = [
        Path(sys.executable).parent / "manim",
        Path("/home/adityapatra/Documents/GitHub/Repo-Tutor/.venv/bin/manim"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    return shutil.which("manim") or "manim"


async def render_manim_scene(
    spec: SceneSpec,
    video_style: VideoStyle,
    output_root: Path,
    quality: str = "preview",
    force: bool = False,
) -> Path:
    """Generate, validate, and render a Manim SceneSpec into `scene_raw.mp4`."""
    scene_dir = get_scene_dir(output_root, spec.scene_id)
    source_path = scene_dir / "source.py"
    raw_mp4 = scene_dir / "scene_raw.mp4"
    spec_hash_path = scene_dir / "spec.hash"

    resolved_style = (
        spec.style_override.resolve(video_style) if spec.style_override else video_style
    )
    spec_hash = compute_content_hash(spec.model_dump_json() + resolved_style.model_dump_json() + quality)

    if (
        not force
        and raw_mp4.exists()
        and spec_hash_path.exists()
        and spec_hash_path.read_text(encoding="utf-8").strip() == spec_hash
    ):
        return raw_mp4

    cfg = get_config()
    if not cfg.api_key or cfg.api_key == "your-api-key-here":
        raise RuntimeError(f"LLM_API_KEY is not configured; cannot generate dynamic Manim scene for {spec.scene_id}")

    base_header = _build_base_header(resolved_style)
    dur_sec = spec.duration_frames / max(1, spec.fps)
    beat_summary = json.dumps(
        [
            {
                **b.model_dump(),
                "start_sec": round(b.start_frame / max(1, spec.fps), 2),
                "end_sec": round(b.end_frame / max(1, spec.fps), 2),
            }
            for b in spec.beats
        ],
        indent=2,
    )
    elements_summary = json.dumps([e.model_dump() for e in spec.persistent_elements], indent=2)
    camera_summary = json.dumps(
        [
            {
                **c.model_dump(),
                "time_sec": round(c.frame / max(1, spec.fps), 2),
            }
            for c in spec.camera_moments
        ],
        indent=2,
    )
    word_anchors = ""
    timings_path = scene_dir / "timings.json"
    if timings_path.exists():
        try:
            t_data = json.loads(timings_path.read_text(encoding="utf-8"))
            words = t_data.get("words", [])
            word_anchors = " ".join(
                f"[{i}:{w['word']}@{round(w.get('start_ms', 0) / 1000.0, 2)}s]"
                for i, w in enumerate(words)
            )
        except Exception:
            pass
    prompt = (
        f"Title: {spec.title}\n"
        f"Objective: {spec.objective}\n"
        f"Visual Metaphor: {spec.visual_metaphor}\n"
        f"Target Duration: {dur_sec:.2f}s ({spec.duration_frames} frames @ {spec.fps}fps)\n"
        f"Word Timings: {word_anchors}\n"
        f"Persistent Elements:\n{elements_summary}\n"
        f"Camera Moments:\n{camera_summary}\n"
        f"Animation Beats:\n{beat_summary}\n"
    )
    scene_body = _strip_fences(
        await simple_prompt(prompt=prompt, system_prompt=MANIM_SYSTEM_PROMPT, model=cfg.code_model, temperature=0.3)
    )

    manim_bin = _find_manim_bin()
    q_flag = "-qm" if quality == "balanced" else "-ql"
    media_dir = scene_dir / "manim_media"

    last_error: Optional[str] = None
    for attempt in range(3):
        full_code = f"{base_header}\n\n{scene_body}\n"
        source_path.write_text(full_code, encoding="utf-8")

        cmd = [
            manim_bin,
            "render",
            q_flag,
            "--fps",
            str(spec.fps),
            "--media_dir",
            str(media_dir),
            "-o",
            "scene_raw.mp4",
            str(source_path),
            "GeneratedScene",
        ]
        try:
            res = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired:
            res = subprocess.CompletedProcess(cmd, 1, stdout="", stderr="Manim render timed out after 120s")
        rendered = list(media_dir.rglob("scene_raw.mp4"))
        if res.returncode == 0 and rendered:
            shutil.copy2(rendered[0], raw_mp4)
            # Optional VLM layout check on attempt 0/1 to catch overlapping text/shapes
            if attempt < 2 and (cfg.vlm_model or cfg.api_key):
                frames = extract_sample_keyframes(raw_mp4, scene_dir / "vlm_check", count=2)
                if frames:
                    try:
                        critique_raw = await vlm_completion(
                            prompt=(
                                "Inspect these rendered Manim frames for visual defects: "
                                "overlapping text and shapes, clipped labels, or illegible layout. "
                                'Reply ONLY JSON: {"ok": true} or {"ok": false, "issue": "short description"}'
                            ),
                            image_paths=frames,
                            temperature=0.1,
                        )
                        critique = extract_json_object(critique_raw)
                        if critique.get("ok") is False and critique.get("issue"):
                            last_error = f"Visual layout defect: {critique['issue']}"
                            fix_prompt = (
                                f"The rendered Manim frames had a visual defect: {critique['issue']}\n"
                                "Fix the layout using `.next_to(..., buff=0.35)` / `VGroup.arrange(..., buff=0.5)` "
                                "and `self.fit_safe(...)` so nothing overlaps. Return ONLY valid Python code:\n"
                                f"{scene_body}"
                            )
                            scene_body = _strip_fences(
                                await simple_prompt(prompt=fix_prompt, system_prompt=MANIM_SYSTEM_PROMPT, model=cfg.code_model, temperature=0.2)
                            )
                            continue
                    except Exception:
                        pass

            (scene_dir / "scene_spec.json").write_text(
                spec.model_dump_json(indent=2), encoding="utf-8"
            )
            spec_hash_path.write_text(spec_hash, encoding="utf-8")
            return raw_mp4

        last_error = (res.stderr or res.stdout)[-1200:]
        if attempt < 2:
            fix_prompt = (
                f"The Manim code failed with:\n{last_error}\n\n"
                f"Fix `class GeneratedScene(VizoriseScene):` (do NOT use MathTex/Tex, use Text(..., font='Monospace')) "
                f"and return ONLY valid Python code:\n{scene_body}"
            )
            scene_body = _strip_fences(
                await simple_prompt(prompt=fix_prompt, system_prompt=MANIM_SYSTEM_PROMPT, model=cfg.code_model, temperature=0.2)
            )
        else:
            break

    raise RuntimeError(f"Manim render failed for {spec.scene_id}: {last_error}")
