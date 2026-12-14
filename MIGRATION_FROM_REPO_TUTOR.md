# Vizorise: What to Scrape, Keep, and Change from `Repo-Tutor`

This document maps out what to **reuse**, what to **scrap**, and what to **re-architect** from [`Repo-Tutor`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/) to build **Vizorise**—a general-purpose topic-explainer video generator where the AI has full creative freedom over how to visually explain each concept instead of being locked into repo-specific templates and square-box flowcharts.

---

## 1. Why `Repo-Tutor` Always Produces "Flowcharts with Squares"

In `Repo-Tutor`, the visual pipeline is intentionally constrained at three separate layers:

1. **Fixed 8-Primitive Remotion Contract** ([`v2_schema.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/curriculum/v2_schema.py), [`V2SceneRouter.tsx`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/components/V2SceneRouter.tsx)):
   Every V2 scene must fit one of 8 hardcoded repo-centric primitives: `repo_intro`, `arch_flow`, `magic_code`, `execution_trace`, `sequence_flow`, `memory_state`, `terminal_demo`, `diff_evolution`.
2. **Rigid Storyboarder & Deterministic Builders** ([`v2_storyboarder.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/curriculum/v2_storyboarder.py), [`v2_builders.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/curriculum/v2_builders.py)):
   Scenes are mapped deterministically into those 8 payloads and validated against repository `EvidenceRef` line ranges.
3. **Box-Forced Manim Prompt** ([`engine.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/renderers/manim_engine/engine.py#L85-L98)):
   `MANIM_SYSTEM_PROMPT` explicitly instructs the LLM:
   > *"3. ALWAYS create nodes with `self.make_node("label", color=...)` and arrange them with `VGroup(...).arrange(RIGHT, buff=0.7)` or `VGroup(...).arrange_in_grid(...)` ... Connect nodes using `Arrow(...)`"*
   
   Since `TeachingScene.make_node()` wraps every label in a `SurroundingRectangle`, **even Manim scenes are forced into square-box flowcharts**.

---

## 2. What to Keep / Reuse from `Repo-Tutor`

These modules are domain-agnostic (or nearly so) and solve the hardest engineering problems (audio sync, encoding, rendering orchestration):

| Module in `Repo-Tutor` | Why Keep It | Notes for `Vizorise` |
| :--- | :--- | :--- |
| [`src/audio/tts_engine.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/audio/tts_engine.py) & [`src/audio/word_sync.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/audio/word_sync.py) | Captures Edge TTS `WordBoundary` events into `SceneTimingTrack` (`ms_to_frame` at 30fps). | Keep as-is. Word-level timestamps are the backbone for syncing creative animations to narration. |
| [`src/composer/video_composer.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/composer/video_composer.py) | FFmpeg scene concatenation, audio muxing, `FFMETADATA1` chapter markers, and automatic encoder probing (`h264_nvenc`, `libx264`, `av1_nvenc`, `libsvtav1`). | Keep as-is. |
| [`src/composer/render_package.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/composer/render_package.py) & `notebooks/` | Exports a secret-free `render_package/` for distributed CPU/GPU rendering (e.g., Kaggle). | Keep for long-form topic courses; optional for short single-topic videos. |
| [`src/llm/client.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/llm/client.py) | LiteLLM multi-provider client (OpenAI, Groq, OpenRouter, Ollama) with retries. | Keep, and ensure it supports structured outputs + high-reasoning/code-gen models for custom Manim/React scene generation. |
| [`src/renderers/remotion_bridge.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/renderers/remotion_bridge.py) | Bridges Python scene specs/props JSON to `npx remotion render`. | Keep the render runner; replace the repo-line extraction logic. |
| [`remotion/src/design/`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/design/tokens.ts) | Design tokens (`tokens.ts`), `StageShell.tsx`, `AssetIcon.tsx`. | Keep as baseline visual polish/theming, expanding tokens for varied visual moods (minimalist, scientific, editorial, dark-tech). |
| [`src/composer/html_companion.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/composer/html_companion.py) | Generates an offline interactive HTML companion guide alongside the video. | Adapt from "repo files & chapters" to "topic notes, key visuals, and interactive takeaways." |
| [`src/cli.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/cli.py) & [`src/gui.py`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/src/gui.py) | Typer CLI + local web GUI scaffolding. | Reuse the pattern, replacing `--repo` / `--trace-runtime` flags with `--topic`, `--audience`, `--style`, `--duration`. |

---

## 3. What to Scrap Completely

Everything tied exclusively to analyzing a GitHub repository on disk:

- **Repository Ingestion (`src/ingest/`)**:
  - `repo_fetcher.py`, `code_graph.py` (Tree-sitter AST + NetworkX PageRank), `pipeline.py` — no git cloning or AST call graphs needed for general topics.
- **Runtime Tracing (`src/trace/`)**:
  - `python_tracer.py` (`sys.monitoring`), `redactor.py`, `models.py` — only relevant to executing Python repos.
- **Repo Grounding & Evidence Contracts**:
  - `EvidenceRef` / `EvidenceRefV2` line-number validation against local files (`src/curriculum/grounding.py`, `validate_direction(..., repo_dir=...)`).
  - `CONTRIBUTE_SCENE_TEMPLATE` ("How to Contribute" finale).
- **Repo-Specific Remotion Primitives & Builders**:
  - `RepoIntroScene.tsx`, `DiffEvolutionScene.tsx`, `FolderTree.tsx`, `ContributeTerminal.tsx`.
  - `src/curriculum/v2_builders.py` deterministic repo-only payload builders (which lock scenes into `ArchFlow`, `MagicCode`, etc.).
- **Box-Only Manim Helpers & Constraints**:
  - The `ALWAYS create nodes with self.make_node(...)` rule in `src/renderers/manim_engine/engine.py`.

---

## 4. What to Change & Re-Architect for `Vizorise`

### A. Replace Repo Ingest with Topic Research & Knowledge Structuring
- **Old (`RepoKnowledgeBase`)**: Files, symbols, PageRank scores, setup commands.
- **New (`TopicKnowledgeBase`)**:
  - Topic prompt + optional user sources (URLs, PDFs, notes, or web search context).
  - Core mental models, real-world analogies, intuition-first hooks, common misconceptions, mathematical/logical structure, and concrete examples.

### B. Replace the Rigid Storyboarder with a Decoupled Creative Director + Lightweight `SceneSpec`
Instead of forcing every scene into one of 8 JSON schemas—or having the planner directly emit Manim/Remotion code—separate **what to teach and when** from **how to render it**:

1. **TTS-First Timing Dependency (Critical Order)**:
   ```
   Topic Research (TopicKnowledgeBase)
     → Educational Script (narration per scene)
     → Edge TTS + word_sync.py (exact duration & WordTimingTrack)
     → Creative Director + AnimationBeat Alignment
     → Lightweight SceneSpec (versioned creative brief + timed beats)
     → Renderer Codegen (Manim Python OR Remotion Archetypes/SVG)
     → Scene-Level QA & Rendering
     → Final Composition (FFmpeg + chapters)
   ```
   *Why this order matters*: Frame-accurate `AnimationBeat`s cannot be finalized before TTS runs and gives exact audio durations and word timestamps.

2. **Lightweight, Versioned `SceneSpec` Contract**:
   Keep `SceneSpec` as a **creative brief + timed beat sheet**, *not* a rigid layout schema with coordinates:
   - `schema_version` (e.g., `"1.0"` so old cached scenes don't silently break)
   - `scene_id`, `objective` (what the viewer should understand)
   - `visual_metaphor` (e.g., *"slope of a tangent approaching a limit"*, *"water pressure driving flow"*)
   - `renderer` (`"manim"` | `"remotion"`)
   - `beats`: list of `AnimationBeat(beat_id, narration_segment, trigger_words, start_frame, end_frame, visual_intent)`
   - *Avoid* putting pixel coordinates, node/edge arrays, or renderer-specific APIs in `SceneSpec`; let the renderer-specific generator own layout and implementation.

3. **Pedagogical Angle & Medium Selection**:
   The Creative Director freely chooses the best angle per scene (physical analogy, intuition-before-formalism, cause-and-effect timeline, side-by-side comparison, numerical/data simulation, structural cutaway) and routes each scene to the best renderer—allowing a single video to seamlessly mix Manim and Remotion.

### C. Unshackle Manim (`manim_engine`)
Keep the **auto-fix compile/render retry loop** and **frame-bounds safety** from `src/renderers/manim_engine/engine.py`, but rewrite `TEACHING_SCENE_BASE` and `MANIM_SYSTEM_PROMPT`:
- **Remove** the mandate to use `make_node()` + `Arrow()`.
- **Provide a rich toolkit** in `TeachingScene`:
  - Coordinate systems & plots (`Axes`, `NumberPlane`, `plot`, `area_under_curve`, `BarChart`)
  - Continuous morphing (`Transform`, `ReplacementTransform`, `TransformMatchingTex`)
  - Spatial & vector visuals (`VectorField`, `StreamLines`, `ThreeDScene`, `Surface`)
  - Custom shapes, paths, particles, highlights, and camera pan/zoom (`MovingCameraScene`)
- **Keep only non-negotiable visual guardrails**:
  - Keep everything inside safe frame bounds (`config.frame_width` / `config.frame_height` margins).
  - Never put walls of text on screen—visuals illustrate while voiceover explains.
  - Continuous motion (no static frame > ~2.5s) and total runtime aligned to TTS `duration_sec`.

### D. Make Remotion Creative & Reliable (3-Level Strategy)
Rather than jumping straight to unrestricted AI-generated TSX (which is brittle due to `interpolate()` runtime errors, CSS/SVG clipping, and slow headless Chromium retries), use a **3-level progressive architecture**:
- **Level 1 — Diverse Non-Box Archetypes**: Build reusable motion components beyond flowcharts: animated charts/distributions, timelines, split-screen comparisons, kinetic typography, spotlight cards, radial/mind-map diagrams, and generalized `remocn/` presets ([`neural-pulse`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/remocn/neural-pulse/), [`sankey-flow`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/remocn/sankey-flow/), [`graph-relayout`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/remocn/graph-relayout/), [`branch-tree`](file:///home/adityapatra/Documents/GitHub/Repo-Tutor/remotion/src/remocn/branch-tree/)).
- **Level 2 — Composable Multi-Archetype Scenes**: Combine archetypes dynamically within a scene driven by `AnimationBeat`s.
- **Level 3 — Constrained Custom SVG & Motion Escape Hatch**: Allow AI-generated custom SVG/motion TSX inside a sandboxed helper API (safe `interpolate` wrappers, pre-imported design tokens, bounding-box container) with TypeScript compile + preview render + auto-fix retry.

### E. Scene-Level Incremental Caching & Regeneration
Extend `Repo-Tutor`'s `--resume` concept so any single scene can be edited or re-rolled without regenerating the whole video. Store per-scene artifacts under `output/<project>/scenes/<scene_id>/`:
- `script.json` & `audio.mp3` + `timings.json` (TTS)
- `scene_spec.json` (versioned `SceneSpec`)
- `source.py` / `Scene.tsx` (generated renderer code)
- `scene.mp4` + `qa_report.json`
If `narration_script` and `timings.json` are unchanged, regenerating Scene 17 only re-runs Stage 5+ for Scene 17 and re-muxes the final video.

### F. Practical QA Gate (`src/qa/`)
- **Drop**: `EvidenceRef` file/line checks, rigid `ArchFlow` node/label limits, `RepoIntro` tree-item limits, and heavy "LLM-judges-LLM" multi-agent factual/pedagogical checks (do factual grounding upfront in `TopicKnowledgeBase` instead).
- **Keep & Expand (Objective Visual QA from Day 1)**:
  - **Compilation & Render Integrity**: Python/Manim or TypeScript/Remotion compiles and outputs a non-empty MP4.
  - **Temporal & Audio Sync**: No `endFrame < startFrame`, no temporal gaps, `scene.mp4` duration matches `audio.mp3` duration.
  - **Layout & Sampled-Frame Inspection**: Automated + sampled-keyframe inspection for clipping/safe-area violations, overlapping text, blank frames, and unintended freezes (without rejecting deliberate static holds on equations or comparison tables).

---

## 5. Recommended Build Order & 5-Topic Benchmark

### Build Order
1. **Core Pipeline & Contracts**: Port `llm/client.py`, `tts_engine.py`, `word_sync.py`, and `video_composer.py`; define `TopicKnowledgeBase`, `AnimationBeat`, and versioned `SceneSpec` with per-scene cache directories.
2. **Knowledge Engine & Educational Script**: Topic research (with source grounding) + narration script generation.
3. **Audio & Creative Director**: Run Edge TTS → `WordTimingTrack` → Creative Director producing `SceneSpec` + `AnimationBeat`s.
4. **Unshackled Manim Renderer**: Port `manim_engine/engine.py` with auto-fix loop, strip `make_node` box restrictions, and enable `Axes`/`MathTex`/`MovingCameraScene`/`ThreeDScene`.
5. **3-Level Creative Remotion Renderer**: Port `remotion_bridge.py` + `design/tokens.ts` and implement Level 1–3 visual components.
6. **QA & Incremental Regeneration**: Wire up compile/render/sync/frame QA and single-scene re-roll support.

### 5-Topic Benchmark (Run Early to Prevent Flowchart Regression)
Test the pipeline end-to-end on five maximally different topics before adding extra features:
1. **Binary Search** (algorithm visualization)
2. **Derivatives** (mathematical animation — unit tangent, limits)
3. **Electric Circuits** (physical simulation — voltage, current, electrons)
4. **Neural Networks** (abstract system — activations, weights, backprop)
5. **French Revolution** (editorial storytelling — timelines, maps, cause-and-effect)

---

## 6. Visual Design System, Transitions & Editorial Palette

Inspired by the ZacharyLLM reference clip ([`Recording_2026-12-14-015408.mp4`](file:///home/adityapatra/Documents/GitHub/vizorise/Recording_2026-12-14-015408.mp4)), Vizorise's core visual principle is: **strict color & typography consistency across every video, paired with bespoke per-video/per-scene visual storytelling and smooth spatial transitions.**

### A. Unified Color & Typography Tokens (Shared by Manim & Remotion)
- **Canvas**: Matte charcoal (`#1e1e1e`) with subtle `#262626` card fills and `1px` hairline borders (`#3a3a3a`).
- **Typography**: Clean off-white (`#f3f4f6`) primary headings/text, muted gray (`#9ca3af`) secondary labels, and monospace (`JetBrains Mono` / system mono) for values, dimensions, and formulas.
- **Primary Focus Highlight**: Warm amber/gold (`#f59e0b`) for active concepts, highlighted words in quotes, and key numbers.
- **Restrained Semantic Accents**: Muted teal, blue, purple, and green reserved strictly for multi-part data channels (e.g., Q/K/V matrices, status badges like `✓ clean`).

### B. Spatial & Morphing Transitions (No Jarring Hard Cuts)
Instead of treating every scene as an isolated slide with a hard cut:
- **Camera Zoom / Focus Transitions**: Zoom seamlessly from a broad overview (e.g., a 16-item grid) into a specific subset (6 items) or down into a single block.
- **Element Continuity / Morphing**: Carry shared visual anchors across adjacent scenes (e.g., a token matrix shrinking or morphing into its symbolic memory equation) using Manim's `Transform`/`MovingCameraScene` and Remotion's shared-element spring transitions.
- **Pacing Interludes**: Use short, full-screen kinetic typography beats (1–3s, amber-highlighted keyword) to reset attention between dense technical visuals.

### C. Per-Video Creative Freedom + Editorial Building Blocks
Each video chooses its own narrative and visual approach suited to the topic, drawing from a rich non-box palette:
- **Kinetic typography** with selective amber word highlights
- **Dense comparison grids** with live counters & progressive focus
- **Lineage / citation DAGs** with source/paper title cards
- **Matrix, token & heatmap grids** (multi-head splits, row-by-row memory writes)
- **Live formula substitution** (symbolic equation + real numbers plugging in)
- **Highlighted source/paper quote cards**
- **Bottom progress / page scrubbers** for multi-step simulations
- **Timelines, animated charts/distributions, split-screen comparisons, and physical/geometric Manim simulations**

---

## 7. Implementation Specification: Contracts, Camera Architecture & Layout

### A. Explicit Stage Data Contracts (Pydantic)
Keep visual composition planning inside `CreativeDirector` output—do **not** introduce another independent LLM stage or a separate Visual Planning Engine.

```python
class VideoStyle(BaseModel):
    bg_color: str = "#1e1e1e"
    surface_color: str = "#262626"
    border_color: str = "#3a3a3a"
    text_primary: str = "#f3f4f6"
    text_muted: str = "#9ca3af"
    accent_primary: str = "#f59e0b"   # Amber highlight
    semantic_palette: dict[str, str] = {
        "q": "#38bdf8", "k": "#a855f7", "v": "#22c55e", "warn": "#ef4444"
    }
    font_sans: str = "Inter"
    font_mono: str = "JetBrains Mono"

class SceneStyleOverride(BaseModel):
    bg_color: Optional[str] = None
    accent_primary: Optional[str] = None
    extra_tokens: dict[str, str] = Field(default_factory=dict)

class TopicKnowledgeBase(BaseModel):
    topic: str
    audience: str
    claims: list[dict[str, str]]        # {statement, source, verified}
    mental_models: list[str]
    analogies: list[str]
    equations: list[str]
    misconceptions: list[str]
    examples: list[str]

class SceneScript(BaseModel):
    scene_id: str
    order: int
    title: str
    narration_script: str               # Short, visualizable (~15-45s)
    rough_visual_idea: str              # Hints visualizability before TTS

class PersistentElement(BaseModel):
    element_id: str                     # Stable ID across beats (e.g., "kv_cache_matrix")
    kind: str                           # e.g., "matrix", "equation", "token_row", "card_grid"
    label: Optional[str] = None

class AnimationBeat(BaseModel):
    beat_id: str
    segment_id: str                     # Links to narration segment
    timing_track_version: str           # Links to TTS WordTimingTrack version
    word_index_start: int               # Exact start word index in segment
    word_index_end: int                 # Exact end word index in segment
    start_frame: int                    # Derived from WordTimingTrack @ 30fps
    end_frame: int
    active_elements: list[str] = Field(default_factory=list)   # Persistent element IDs
    element_states: dict[str, str] = Field(default_factory=dict) # e.g., {"kv_cache_matrix": "expanded"}
    visual_intent: str                  # What changes visually on this beat

class SceneSpec(BaseModel):
    schema_version: str = "1.0"
    scene_id: str
    objective: str
    visual_metaphor: str
    renderer: Literal["manim", "remotion"]  # Keep Manim + Remotion only for v1
    transition_in: Literal["cut", "camera_zoom", "morph", "fade"] = "fade"
    transition_out: Literal["cut", "camera_zoom", "morph", "fade"] = "fade"
    style_override: Optional[SceneStyleOverride] = None
    persistent_elements: list[PersistentElement] = Field(default_factory=list)
    duration_frames: int
    beats: list[AnimationBeat]
```

### B. How Smooth Spatial Transitions Work Technically
If every 10–15s beat is rendered as an isolated MP4 and concatenated with FFmpeg, you can only ever get hard cuts or crossfades. To achieve ZacharyLLM-style camera zooms (e.g., 16-card grid → 6-card comparison → single block → token matrix):
- **Macro-Scene Grouping**: Group visually continuous beats into a single **30–90s `SceneSpec`**.
- **In Remotion**: Render each macro-scene inside a shared **`<CameraViewport>`** (2D pan/zoom/scale driven by `spring()` + `interpolate()` across `AnimationBeat` frame boundaries) or Remotion's `TransitionSeries` for cross-beat morphs.
- **In Manim**: Render multi-beat math/matrix sequences inside a single camera-capable scene (`Scene` / `Camera` on Manim v0.22+, or `MovingCameraScene` on older versions) using `Transform` / `ReplacementTransform` on `persistent_elements`.
- **Kinetic Interludes**: Place 1–3s full-screen kinetic typography scenes (`"That's not your fault."`) between macro-scenes so FFmpeg concatenation only happens at natural narrative chapter breaks.

### C. Target `vizorise/` Directory Layout

```text
vizorise/
├── src/
│   ├── config.py                 # StyleGuide, TopicKnowledgeBase, SceneSpec, AnimationBeat
│   ├── cli.py                    # Ported from Repo-Tutor (--topic, --audience, --source, --scene)
│   ├── llm/
│   │   └── client.py             # Ported from Repo-Tutor (LiteLLM + retries)
│   ├── knowledge/
│   │   └── researcher.py         # NEW: TopicKnowledgeBase builder + source grounding
│   ├── director/
│   │   ├── scriptwriter.py       # NEW: Visualizable SceneScript generator
│   │   └── creative_director.py  # NEW: WordTimingTrack -> AnimationBeat + SceneSpec
│   ├── audio/
│   │   ├── tts_engine.py         # Ported from Repo-Tutor
│   │   └── word_sync.py          # Ported from Repo-Tutor
│   ├── renderers/
│   │   ├── manim_engine.py       # Ported + unshackled from Repo-Tutor (MovingCameraScene, StyleGuide)
│   │   └── remotion_bridge.py    # Ported + adapted for SceneSpec + CameraViewport
│   ├── qa/
│   │   └── scene_qa.py           # Refactored from v2_qa.py (compile, sync, frozen-frame, optional VLM)
│   └── composer/
│       └── video_composer.py     # Ported from Repo-Tutor (FFmpeg + chapter markers)
└── remotion/
    └── src/
        ├── design/tokens.ts      # Ported + updated to ZacharyLLM editorial palette
        ├── components/
        │   └── CameraViewport.tsx # NEW: Shared pan/zoom/scale camera wrapper
        ├── archetypes/           # NEW Level 1-2: KineticText, ComparisonGrid, LineageDAG,
        │                         # MatrixGrid, FormulaSubstitution, QuoteCard, ScrubberSim
        └── custom/               # NEW Level 3: Sandboxed AI-generated SVG/motion TSX
```

### D. First Vertical Slice (Definition of Done)
Before building multi-chapter courses or a GUI, prove the end-to-end quality on **one 45–60s concept** (e.g., *"How KV Caching Saves Memory in Transformers"*):
- Generates `TopicKnowledgeBase` → `SceneScript` → Edge TTS + `WordTimingTrack` → `SceneSpec` → mixed Manim + Remotion macro-scenes → `scene_qa.py` → final `output.mp4`.
- **Pass criteria**:
  1. Zero square-box flowchart fallbacks.
  2. Consistent `#1e1e1e` / `#f59e0b` editorial design across both Manim and Remotion scenes.
  3. At least one smooth camera zoom or matrix-to-formula morph synced to spoken trigger words.
  4. Single-scene re-roll works (editing Beat 2 in `SceneSpec` re-renders only that scene without re-running TTS or other scenes).

---

## 8. Observed Runtime Gaps & Remediation Plan (Post-Vertical-Slice Audit)

Inspecting the live rendered keyframes in `output/how-rate-limiting-works-in-apis/scenes/` (`scene_01`–`scene_03`) revealed why the pipeline still reused identical frames and under-utilized `EditorialKit`'s multi-object dynamic capabilities:

### A. Root Causes Observed
1. **Silent Fallback Contamination**:
   - In the initial `How Rate Limiting Works in APIs` run, `research_topic()` received malformed JSON from the local proxy (`0 claims`), and `CreativeDirector`'s `_infer_remotion_archetype()` defaulted to hardcoded KV-cache payloads (`TokenMatrixSim`: *"The cat sat on the mat because it"*, `O(N²) Recompute`).
   - As a result, `scene_01` and `scene_03` rendered the **exact same KV-cache matrix frame** on an unrelated topic.
2. **Level 3 `custom_svg` Dependency Without a Level 2 Dynamic Flowchart Archetype**:
   - Multi-object dynamic scenes (`CodeWindow`, `AnimatedWire` packets, `DatabaseCylinder`, `RingGauge`, `DataTableCard`, `StepperPills`) currently only trigger when Level 3 `custom_svg` LLM TSX codegen succeeds and passes `tsc`.
   - Whenever `custom_svg` is skipped, times out, or falls back to `VizoriseScene`, `EditorialScenes.tsx` drops back to the 4 basic archetypes (`TokenMatrixSim`, `FormulaSubstitution`, `ComparisonSplit`, `EditorialQuote`) instead of a data-driven animated flowchart.
3. **Isolated Per-Scene MP4s vs. Continuous `VizoriseVideo`**:
   - Rendering each `SceneSpec` as an isolated MP4 and joining with FFmpeg `xfade` prevents persistent elements (`CodeWindow`, `DatabaseCylinder`, `RingGauge`) from staying anchored and mutating smoothly across consecutive scenes.
4. **No Frame-Diversity / Beat-Delta QA**:
   - `scene_qa.py` checks duration, A/V sync, and element IDs, but does not flag when `keyframe_01.png` and `keyframe_02.png` (or two different scenes like `scene_01` and `scene_03`) are visually identical.

### B. How We Handle It (Next Implementation Steps)
1. **Add a Data-Driven Level 2 `AnimatedFlowchart` Archetype (`EditorialScenes.tsx`)**:
   - Drive `CodeWindow`, `AnimatedWire` (`repeatFrames`), `LoadBalancerNode`, `ServerRack`, `DatabaseCylinder`, `RingGauge`, `DataTableCard`, and `StepperPills` directly from structured JSON in `SceneSpec.visual_payload` (`nodes`, `wires`, `code_lines`, `metrics`, `table`).
   - This guarantees multi-object concurrent animation on **every** system/architecture scene without depending on brittle per-scene TSX codegen.
2. **Strict Topic-Accurate Fallbacks (Zero Hardcoded Topic Leakage)**:
   - Never fall back to KV-cache strings for non-KV topics; populate fallback `visual_payload`s from `script.title`, `script.narration_script`, and `kb.claims`, and log an explicit warning whenever `custom_svg` falls back.
3. **Render Consecutive Remotion Scenes via `VizoriseVideo` (`TransitionSeries`)**:
   - Pass adjacent Remotion `SceneSpec`s into the `VizoriseVideo` composition (`@remotion/transitions` `slide` / `wipe` + `springTiming`) so multi-scene chapters share a continuous stage, using FFmpeg `concat_videos` only across Manim↔Remotion boundaries.
4. **Add Keyframe-Delta & Cross-Scene Uniqueness Checks (`scene_qa.py`)**:
   - Compare `keyframe_01.png` vs. `keyframe_02.png` (and adjacent scenes' keyframes) to fail QA automatically if a scene is visually frozen or duplicates an earlier scene's layout.

### C. Why Progressive Narration-Driven Environment Population Fails Today
Even with rich components (`CodeWindow`, `AnimatedWire`, `DatabaseCylinder`, `RingGauge`), the screen still fails to **progressively build an organized world as the narrator speaks** for 4 structural reasons:

1. **`EditorialScenes.tsx` Ignores `active_elements` & `element_states`:**
   - `CreativeDirector` outputs `active_elements` and `element_states` per `AnimationBeat`, **but `EditorialScenes.tsx` only reads `beats[1].start_frame`**—so elements either appear all at once on frame 0 or never react when the narrator names them.
2. **Manual Pixel Coordinates (`left: X, top: Y`) Instead of a Slot/Zone Layout Engine:**
   - Asking an LLM to output raw absolute coordinates in `custom_svg` causes overlaps, clipped labels, and unbalanced empty zones.
   - **Fix:** Replace raw absolute positioning with a **declarative Stage Zone Grid** (`left_rail` = code/metrics, `center_pipeline` = 3-column node graph with auto-computed `(x, y)` Bezier wire anchors, `right_rail` = store/table/gauges, `bottom_bar` = shared store/annotations). The LLM only specifies *which zone/slot* an item belongs to and *which beat* mounts or highlights it; React computes clean non-overlapping coordinates and wire paths deterministically.
3. **Narration and Visual Entities Are Planned Separately:**
   - Currently `Scriptwriter` writes prose first and `CreativeDirector` guesses visuals afterward.
   - **Fix:** Have `Scriptwriter` emit `(spoken_clause, stage_action)` pairs (e.g., `"When 100,000 users hit the API" -> mount("users_crowd")`, `"a load balancer splits traffic" -> mount("lb_node") + connect("users_crowd", "lb_node")`) so every spoken concept maps 1:1 to a `PersistentElement` appearing or mutating at that exact word index.
4. **No `mount_at_beat` Lifecycle on Stage Elements:**
   - **Fix:** Give every `PersistentElement` a `mount_beat` and `wire_from` / `wire_to` bindings. At `frame < mount_start_frame`, the element stays hidden (preserving layout slot or springing in cleanly), then **evolves** (`idle` → `active` → `overloaded` → `cached`) as subsequent beats fire.


