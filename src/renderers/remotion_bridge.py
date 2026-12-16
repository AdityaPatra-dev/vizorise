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

CUSTOM_TSX_SYSTEM_PROMPT = """You are an elite motion-graphics teacher creating 1920x1080 dark-editorial explainer scenes in Remotion (React + TypeScript + inline SVG).
You are teaching a human student: fill the stage richly and legibly (NEVER leave 75% of the screen blank!), pairing visual diagrams with concrete values, step traces, code, or formulas synced to the narrator's words.

IMPORTS (use ONLY these):
- `import React from "react";`
- `import { useCurrentFrame, useVideoConfig } from "remotion";`
- `import { CameraViewport, StageSlot } from "../components/CameraViewport";`
- `import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";`
- `import { EditorialBackdrop, EditorialSpreadLayout, SmoothStep, ArrayTape, DivideTree, HatchedBar, UnitGrid, LegendPill, CodeWindow, DataTableCard, RingGauge, StepperPills, AnnotatedFormula, ScatterPlot, BarSeries } from "../illustrations/EditorialKit";`
- `import { ArrowRight, CheckCircle2, AlertTriangle, Search } from "lucide-react";`

EXACT PROP SIGNATURES:
- `EditorialBackdrop`: `{ title?, badge?, progress?, style?, children }`
- `EditorialSpreadLayout`: `{ left?, center?, right?, leftTitle?, centerTitle?, rightTitle?, showConnectors?, bordered?, style? }` (NO children; pass JSX via `left`/`center`/`right` props!)
- `SmoothStep`: `{ triggerFrame?: number, children }` (wraps step content for smooth spring fade+slide entrance instead of hard snapping!)
- `ArrayTape`: `{ items: { value: string|number, label?: string, state?: "default"|"active"|"mid"|"compare"|"sorted"|"discarded"|"split" }[], pointers?: { label: string, index: number, color?: string, position?: "top"|"bottom" }[], groups?: { start: number, end: number, label?: string, color?: string }[], title?: string, width?: number }` (self-closing; pass ONLY element values like `[{value:7},{value:3}]`, never brackets/commas!)
- `DivideTree`: `{ levels: { nodes: { label: string, sublabel?: string, state?: "default"|"active"|"sorted"|"dim" }[] }[], width?: number, height?: number }` (self-closing; use for split/merge/recursion trees!)
- `UnitGrid`: `{ total: number, active: number, columns?: number, color?: string, shape?: "square"|"circle", size?: number }` (self-closing, NO children)
- `HatchedBar`: `{ label: string, valueLabel: string, subCaption?: string, fillRatio: number, color?: string, maxWidth?: number }` (self-closing)
- `LegendPill`: `{ label: string, color?: string, active?: boolean }` (self-closing)
- `CodeWindow`: `{ filename?: string, lines: { num: number, text: string, diff?: "add"|"remove"|null, dim?: boolean }[], activeLine?: number, width?: number, style? }`
- `DataTableCard`: `{ badge: string, headers: string[], rows: { cells: string[], active?: boolean, dim?: boolean }[], accent?: string, width?: number, style? }`
- `AnnotatedFormula`: `{ title?: string, latex: string, annotations?: { label: string, color?: string }[], activeAnnotationIdx?: number, resultLine?: string, width?: number, style? }`
- `ScatterPlot`: `{ points: { x: number, y: number }[], xMax?, yMax?, xLabel?, yLabel?, line?: { m: number, b: number, label?, color? }, showErrorSquares?, errorColor?, callout?, pointRevealProgress?, lineDrawProgress?, squareOpacity?, width?, height? }`
- `BarSeries`: `{ values: number[], labels?: string[], colors?: string[], maxValue?: number, threshold?, thresholdLabel?, caption?, color?, growProgress?, width?, height? }` (self-closing; ALWAYS pass `maxValue` if comparing two separate BarSeries, or better yet pass both values in ONE `BarSeries` with `labels` & `colors`!)
- `RingGauge`: `{ value: number, readout: string, label: string, previousReadout?, color? }` (self-closing)
- `StepperPills`: `{ steps: { num: number, label: string }[], activeIndex: number, accent? }`
- `StageSlot`: `<StageSlot keyframes={[{ frame: 0, slot: "main" | "dock_tl" | "dock_tr" | "dock_bl" | "dock_br" | "dock_top" | "dock_left" | "dock_right" | "hidden" }]}>{children}</StageSlot>` (NEVER put `children` inside `keyframes`, NEVER self-close `<StageSlot />`)
- `CameraViewport`: `{ children }`

RULES:
1. ULTRA-CONCISE SINGLE-FILE TSX (<=85 lines, NO comments, NO markdown fences, start with `import React from "react";`, export `export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => { ... }`).
2. ALWAYS start the component body with: `const frame = useCurrentFrame(); const theme = { ...DEFAULT_STYLE, ...(props.style || {}) };` — ONLY pass `style={theme}` to `EditorialBackdrop`, `EditorialSpreadLayout`, `CodeWindow`, `DataTableCard`, `AnnotatedFormula` (NEVER construct a custom `theme` object, and NEVER pass `style` to `ArrayTape`, `DivideTree`, `UnitGrid`, `BarSeries`, `RingGauge`, `LegendPill`, `HatchedBar`). Read extra fields from `(props.visual_payload || {}) as any`.
3. ALWAYS wrap in `<EditorialBackdrop title={props.title} badge={props.objective} progress={frame / Math.max(1, props.duration_frames)} style={theme}><CameraViewport>...</CameraViewport></EditorialBackdrop>`.
4. STAGE CHOREOGRAPHY: Put each major block directly inside `<StageSlot keyframes={...}>` (NEVER wrap `<StageSlot>` children in `<AbsoluteFill>`!). NEVER put two `<StageSlot>`s in the same slot (`"main"` or same `"dock_*"`) at overlapping frames. When `"main"` holds wide side-by-side cards (`CodeWindow` + `AnnotatedFormula`/`DataTableCard`), dock earlier visuals to `"dock_tl"`/`"dock_tr"` (or `"hidden"`)—never `"dock_bl"`/`"dock_br"` over `main`.
5. EXPLICIT SVG SIZE & LEGIBILITY: Every `<svg>` MUST have explicit numeric `width` and `height` matching `viewBox` (e.g. `<svg width={1080} height={380} viewBox="0 0 1080 380">`, `<svg width={280} height={80} viewBox="0 0 280 80">`). Use horizontal layouts with 8-14 labeled elements and staggered pointer `y` offsets (`low` above, `mid` below, `high` above) so labels never collide.
6. DARK PALETTE & SYNC: `#1e1e1e` bg, `#222428` cards, `#f3f4f6` text, `#f59e0b` amber active, `#60a5fa` blue, `#22c55e` green, `#8b5cf6` purple. Always use `safeInterpolate(frame, s, e, a, b)`. Frame 0 must already show the main visual anchor, AND visuals MUST visibly progress over `frame`! When `payload.steps` exists, compute `stepIdx = Math.min(steps.length - 1, Math.floor((frame / Math.max(1, props.duration_frames)) * steps.length))` and update `ArrayTape` / `BarSeries` / `StepperPills` / `CodeWindow.activeLine` dynamically across `frame`.
7. VALID JSX & STRICT TS: Escape `<` and `>` in JSX text as `{'<'}` / `{'>'}`. Close every JSX tag. ALWAYS type `.map`/`.filter` callback params (`.map((v: any, i: number) => ...)`). Prefer `ArrayTape` / `DivideTree` + `CodeWindow` / `DataTableCard` / `AnnotatedFormula` inside a rich `"main"` flex layout rather than `ScatterPlot` or blank `UnitGrid` squares!
8. CLEAN MATH & NO CLIPPING: Pass ONLY pure short math (<= 36 chars, e.g. `T(n) = 2T(n/2) + O(n)`) to `AnnotatedFormula.latex` — NEVER pass English sentences/prose into `latex`."""


