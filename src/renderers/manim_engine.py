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

from src.config import SceneSpec, VideoStyle, get_scene_dir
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

RULES:
1. Subclass `VizoriseScene` (already defined in scope) and call `self.setup_canvas(title)` in `construct(self)`.
2. Do NOT use `MovingCameraScene` or `MovingCamera` (deprecated in Manim v0.22+). To zoom or focus, animate `.animate.scale(...).move_to(...)` on a `VGroup`!
3. NEVER force explanations into generic square boxes with arrows. Use the best mathematical/visual representation: `Axes`, `NumberPlane`, `Text(..., font="Monospace")` for equations, `Matrix`, `Square`/`Rectangle` grids for token/attention matrices, `Transform`/`ReplacementTransform`, `Dot`, `Line`, `Circle`, `Area`, `BarChart`, etc. (Avoid `MathTex`/`Tex` since LaTeX may not be installed.)
4. NEVER place text labels at hardcoded coordinates over shapes! Always position labels relative to their target using `self.place_label(target, "...")` or `.next_to(target, DOWN, buff=0.32)` with `buff >= 0.45` between sibling groups.
5. Keep `persistent_elements` alive across beats—transform them in place instead of clearing and redrawing.
6. Keep all mobjects within safe bounds (`self.fit_safe(group)`), and never put paragraphs of text on screen.
7. NEVER freeze the screen with a long `self.wait(...)`! Spread animations (`Create`, `Transform`, `ValueTracker` dot/tangent sweeps, `Indicate`) across the entire `target_duration_sec` so no wait exceeds ~1.5s.
8. Use the provided color constants: `BG_COLOR`, `TEXT_PRIMARY`, `TEXT_MUTED`, `ACCENT_AMBER`, `COLOR_Q`, `COLOR_K`, `COLOR_V`.
9. Return ONLY valid Python code for `class GeneratedScene(VizoriseScene):` (no markdown fences)."""


def _strip_fences(code: str) -> str:
    m = re.search(r"```(?:python)?\s*([\s\S]*?)```", code.strip())
    return m.group(1).strip() if m else code.strip()


def _offline_manim_code(spec: SceneSpec) -> str:
    """High-craft deterministic Manim scene for KV Caching & general matrix/equation fallback."""
    dur_sec = max(4.0, spec.duration_frames / max(1, spec.fps))
    b1_dur = max(1.5, (spec.beats[0].end_frame - spec.beats[0].start_frame + 1) / spec.fps)
    b2_dur = max(1.5, dur_sec - b1_dur)

    if "kv" in spec.scene_id.lower() or "kv" in spec.title.lower() or "cach" in spec.objective.lower():
        return f'''class GeneratedScene(VizoriseScene):
    def construct(self):
        self.setup_canvas("{spec.title}")

        # Beat 1: Q, K, V token slices — K and V lock into cache, only new Q projects
        q_label = Text("Q (new token)", font_size=22, color=COLOR_Q).move_to([-4.2, 2.0, 0])
        k_label = Text("K cache", font_size=22, color=COLOR_K).move_to([0.0, 2.0, 0])
        v_label = Text("V cache", font_size=22, color=COLOR_V).move_to([4.0, 2.0, 0])

        q_row = VGroup(*[
            Square(side_length=0.38, color=COLOR_Q, fill_color=COLOR_Q, fill_opacity=0.65, stroke_width=1.5)
            for _ in range(6)
        ]).arrange(RIGHT, buff=0.06).next_to(q_label, DOWN, buff=0.35)

        def make_kv_grid(col, rows=5, cols=6):
            cells = VGroup(*[
                Square(
                    side_length=0.36,
                    color=col,
                    fill_color=col,
                    fill_opacity=0.28 if r < rows - 1 else 0.78,
                    stroke_width=1.2,
                )
                for r in range(rows) for _ in range(cols)
            ])
            cells.arrange_in_grid(rows=rows, cols=cols, buff=0.06)
            return cells

        k_grid = make_kv_grid(COLOR_K).next_to(k_label, DOWN, buff=0.35)
        v_grid = make_kv_grid(COLOR_V).next_to(v_label, DOWN, buff=0.35)
        cache_badge = Text("cached in HBM", font_size=18, color=ACCENT_AMBER).next_to(
            VGroup(k_grid, v_grid), DOWN, buff=0.3
        )

        top_group = VGroup(q_label, q_row, k_label, k_grid, v_label, v_grid, cache_badge)
        self.fit_safe(top_group)

        self.play(FadeIn(q_label), FadeIn(k_label), FadeIn(v_label), run_time=0.6)
        self.play(
            LaggedStart(*[FadeIn(c, scale=0.8) for c in k_grid], lag_ratio=0.02),
            LaggedStart(*[FadeIn(c, scale=0.8) for c in v_grid], lag_ratio=0.02),
            run_time=1.2,
        )
        self.play(FadeIn(q_row, shift=RIGHT * 0.3), FadeIn(cache_badge), run_time=0.7)
        if {b1_dur:.2f} > 2.6:
            self.wait({max(0.1, b1_dur - 2.5):.2f})

        # Beat 2: Shrink K/V cache up and reveal live KV cache memory substitution
        self.play(
            top_group.animate.scale(0.68).to_edge(UP, buff=1.05),
            run_time=0.9,
        )
        formula_sym = Text(
            "KV bytes/token = 2 × L × H_kv × d_h × b",
            font="Monospace",
            font_size=28,
            color=TEXT_PRIMARY,
        ).move_to([0, -1.15, 0])
        formula_num = Text(
            "2 × 32 × 8 × 128 × 2 = 128 KB / token",
            font="Monospace",
            font_size=30,
            color=ACCENT_AMBER,
            weight=BOLD,
        ).move_to([0, -2.05, 0])
        self.play(Write(formula_sym), run_time=1.0)
        self.play(TransformFromCopy(formula_sym, formula_num), run_time=0.9)
        rem = max(0.2, {b2_dur:.2f} - 3.0)
        self.wait(rem)
'''

    return f'''class GeneratedScene(VizoriseScene):
    def construct(self):
        self.setup_canvas("{spec.title}")
        axes = Axes(x_range=[-3, 3, 1], y_range=[0, 10, 2], x_length=8.5, y_length=4.6, axis_config={{"color": TEXT_MUTED}})
        curve = axes.plot(lambda x: x**2, x_range=[-2.8, 2.8], color=COLOR_Q, stroke_width=4)
        t = ValueTracker(-2.5)
        dot = always_redraw(lambda: Dot(axes.c2p(t.get_value(), t.get_value()**2), color=ACCENT_AMBER, radius=0.11))
        tangent = always_redraw(lambda: axes.plot(
            lambda x: 2 * t.get_value() * (x - t.get_value()) + t.get_value()**2,
            x_range=[t.get_value() - 1.1, t.get_value() + 1.1],
            color=ACCENT_AMBER,
            stroke_width=3,
        ))
        label = Text("{spec.visual_metaphor[:48]}", font_size=22, color=TEXT_PRIMARY).to_edge(DOWN, buff=0.45)
        self.play(Create(axes), run_time=1.0)
        self.play(Create(curve), FadeIn(label), run_time=1.4)
        self.add(dot, tangent)
        self.play(t.animate.set_value(0.0), run_time={max(2.0, dur_sec - 3.2):.2f}, rate_func=smooth)
        self.wait(0.8)
'''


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
    spec_hash = str(hash(spec.model_dump_json() + resolved_style.model_dump_json() + quality))

    if (
        not force
        and raw_mp4.exists()
        and spec_hash_path.exists()
        and spec_hash_path.read_text(encoding="utf-8").strip() == spec_hash
    ):
        return raw_mp4

    cfg = get_config()
    use_llm = bool(cfg.api_key and cfg.api_key != "your-api-key-here")
    base_header = _build_base_header(resolved_style)

    if use_llm:
        dur_sec = spec.duration_frames / max(1, spec.fps)
        beat_summary = json.dumps([b.model_dump() for b in spec.beats], indent=2)
        elements_summary = json.dumps([e.model_dump() for e in spec.persistent_elements], indent=2)
        prompt = (
            f"Title: {spec.title}\n"
            f"Objective: {spec.objective}\n"
            f"Visual Metaphor: {spec.visual_metaphor}\n"
            f"Target Duration: {dur_sec:.2f}s ({spec.duration_frames} frames @ {spec.fps}fps)\n"
            f"Persistent Elements:\n{elements_summary}\n"
            f"Animation Beats:\n{beat_summary}\n"
        )
        scene_body = _strip_fences(
            await simple_prompt(prompt=prompt, system_prompt=MANIM_SYSTEM_PROMPT, temperature=0.3)
        )
    else:
        scene_body = _offline_manim_code(spec)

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
            if use_llm and attempt < 2 and (cfg.vlm_model or cfg.api_key):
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
                                await simple_prompt(prompt=fix_prompt, system_prompt=MANIM_SYSTEM_PROMPT, temperature=0.2)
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
        if use_llm and attempt < 1:
            fix_prompt = (
                f"The Manim code failed with:\n{last_error}\n\n"
                f"Fix `class GeneratedScene(VizoriseScene):` (do NOT use MathTex/Tex, use Text(..., font='Monospace')) "
                f"and return ONLY valid Python code:\n{scene_body}"
            )
            try:
                scene_body = _strip_fences(
                    await simple_prompt(prompt=fix_prompt, system_prompt=MANIM_SYSTEM_PROMPT, temperature=0.2)
                )
            except Exception:
                scene_body = _offline_manim_code(spec)
        elif attempt == 1:
            scene_body = _offline_manim_code(spec)
        else:
            break

    raise RuntimeError(f"Manim render failed for {spec.scene_id}: {last_error}")
