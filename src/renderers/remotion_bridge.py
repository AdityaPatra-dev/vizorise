"""
Vizorise Remotion Bridge (Archetypes + Level 3 Custom SVG Codegen)
------------------------------------------------------------------
Serializes a SceneSpec + VideoStyle into props JSON and renders via Remotion.
When `spec.archetype == "custom_svg"` and an LLM key is configured, generates
a bespoke React + inline SVG + lucide-react + @remotion/shapes TSX scene,
verifies it with `npx tsc --noEmit` (with auto-fix retry), and falls back to
the reliable `VizoriseScene` editorial archetypes if needed.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Optional

from src.config import SceneSpec, VideoStyle, compute_content_hash, get_scene_dir
from src.knowledge.researcher import extract_json_object
from src.llm.client import get_config, simple_prompt, vlm_completion
from src.qa.scene_qa import check_frame_visual_density, extract_sample_keyframes

REMOTION_DIR = Path(__file__).resolve().parents[2] / "remotion"
ACTIVE_CUSTOM_TSX = REMOTION_DIR / "src" / "generated" / "ActiveCustomScene.tsx"

DEFAULT_CUSTOM_PLACEHOLDER = """import React from "react";
import { DEFAULT_STYLE, VizoriseSceneProps } from "../design/tokens";
import { EditorialBackdrop } from "../illustrations/EditorialKit";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  const style = { ...DEFAULT_STYLE, ...(props.style || {}) };
  return (
    <EditorialBackdrop style={style}>
      <div />
    </EditorialBackdrop>
  );
};
"""

CUSTOM_TSX_SYSTEM_PROMPT = """You are an elite motion-graphics engineer creating ZacharyLLM-style 1920x1080 dark-editorial explainer scenes in Remotion (React + TypeScript + inline SVG).
Every single scene is 100% DYNAMICALLY GENERATED from scratch (there are NO pre-built scene templates or fallbacks—only global background/font style tokens and composable primitives).

AVAILABLE IMPORTS (use ONLY these):
- `import React from "react";`
- `import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";`
- `import { CameraViewport, StageSlot } from "../components/CameraViewport";`
- `import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";`
- `import { EditorialBackdrop, EditorialSpreadLayout, ArchitecturalStack, LayerCard, HatchedBar, UnitGrid, LegendPill, FlowConnector, CodeWindow, DataTableCard, DatabaseCylinder, LoadBalancerNode, RingGauge, AnimatedWire, StepperPills, SharedStoreBar, AnnotatedFormula, ScatterPlot, BarSeries, PersonAtDesk, DeviceMockup, ServerRack, BalanceScale, GaugeMeter } from "../illustrations/EditorialKit";`
- `import { evolvePath } from "@remotion/paths";` (optional, for animating SVG stroke drawing)
- `import { Circle, Rect, Triangle } from "@remotion/shapes";` (optional)
- `import { Cpu, Database, Server, Zap, Layers, ArrowRight, CheckCircle2, AlertTriangle, Cloud, HardDrive } from "lucide-react";` (any standard lucide-react icon)

EXACT EDITORIALKIT PROP SIGNATURES (NEVER invent unknown props like x, y, cols, rows):
- `EditorialBackdrop`: `{ title?, badge?, footerLeft?, footerRight?, progress?, style?, children }`
- `EditorialSpreadLayout`: `{ left?, center?, right?, children?, leftTitle?, centerTitle?, rightTitle?, showConnectors?, bordered?, style? }`
- `UnitGrid`: `{ total: number, active: number, columns?: number, color?: string, shape?: "square"|"circle", size?: number }`
- `HatchedBar`: `{ label: string, valueLabel: string, subCaption?: string, fillRatio: number, color?: string, maxWidth?: number }`
- `LegendPill`: `{ label: string, color?: string, active?: boolean }`
- `FlowConnector`: `{ label?: string, color?: string, direction?: "right"|"down", width?: number }`
- `CodeWindow`: `{ filename?: string, lines: { num: number, code: string, highlight?: boolean }[], activeLine?: number, width?: number, style? }`
- `DataTableCard`: `{ badge: string, headers: string[], rows: { cells: string[], active?: boolean, dim?: boolean }[], accent?: string, width?: number, style? }`
- `AnnotatedFormula`: `{ title?: string, latex: string, annotations?: { label: string, color?: string }[], activeAnnotationIdx?: number, resultLine?: string, width?: number, style? }`
- `ScatterPlot`: `{ points: { x: number, y: number }[], xMax?, yMax?, xLabel?, yLabel?, line?: { m: number, b: number, label?, color? }, showErrorSquares?, errorColor?, callout?, pointRevealProgress?, lineDrawProgress?, squareOpacity?, width?, height? }`
- `BarSeries`: `{ values: number[], threshold?, thresholdLabel?, caption?, color?, growProgress?, width?, height? }`
- `AnimatedWire`: `{ d: string, color?: string, frame: number, packetLabel?, packetColor?, packetStartFrame?, packetEndFrame?, repeatFrames?, dashed? }`
- `RingGauge`: `{ value: number, readout: string, label: string, previousReadout?, color? }`
- `StepperPills`: `{ steps: { num: number, label: string }[], activeIndex: number, accent? }`
- `SharedStoreBar`: `{ storeName: string, keyValue: string, caption?, accent? }`
- `ServerRack`: `{ powered?, label?, load? }`, `DatabaseCylinder`: `{ label?, cpuPercent?, width? }`, `LoadBalancerNode`: `{ label?, active? }`, `BalanceScale`: `{ leftLabel, leftValue, rightLabel, rightValue, tilt? }`, `GaugeMeter`: `{ value, readout, maxLabel?, subtitle? }`
- `StageSlot`: `{ keyframes: { frame: number, slot: "main"|"dock_tl"|"dock_tr"|"dock_bl"|"dock_br"|"dock_top"|"dock_left"|"dock_right"|"hidden" }[], children }`
- `CameraViewport`: `{ children }` (safe full-frame wrapper)