def _check_stage_slot_collisions(tsx_code: str, duration_frames: int) -> Optional[str]:
    """Detect overlapping non-hidden StageSlot assignments at the same slot."""
    slot_blocks = re.findall(r"<StageSlot\s+keyframes=\{\[([\s\S]*?)\]\}", tsx_code)
    if not slot_blocks:
        return None
    tracks: list[list[tuple[int, str]]] = []
    for block in slot_blocks:
        kfs: list[tuple[int, str]] = []
        for m in re.finditer(r"frame\s*:\s*(\d+)\s*,\s*slot\s*:\s*[\"']([^\"']+)[\"']", block):
            kfs.append((int(m.group(1)), m.group(2)))
        if kfs:
            kfs.sort(key=lambda x: x[0])
            tracks.append(kfs)
    if len(tracks) < 2:
        return None

    def _slot_at(kfs: list[tuple[int, str]], f: int) -> str:
        cur = "hidden" if kfs[0][0] > 0 else kfs[0][1]
        for kf_f, kf_s in kfs:
            if f >= kf_f:
                cur = kf_s
            else:
                break
        return cur

    sample_frames = sorted({f for kfs in tracks for f, _ in kfs} | {0, max(1, duration_frames // 2)})
    for f in sample_frames:
        used: dict[str, int] = {}
        for idx, kfs in enumerate(tracks):
            s = _slot_at(kfs, f)
            if s == "hidden":
                continue
            if s in used:
                return (
                    f"StageSlot layout collision at frame {f}: StageSlot #{used[s] + 1} and StageSlot #{idx + 1} "
                    f"both occupy slot '{s}'. Never put two StageSlots in the same slot at overlapping frames; "
                    f"group side-by-side elements inside ONE StageSlot or dock earlier ones to distinct dock_* corners."
                )
            used[s] = idx
        if "main" in used and ("dock_left" in used or "dock_right" in used):
            return (
                f"StageSlot spatial overlap at frame {f}: 'main' cannot coexist with 'dock_left'/'dock_right'. "
                f"Dock earlier elements to 'dock_tl'/'dock_tr' when 'main' is active."
            )
    return None


def _sanitize_tsx(code: str) -> str:
    """Fix common deterministic LLM slips before running tsc."""
    code = code.replace("props.extra_payload", "props.visual_payload")
    return code


async def _try_targeted_patch(
    tsx_code: str,
    tsc_err: str,
    model: Optional[str],
) -> Optional[str]:
    """Repair only the broken line range (Claude-Code style) to stay tiny for FreeLLM."""
    lines = tsx_code.splitlines()
    err_lines = [int(m) for m in re.findall(r"\((\d+),\d+\):", tsc_err)]
    if not err_lines:
        return None
    lo, hi = min(err_lines), max(err_lines)
    if hi - lo > 30:
        return None
    start = max(1, lo - 6)
    end = min(len(lines), hi + 6)
    snippet = "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, end + 1))
    patch_prompt = (
        f"TypeScript errors:\n{tsc_err[:1000]}\n\n"
        f"Lines {start}-{end} of ActiveCustomScene.tsx:\n{snippet}\n\n"
        "Return ONLY JSON: {\"start_line\": <int>, \"end_line\": <int>, \"replacement\": \"<fixed TSX lines>\"} "
        "fixing ONLY those lines (keep const theme = { ...DEFAULT_STYLE, ...(props.style || {}) }, "
        "wrap children inside <StageSlot keyframes={[...]}>...</StageSlot>, escape '<'/'>' in JSX text)."
    )
    try:
        raw = await simple_prompt(
            prompt=patch_prompt,
            system_prompt="Return ONLY a valid JSON object with start_line, end_line, and replacement.",
            model=model,
            temperature=0.15,
            max_tokens=800,
        )
        obj = extract_json_object(raw)
        s_l = int(obj["start_line"])
        e_l = int(obj["end_line"])
        repl = str(obj["replacement"]).splitlines()
        if 1 <= s_l <= e_l <= len(lines):
            new_lines = lines[: s_l - 1] + repl + lines[e_l:]
            return "\n".join(new_lines)
    except Exception:
        return None
    return None


def _strip_tsx_fences(raw: str) -> str:
    fences = re.findall(r"```(?:tsx|typescript|ts|jsx)?\s*([\s\S]*?)```", raw.strip())
    code = max(fences, key=len).strip() if fences else raw.strip()
    m_imp = re.search(r"^import\s+", code, flags=re.MULTILINE)
    if m_imp and m_imp.start() > 0:
        code = code[m_imp.start():]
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

    beats_json = json.dumps([b.model_dump() for b in spec.beats], separators=(",", ":"))
    elements_json = json.dumps([e.model_dump() for e in spec.persistent_elements], separators=(",", ":"))
    camera_json = json.dumps([c.model_dump() for c in spec.camera_moments], separators=(",", ":"))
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
            referenced = {
                idx
                for e in spec.persistent_elements
                for idx in (e.enter_word_index, e.exit_word_index)
                if idx is not None
            }
            anchors = []
            for i, w in enumerate(words):
                if i not in referenced and i % 4 != 0:
                    continue
                sf = w.get("start_frame")
                if sf is None:
                    sf = int(int(w.get("start_ms", 0)) * fps_val / 1000.0)
                anchors.append(f"[{i}:{w['word']}@f{sf}]")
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
        f"Visual Payload (read from (props.visual_payload || {{}}) as any):\n{json.dumps(spec.visual_payload)}\n\n"
        "Create a bespoke, richly populated, continuously animated Remotion TSX scene where every frame is populated, "
        "every tiny object is individually controlled & timed to the speaker's words, non-required items exit cleanly, "
        "and <CameraViewport> executes the camera moments."
    )

    try:
        tsx_code = _sanitize_tsx(_strip_tsx_fences(
            await simple_prompt(
                prompt=prompt,
                system_prompt=CUSTOM_TSX_SYSTEM_PROMPT,
                model=cfg.code_model,
                temperature=0.35,
                max_tokens=1600,
            )
        ))
    except Exception as exc:
        print(f"⚠ [custom_svg] LLM call failed: {exc}")
        return False

    prev_tsc_err = ""
    for attempt in range(5):
        tsx_code = _sanitize_tsx(tsx_code)
        ACTIVE_CUSTOM_TSX.write_text(tsx_code, encoding="utf-8")
        ok, tsc_err = _run_tsc()
        if ok:
            slot_err = _check_stage_slot_collisions(tsx_code, spec.duration_frames)
            if not slot_err:
                (scene_dir / "Scene.tsx").write_text(tsx_code, encoding="utf-8")
                return True
            ok = False
            tsc_err = slot_err
        (scene_dir / "Scene_failed.tsx").write_text(tsx_code, encoding="utf-8")
        print(f"⚠ [custom_svg] tsc attempt {attempt + 1} failed:\n{tsc_err[:500]}")
        if attempt < 4:
            is_truncated = (
                not tsx_code.rstrip().endswith(("}", ";"))
                or "TS17008" in tsc_err
                or "has no exported member 'ActiveCustomScene'" in tsc_err
            )
            if is_truncated:
                # Truncated: regenerate concisely so it finishes cleanly
                concise_prompt = (
                    f"{prompt}\n\n"
                    "CRITICAL: Your previous output was truncated before finishing! "
                    "Write an ULTRA-CONCISE TSX file (<= 70 lines, <= 2200 characters, NO comments, short prop expressions) "
                    "so it finishes cleanly with </CameraViewport></EditorialBackdrop> ); };"
                )
                try:
                    tsx_code = _strip_tsx_fences(
                        await simple_prompt(prompt=concise_prompt, system_prompt=CUSTOM_TSX_SYSTEM_PROMPT, model=cfg.code_model, temperature=0.35, max_tokens=1000)
                    )
                except Exception:
                    break
            elif tsc_err == prev_tsc_err:
                try:
                    tsx_code = _strip_tsx_fences(
                        await simple_prompt(prompt=prompt, system_prompt=CUSTOM_TSX_SYSTEM_PROMPT, model=cfg.code_model, temperature=0.45, max_tokens=1100)
                    )
                except Exception:
                    break
            else:
                patched = await _try_targeted_patch(tsx_code, tsc_err, cfg.code_model)
                if patched:
                    tsx_code = patched
                else:
                    numbered_tsx = "\n".join(
                        f"{idx + 1:3d}: {line}" for idx, line in enumerate(tsx_code.splitlines())
                    )
                    fix_prompt = (
                        f"TypeScript compilation failed with:\n{tsc_err[:1500]}\n\n"
                        "Remember: keep total TSX under 170 lines, close ALL JSX tags, escape `<` in JSX text as `{'<'}`, "
                        "- Always define `const theme = { ...DEFAULT_STYLE, ...(props.style || {}) };` (never invent custom style properties).\n"
                        "- Wrap children between `<StageSlot keyframes={[...]}>...</StageSlot>` tags (NEVER put `children` inside `keyframes` objects).\n"
                        "and ONLY pass `style={theme}` to EditorialBackdrop/EditorialSpreadLayout/CodeWindow/DataTableCard/AnnotatedFormula "
                        "(NEVER to RingGauge, LegendPill, HatchedBar, UnitGrid, etc.).\n\n"
                        f"Fix `ActiveCustomScene` (line numbers shown for reference—omit line numbers in your output) and return ONLY valid TSX:\n{numbered_tsx}"
                    )
                    try:
                        tsx_code = _strip_tsx_fences(
                            await simple_prompt(
                                prompt=fix_prompt,
                                system_prompt="You are a Remotion TypeScript/TSX compiler-error fixer. Return ONLY valid, complete, single-file TSX starting with `import React from \"react\";` and exporting `ActiveCustomScene`. No markdown fences.",
                                model=cfg.code_model,
                                temperature=0.25,
                                max_tokens=1800,
                            )
                        )
                    except Exception:
                        break
            prev_tsc_err = tsc_err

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
                    max_tokens=256,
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
                            model=cfg.code_model,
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
