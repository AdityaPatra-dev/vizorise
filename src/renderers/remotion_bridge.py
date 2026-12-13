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
from src.llm.client import get_config, simple_prompt

REMOTION_DIR = Path(__file__).resolve().parents[2] / "remotion"
ACTIVE_CUSTOM_TSX = REMOTION_DIR / "src" / "generated" / "ActiveCustomScene.tsx"

DEFAULT_CUSTOM_PLACEHOLDER = """import React from "react";
import { EditorialScene } from "../archetypes/EditorialScenes";
import { VizoriseSceneProps } from "../design/tokens";

export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => {
  return <EditorialScene {...props} />;
};
"""

CUSTOM_TSX_SYSTEM_PROMPT = """You are an elite motion-graphics engineer creating ZacharyLLM-style 1920x1080 dark-editorial explainer scenes in Remotion (React + TypeScript + inline SVG).

AVAILABLE IMPORTS (use ONLY these):
- `import React from "react";`
- `import { AbsoluteFill, spring, useCurrentFrame, useVideoConfig } from "remotion";`
- `import { CameraViewport } from "../components/CameraViewport";`
- `import { DEFAULT_STYLE, VizoriseSceneProps, safeInterpolate } from "../design/tokens";`
- `import { EditorialSpreadLayout, PersonAtDesk, DeviceMockup, ServerRack, BalanceScale, GaugeMeter } from "../illustrations/EditorialKit";`
- `import { evolvePath } from "@remotion/paths";` (optional, for animating SVG stroke drawing)
- `import { Circle, Rect, Triangle } from "@remotion/shapes";` (optional)
- `import { Cpu, Database, Server, Zap, Layers, ArrowRight, CheckCircle2, AlertTriangle, Cloud, HardDrive } from "lucide-react";` (any standard lucide-react icon)

STRICT DESIGN & SAFETY RULES:
1. Export `export const ActiveCustomScene: React.FC<VizoriseSceneProps> = (props) => { ... };`.
2. Visual identity: `style = { ...DEFAULT_STYLE, ...(props.style || {}) }`. Background is `style.bg_color` (`#1e1e1e`), cards are `style.surface_color` (`#262626`) with `1px solid ${style.border_color}`, active focus is `style.accent_primary` (`#f59e0b`).
3. Use `<EditorialSpreadLayout left={...} center={...} right={...} />` for multi-zone storytelling (combining metrics/characters + animated vector `<svg>` mechanism + highlighted quote/callout) filling 75-85% of the 1920x1080 canvas! Use bold typography (headings 32-48px, body/labels 22-30px).
4. NEVER use raw `interpolate()`—always use `safeInterpolate(frame, startFrame, endFrame, outStart, outEnd)` so frame ranges never crash.
5. Animate progressively across `props.beats` (`beats[0]`, `beats[1]`, etc.) and wrap the main stage in `<CameraViewport keyframes={...}>`.
6. NEVER fetch external URLs or images. Everything must be inline SVG, HTML/CSS, or `lucide-react` icons.
7. Return ONLY valid TypeScript/TSX code (no markdown fences)."""


def _strip_tsx_fences(raw: str) -> str:
    m = re.search(r"```(?:tsx|typescript|ts)?\s*([\s\S]*?)```", raw.strip())
    return m.group(1).strip() if m else raw.strip()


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
    prompt = (
        f"Title: {spec.title}\n"
        f"Objective: {spec.objective}\n"
        f"Visual Metaphor: {spec.visual_metaphor}\n"
        f"Duration: {spec.duration_frames} frames @ {spec.fps}fps\n"
        f"Persistent Elements:\n{elements_json}\n"
        f"Animation Beats:\n{beats_json}\n"
        f"Extra Payload: {json.dumps(spec.visual_payload)}\n\n"
        "Create a bespoke, visually rich, non-generic Remotion TSX scene implementing this visual metaphor."
    )

    try:
        tsx_code = _strip_tsx_fences(
            await simple_prompt(prompt=prompt, system_prompt=CUSTOM_TSX_SYSTEM_PROMPT, temperature=0.35)
        )
    except Exception:
        return False

    for attempt in range(3):
        ACTIVE_CUSTOM_TSX.write_text(tsx_code, encoding="utf-8")
        ok, tsc_err = _run_tsc()
        if ok:
            (scene_dir / "Scene.tsx").write_text(tsx_code, encoding="utf-8")
            return True
        if attempt < 2:
            fix_prompt = (
                f"TypeScript compilation failed with:\n{tsc_err[-1200:]}\n\n"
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
        "archetype": spec.archetype or "token_matrix_sim",
        "visual_payload": spec.visual_payload,
        "duration_frames": spec.duration_frames,
        "fps": spec.fps,
        "style": resolved_style.model_dump(),
        "beats": [b.model_dump() for b in spec.beats],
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

    comp_id = "VizoriseScene"
    if spec.archetype == "custom_svg":
        custom_ok = await _generate_verified_custom_tsx(spec, scene_dir)
        if custom_ok:
            comp_id = "VizoriseCustomScene"

    scale = "0.75" if quality == "preview" else "1"
    try:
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
        res = subprocess.run(
            cmd,
            cwd=str(REMOTION_DIR),
            capture_output=True,
            text=True,
            check=False,
        )
        # Fallback to built-in editorial archetypes if custom TSX fails at runtime
        if (res.returncode != 0 or not raw_mp4.exists()) and comp_id == "VizoriseCustomScene":
            cmd[4] = "VizoriseScene"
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
    finally:
        if comp_id == "VizoriseCustomScene":
            ACTIVE_CUSTOM_TSX.write_text(DEFAULT_CUSTOM_PLACEHOLDER, encoding="utf-8")

    spec_hash_path.write_text(spec_hash, encoding="utf-8")
    return raw_mp4