STRICT DESIGN & SAFETY RULES:
1. SINGLE-FILE TSX ONLY (<150 lines): Your response MUST begin directly with `import React from "react";` — NO prose, NO markdown, NO `Video` component, NO `./components/...` or `../components/...` imports (ONLY `../components/CameraViewport` exists!).
2. NAMED EXPORT & THEME VARIABLE: Use `export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => { ... };` (NEVER `export default`). Inside it, write `const theme = { ...DEFAULT_STYLE, ...(props.style || {}) };`. CRITICAL: `EditorialBackdrop`, `EditorialSpreadLayout`, `CodeWindow`, `DataTableCard`, and `AnnotatedFormula` have `style?: VideoStyleTokens` (NOT CSS!) — pass ONLY `style={theme}` (or omit `style`), NEVER pass CSS (`gap`, `padding`, `color`, `backgroundColor`, `display`, `position`) to their `style` prop! Use `theme.font_sans` / `theme.font_mono` / `theme.font_serif` (NEVER `theme.fontFamily`), and read `props.visual_payload` for extra payload fields (NEVER `props.max_comparisons` or `props.wordIndex`).
3. COHESIVE STAGE CHOREOGRAPHY (NO VERTICAL OVERFLOW, NO OVERLAPPING CARDS):
   - Always render `<EditorialBackdrop title={props.title} progress={frame / Math.max(1, props.duration_frames)} style={theme}>` so the title & progress bar sit cleanly at the top and are NEVER clipped!
   - Wrap each major visual block in `<StageSlot keyframes={[{ frame: 0, slot: "main" }, ...]}>` inside `<CameraViewport>` (or use `EditorialSpreadLayout` with `left={...}`, `center={...}`, `right={...}`, `bordered={false}`). Never scatter overlapping `position: "absolute"` cards or stack 3+ tall blocks vertically!
   - For custom arrays, pointers, brackets, or diagrams, use a crisp inline `<svg viewBox="0 0 1200 480" style={{ width: "100%", height: "auto" }}>` with **8-14 readable labeled elements** (NEVER draw >20 tiny boxes or 10,000px-wide tapes!). NEVER put an opaque `backgroundColor` on an `<AbsoluteFill>` inside `<EditorialBackdrop>`.
4. COLOR & VISUAL QUALITY: STRICTLY stay in the dark editorial palette (`#1e1e1e` canvas, `#222428`/`#262626` cards, `#3a3d42` borders, `#f3f4f6` primary text, `#9ca3af` muted text, `#f59e0b` amber active highlight, `#60a5fa`/`#38bdf8` blue curves, `#8b5cf6` purple loss/error, `#22c55e` green). NEVER render bright red/rainbow pixel heatmaps or white backgrounds!
5. ZERO EMPTY FRAMES, LEGIBLE SCALE & ALGORITHMIC FIDELITY: Frame 0 MUST already display the main visual anchor. Keep `UnitGrid` `total <= 32` (`columns >= 8`, `size >= 24`), `BarSeries` `width >= 480`, `AnnotatedFormula` `width >= 480`, `ScatterPlot` `width >= 460`, and text `>= 22px`. Keep the main visual anchor visible across `0..props.duration_frames - 1`. When animating algorithms (e.g. binary search), animate the **exact state transitions** (e.g. array tiles with `low`, `mid`, `high` markers where only ONE bound updates per step: `low = mid + 1` or `high = mid - 1` and the discarded half dims out—never merge `low` and `high` symmetrically into the middle).
6. FINE-GRAINED OBJECT LIFECYCLE & NO CLUTTER: Control every tiny object (`element_id`) individually using its `enter_word_index` / `exit_word_index` and `exit_elements` from `beats`, while keeping the main visual anchor alive across the scene so the screen never goes blank.
7. WORD-BY-WORD SPEAKER TRIGGERS: Every object, label, highlight, packet, curve, or state change MUST be triggered at the exact `start_frame` / `end_frame` of the speaker's `Word Timings` and `Animation Beats` so every spoken word/phrase is visually reflected on screen at the exact moment it is spoken.
8. MAXIMIZE / MINIMIZE-TO-CORNER CHOREOGRAPHY (NO BLIND ZOOMING): Never zoom/pan a camera off-screen! Instead, use `<StageSlot keyframes={...}>` driven by `element_slots` from `Animation Beats`: keep the current focus object maximized in `"main"`, smoothly minimize prior context to a corner/side (`"dock_tl"`, `"dock_tr"`, `"dock_bl"`, `"dock_br"`, `"dock_left"`, `"dock_right"`), and transition finished items to `"hidden"`.
9. NEVER use raw `interpolate()`—always use `safeInterpolate(frame, startFrame, endFrame, outStart, outEnd)` so frame ranges never crash, and NEVER fetch external URLs or images.
10. Return ONLY valid TypeScript/TSX code (no markdown fences)."""


def _strip_tsx_fences(raw: str) -> str:
    fences = re.findall(r"```(?:tsx|typescript|ts|jsx)?\s*([\s\S]*?)```", raw.strip())
    code = max(fences, key=len).strip() if fences else raw.strip()
    idx = code.find("import ")
    if idx > 0:
        code = code[idx:]
    # Strip hallucinated local imports
    code = re.sub(r'^import\s+.*?(?:\./Video|\./generated/ActiveCustomScene).*?\n', '', code, flags=re.MULTILINE)
    code = re.sub(r'from\s+["\']\.\.?/components/(?!CameraViewport)[^"\']+["\']', 'from "../illustrations/EditorialKit"', code)
    if "export const ActiveCustomScene" not in code and "export { ActiveCustomScene" not in code:
        code = re.sub(r"export\s+default\s+function\s+ActiveCustomScene", "export const ActiveCustomScene = function ActiveCustomScene", code)
        code = re.sub(r"export\s+default\s+ActiveCustomScene\s*;?", "export { ActiveCustomScene };", code)
        if "ActiveCustomScene" not in code:
            m_def = re.search(r"export\s+default\s+([A-Za-z_]\w*)", code)
            m_named = re.search(r"export\s+(?:const|function)\s+([A-Za-z_]\w*)", code)
            target_sym = m_def.group(1) if m_def else (m_named.group(1) if m_named else None)
            if target_sym:
                code += f"\nexport const ActiveCustomScene = {target_sym};\n"
    return code.strip()


def _run_tsc() -> tuple[bool, str]:
    res = subprocess.run(
        ["npx", "tsc", "--noEmit"],
        cwd=str(REMOTION_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    return res.returncode == 0, (res.stdout + "\n" + res.stderr).strip()


async def _generate_verified_custom_tsx(
    spec: SceneSpec,
    scene_dir: Path,
) -> bool:
    """Generate and typecheck a custom TSX scene into ActiveCustomScene.tsx."""
    cfg = get_config()
    if not cfg.api_key or cfg.api_key == "your-api-key-here":
        return False

    beats_json = json.dumps([b.model_dump() for b in spec.beats], indent=2)
    elements_json = json.dumps([e.model_dump() for e in spec.persistent_elements], indent=2)
    camera_json = json.dumps([c.model_dump() for c in spec.camera_moments], indent=2)
    timings_path = scene_dir / "timings.json"
    narration_text = ""
    script_path = scene_dir / "script.json"
    if script_path.exists():
        try:
            narration_text = json.loads(script_path.read_text(encoding="utf-8")).get("narration_script", "")
        except Exception:
            pass
    word_anchors = ""
    if timings_path.exists():
        try:
            t_data = json.loads(timings_path.read_text(encoding="utf-8"))
            words = t_data.get("words", [])
            fps_val = int(t_data.get("fps") or spec.fps or 30)
            anchors = []
            for i, w in enumerate(words):
                sf = w.get("start_frame")
                ef = w.get("end_frame")
                if sf is None:
                    sf = int(int(w.get("start_ms", 0)) * fps_val / 1000.0)
                if ef is None:
                    ef = max(sf + 1, int(int(w.get("end_ms", 0)) * fps_val / 1000.0))
                anchors.append(f"[{i}:{w['word']}@f{sf}-{ef}]")
            word_anchors = " ".join(anchors)
        except Exception:
            pass

    prompt = (
        f"Title: {spec.title}\n"
        f"Objective: {spec.objective}\n"
        f"Visual Metaphor: {spec.visual_metaphor}\n"
        f"Duration: {spec.duration_frames} frames @ {spec.fps}fps\n"
        f"Narration: {narration_text}\n"
        f"Word Timings: {word_anchors}\n"
        f"Persistent Elements (with zone, parent_id, enter/exit word index):\n{elements_json}\n"
        f"Camera Moments:\n{camera_json}\n"
        f"Animation Beats:\n{beats_json}\n"
        f"Extra Payload: {json.dumps(spec.visual_payload)}\n\n"
        "Create a bespoke, richly populated, continuously animated Remotion TSX scene where every frame is populated, "
        "every tiny object is individually controlled & timed to the speaker's words, non-required items exit cleanly, "
        "and <CameraViewport> executes the camera moments."
    )

    try:
        tsx_code = _strip_tsx_fences(
            await simple_prompt(prompt=prompt, system_prompt=CUSTOM_TSX_SYSTEM_PROMPT, temperature=0.35)
        )
    except Exception as exc:
        print(f"⚠ [custom_svg] LLM call failed: {exc}")
        return False

    for attempt in range(3):
        ACTIVE_CUSTOM_TSX.write_text(tsx_code, encoding="utf-8")
        ok, tsc_err = _run_tsc()
        if ok:
            (scene_dir / "Scene.tsx").write_text(tsx_code, encoding="utf-8")
            return True
        print(f"⚠ [custom_svg] tsc attempt {attempt + 1} failed:\n{tsc_err[:500]}")
        if attempt < 2:
            fix_prompt = (
                f"TypeScript compilation failed with:\n{tsc_err[:1500]}\n\n"
                f"Fix `ActiveCustomScene` and return ONLY valid TSX:\n{tsx_code}"
            )
            try:
                tsx_code = _strip_tsx_fences(
                    await simple_prompt(prompt=fix_prompt, system_prompt=CUSTOM_TSX_SYSTEM_PROMPT, temperature=0.15)
                )
            except Exception:
                break

    ACTIVE_CUSTOM_TSX.write_text(DEFAULT_CUSTOM_PLACEHOLDER, encoding="utf-8")
    return False


async def render_remotion_scene(
    spec: SceneSpec,
    video_style: VideoStyle,
    output_root: Path,
    quality: str = "preview",
    force: bool = False,
) -> Path:
    """Render a Remotion SceneSpec into `scene_raw.mp4` with incremental caching."""
    scene_dir = get_scene_dir(output_root, spec.scene_id)
    props_path = scene_dir / "remotion_props.json"
    raw_mp4 = scene_dir / "scene_raw.mp4"
    spec_hash_path = scene_dir / "spec.hash"

    resolved_style = (
        spec.style_override.resolve(video_style) if spec.style_override else video_style
    )
    props_payload = {
        "scene_id": spec.scene_id,
        "title": spec.title,
        "objective": spec.objective,
        "visual_metaphor": spec.visual_metaphor,
        "archetype": "custom_svg",
        "visual_payload": spec.visual_payload,
        "duration_frames": spec.duration_frames,
        "fps": spec.fps,
        "style": resolved_style.model_dump(),
        "beats": [b.model_dump() for b in spec.beats],
        "persistent_elements": [e.model_dump() for e in spec.persistent_elements],
        "camera_moments": [c.model_dump() for c in spec.camera_moments],
    }
    props_json = json.dumps(props_payload, indent=2)
    spec_hash = compute_content_hash(props_json + quality)

    if (
        not force
        and raw_mp4.exists()
        and spec_hash_path.exists()
        and spec_hash_path.read_text(encoding="utf-8").strip() == spec_hash
    ):
        return raw_mp4

    props_path.write_text(props_json, encoding="utf-8")
    (scene_dir / "scene_spec.json").write_text(
        spec.model_dump_json(indent=2), encoding="utf-8"
    )

    comp_id = "VizoriseCustomScene"
    custom_ok = await _generate_verified_custom_tsx(spec, scene_dir)
    if not custom_ok:
        raise RuntimeError(f"Dynamic custom TSX generation/typecheck failed for {spec.scene_id}")

    cfg = get_config()
    scale = "0.75" if quality == "preview" else "1"
    cmd = [
        "npx",
        "remotion",
        "render",
        "src/index.ts",
        comp_id,
        str(raw_mp4.resolve()),
        f"--props={props_path.resolve()}",
        f"--scale={scale}",
        "--overwrite",
    ]
    try:
        res = subprocess.run(
            cmd,
            cwd=str(REMOTION_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0 or not raw_mp4.exists():
            err = (res.stderr or res.stdout)[-1500:]
            raise RuntimeError(f"Remotion render failed for {spec.scene_id}: {err}")

        # Deterministic pixel-density check + optional VLM check on sampled keyframes
        vlm_frames = extract_sample_keyframes(raw_mp4, scene_dir / "vlm_check", count=3)
        low_density_issues = [
            f"{kf.name} has only {check_frame_visual_density(kf) * 100:.1f}% non-background pixels"
            for kf in vlm_frames
            if check_frame_visual_density(kf) < 0.015
        ]
        defect_issue: Optional[str] = (
            f"Frames are nearly empty/blank ({'; '.join(low_density_issues)}). Populate the entire 1920x1080 canvas with large, legible components across all frames."
            if low_density_issues
            else None
        )
        if not defect_issue and vlm_frames and (cfg.vlm_model or cfg.api_key):
            try:
                critique_raw = await vlm_completion(
                    prompt=(
                        "Inspect these rendered Remotion frames for visual defects: "
                        "empty/blank screen, overlapping text and shapes, clipped labels, or static clutter. "
                        'Reply ONLY JSON: {"ok": true} or {"ok": false, "issue": "short description"}'
                    ),
                    image_paths=vlm_frames,
                    temperature=0.1,
                )
                critique = extract_json_object(critique_raw)
                if critique.get("ok") is False and critique.get("issue"):
                    defect_issue = str(critique["issue"])
            except Exception:
                pass
        if defect_issue:
            scene_tsx_path = scene_dir / "Scene.tsx"
            if scene_tsx_path.exists():
                prev_tsx = scene_tsx_path.read_text(encoding="utf-8")
                fix_prompt = (
                    f"The rendered Remotion frames had a visual defect: {defect_issue}\n"
                    "Fix the layout, spacing, or visibility lifecycle so nothing overlaps, no frame is blank "
                    "(<3% non-background pixels), titles stay outside <CameraViewport>, and the canvas is richly populated. Return ONLY valid TSX:\n"
                    f"{prev_tsx}"
                )
                try:
                    fixed_tsx = _strip_tsx_fences(
                        await simple_prompt(
                            prompt=fix_prompt,
                            system_prompt=CUSTOM_TSX_SYSTEM_PROMPT,
                            temperature=0.15,
                        )
                    )
                    ACTIVE_CUSTOM_TSX.write_text(fixed_tsx, encoding="utf-8")
                    ok, _ = _run_tsc()
                    if ok:
                        scene_tsx_path.write_text(fixed_tsx, encoding="utf-8")
                        res2 = subprocess.run(
                            cmd,
                            cwd=str(REMOTION_DIR),
                            capture_output=True,
                            text=True,
                            check=False,
                        )
                        if res2.returncode != 0 or not raw_mp4.exists():
                            raise RuntimeError(
                                f"Remotion re-render after visual-defect fix failed for {spec.scene_id}"
                            )
                except RuntimeError:
                    raise
                except Exception:
                    pass
    finally:
        ACTIVE_CUSTOM_TSX.write_text(DEFAULT_CUSTOM_PLACEHOLDER, encoding="utf-8")

    kf_dir = scene_dir / "keyframes"
    kf_dir.mkdir(parents=True, exist_ok=True)
    dur_sec = max(1.0, spec.duration_frames / max(1, spec.fps))
    for idx, frac in enumerate((0.25, 0.72), start=1):
        subprocess.run(
            [
                "ffmpeg", "-y", "-ss", f"{dur_sec * frac:.2f}",
                "-i", str(raw_mp4), "-frames:v", "1",
                str(kf_dir / f"keyframe_{idx:02d}.png"),
            ],
            capture_output=True,
            check=False,
        )

    spec_hash_path.write_text(spec_hash, encoding="utf-8")
    return raw_mp4
