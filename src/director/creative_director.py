"""
Vizorise Creative Director
--------------------------
Takes a SceneScript + actual TTS WordTimingTrack and produces a lightweight,
versioned SceneSpec with:
- Pedagogical visual metaphor & renderer choice ("manim" | "remotion")
- Persistent visual element IDs across beats (continuity)
- AnimationBeats anchored to exact word indices in the TTS timing track
"""

from __future__ import annotations

import re

from src.audio.word_sync import SceneTimingTrack
from src.config import (
    AnimationBeat,
    PersistentElement,
    SceneScript,
    SceneSpec,
    TopicKnowledgeBase,
    compute_content_hash,
)
from src.knowledge.researcher import ask_json
from src.llm.client import get_config

DIRECTOR_SYSTEM_PROMPT = """You are the Creative Director for Vizorise, creating 3Blue1Brown / ZacharyLLM-grade visual explanations.
Given a SceneScript and its exact indexed TTS words, design a SceneSpec with:
1. `title`: a crisp, descriptive 3-6 word title (never "Part 1" or "Part 2").
2. `objective`: what the viewer should understand.
3. `visual_metaphor`: the concrete visual story (NEVER default to generic square-box flowcharts!).
4. `renderer`: "manim" (math, geometry, Q/K/V vector projections, physics, equations) or "remotion" (kinetic typography, matrices, comparisons, formula substitutions, quote cards).
5. `archetype` (when renderer is "remotion"): pick the BEST fit and NEVER repeat the same archetype back-to-back:
   - "custom_svg": bespoke custom-drawn visual scene (output JSON metadata only; code is generated in a later stage).
   - "data_story": multi-panel synchronized scatter plot, squared-error boxes, formula, and bar chart.
   - "animated_flowchart": data-driven system diagram with nodes, animated wires/packets, optional code panel, gauges, and table.
   - "token_matrix_sim": causal token-by-token grid + bottom progress scrubber.
   - "comparison_split": side-by-side Before vs After comparison cards with live metrics.
   - "formula_substitution": symbolic equation + live plugged-in numbers + optimization pills.
   - "editorial_quote": highlighted takeaway / paper-style quote card + kinetic emphasis.
6. `visual_payload`: scene-specific structured data for that archetype (e.g., for `data_story`: `subtitle`, `points`, `baseline_line`, `fitted_line`, `baseline_callout`, `latex`, `annotations`, `error_bars`, `bar_threshold`; for `animated_flowchart`: `layout_mode`, `nodes`, `wires`, `code_lines`, `metrics`, `table`, `store`).
7. `persistent_elements`: visual objects with stable `element_id`s that persist and transform across beats (and across consecutive scenes when `previous_scene_elements` are provided).
8. `beats`: 5-7 tight, lively micro-beats (roughly 2-3 seconds each) anchored to exact `word_index_start` and `word_index_end` from the provided word list so visuals continuously react to narration.

CRITICAL: Output ONLY the single SceneSpec JSON object matching the schema below. Do NOT output package.json, file trees, or React/TSX/Python code (code is generated in the next stage); for "custom_svg", keep `visual_payload` as `{}` or short metadata.

Return ONLY valid JSON:
{
  "title": "...",
  "objective": "...",
  "visual_metaphor": "...",
  "renderer": "remotion",
  "archetype": "comparison_split",
  "visual_payload": {},
  "transition_in": "fade",
  "transition_out": "camera_zoom",
  "persistent_elements": [
    {"element_id": "main_visual", "kind": "comparison", "label": "..."}
  ],
  "beats": [
    {
      "beat_id": "b1",
      "word_index_start": 0,
      "word_index_end": 12,
      "active_elements": ["main_visual"],
      "element_states": {"main_visual": "phase_1"},
      "visual_intent": "..."
    }
  ]
}"""


def _format_indexed_words(track: SceneTimingTrack) -> str:
    return " ".join(f"[{i}:{w.word}]" for i, w in enumerate(track.words))


def _infer_remotion_archetype(script: SceneScript) -> tuple[str, dict]:
    """Infer a distinct Remotion archetype and payload from narration if LLM omitted it."""
    text = f"{script.title} {script.narration_script} {script.rough_visual_idea}".lower()
    is_kv = "kv" in text and "cach" in text
    if is_kv and any(k in text for k in ("gb", "mb", "layer", "4096", "tradeoff", "memory", "formula", "bytes", "quantization", "paged")):
        return "formula_substitution", {
            "subtitle": "Memory Footprint · 7B Model (FP16)",
            "formula_sym": "KV Memory = 2 × L × H_kv × d_h × seq_len × bytes",
            "formula_num": "2 × 32 × 32 × 128 × 4096 × 2B ≈ 2.1 GB (1.3 GB w/ GQA)",
            "tags": ["INT8 / FP8 Quantization", "Sliding Window Attention", "PagedAttention (vLLM)"],
        }
    if any(k in text for k in ("quote", "paper", "research", "insight", "key takeaway")):
        return "editorial_quote", {
            "quote_text": script.narration_script,
            "highlight_phrase": script.title,
            "quote_source": script.title,
        }
    if any(k in text for k in ("vs", "versus", "before", "after", "compare", "tradeoff", "without")):
        return "comparison_split", {
            "subtitle": script.title,
            "left_card": {
                "badge": "BASELINE",
                "title": "Unoptimized",
                "metric": "Higher latency / cost",
                "detail": script.rough_visual_idea or script.narration_script[:110],
            },
            "right_card": {
                "badge": "OPTIMIZED",
                "title": script.title,
                "metric": "Bounded & predictable",
                "detail": script.narration_script[110:220] or script.narration_script[:110],
            },
            "highlight_note": script.title,
        }
    return "animated_flowchart", {
        "layout_mode": "pipeline",
        "subtitle": script.title,
        "steps": ["Input", "Process", "State"],
        "nodes": [
            {"id": "source", "kind": "users", "label": "Clients", "mount_beat": 0},
            {"id": "router", "kind": "router", "label": script.title[:22], "mount_beat": 1},
            {"id": "worker", "kind": "server", "label": "Service", "mount_beat": 2},
            {"id": "store", "kind": "database", "label": "State Store", "mount_beat": 3},
        ],
        "wires": [
            {"from": "source", "to": "router", "label": "request", "mount_beat": 1},
            {"from": "router", "to": "worker", "label": "route", "mount_beat": 2},
            {"from": "worker", "to": "store", "label": "update", "mount_beat": 3},
        ],
        "store": {"name": "state", "value": script.title[:28]},
    }


def _resolve_beat_frames(
    raw_beats: list[dict],
    track: SceneTimingTrack,
    segment_id: str,
) -> list[AnimationBeat]:
    """Anchor LLM beat word indices deterministically to TTS frame boundaries."""
    total_words = len(track.words)
    total_frames = max(30, track.total_frames or 30)

    if total_words > 0 and not raw_beats:
        # Auto-split into 5 tight micro-beats so visuals stay continuously responsive to narration
        num_beats = min(5, total_words)
        chunk = max(1, total_words // num_beats)
        raw_beats = []
        for idx in range(num_beats):
            w_s = idx * chunk
            w_e = (total_words - 1) if idx == num_beats - 1 else min(total_words - 1, (idx + 1) * chunk - 1)
            raw_beats.append(
                {
                    "beat_id": f"b{idx + 1}",
                    "word_index_start": w_s,
                    "word_index_end": max(w_s, w_e),
                    "visual_intent": f"Micro-beat {idx + 1} synced to narration",
                }
            )

    if total_words == 0 or not raw_beats:
        return [
            AnimationBeat(
                beat_id="b1",
                segment_id=segment_id,
                timing_track_version="1.0",
                word_index_start=0,
                word_index_end=max(0, total_words - 1),
                start_frame=0,
                end_frame=total_frames - 1,
                active_elements=[],
                element_states={},
                visual_intent="Visual explanation synced to narration.",
            )
        ]

    resolved: list[AnimationBeat] = []
    n_beats = len(raw_beats)
    even_span = max(2, total_frames // max(1, n_beats))
    first_hogs_all = (
        n_beats >= 2
        and int(raw_beats[0].get("word_index_start", 0)) == 0
        and int(raw_beats[0].get("word_index_end", total_words - 1)) >= max(1, int(total_words * 0.65))
    )
    for idx, rb in enumerate(raw_beats):
        w_start = max(0, min(total_words - 1, int(rb.get("word_index_start", 0))))
        w_end = max(w_start, min(total_words - 1, int(rb.get("word_index_end", total_words - 1))))

        if first_hogs_all:
            s_frame = idx * even_span
            e_frame = (total_frames - 1) if idx == n_beats - 1 else min(total_frames - 2, (idx + 1) * even_span - 1)
        else:
            s_frame = track.words[w_start].start_frame or 0
            e_frame = track.words[w_end].end_frame or (s_frame + even_span - 1)
            if idx == 0:
                s_frame = 0
            if resolved and s_frame <= resolved[-1].end_frame:
                s_frame = resolved[-1].end_frame + 1
                remaining = max(1, n_beats - idx)
                e_frame = s_frame + max(1, (total_frames - s_frame) // remaining) - 1
            if idx == n_beats - 1:
                e_frame = total_frames - 1
            else:
                max_end = total_frames - 1 - (n_beats - 1 - idx) * 2
                e_frame = max(s_frame + 1, min(max_end, e_frame))

        resolved.append(
            AnimationBeat(
                beat_id=str(rb.get("beat_id") or f"b{idx + 1}"),
                segment_id=segment_id,
                timing_track_version="1.0",
                word_index_start=w_start,
                word_index_end=w_end,
                start_frame=s_frame,
                end_frame=e_frame,
                active_elements=list(rb.get("active_elements", [])),
                element_states={str(k): str(v) for k, v in (rb.get("element_states") or {}).items()},
                visual_intent=str(rb.get("visual_intent", "")),
            )
        )
    return resolved


async def direct_scene(
    script: SceneScript,
    timing_track: SceneTimingTrack,
    kb: TopicKnowledgeBase,
    prev_archetype: str | None = None,
    prev_scene_spec: SceneSpec | None = None,
) -> SceneSpec:
    """Produce a lightweight, word-indexed SceneSpec for a single macro-scene."""
    cfg = get_config()
    total_frames = max(30, timing_track.total_frames or 30)
    narration_hash = compute_content_hash(script.narration_script)

    if not cfg.api_key or cfg.api_key == "your-api-key-here":
        return _offline_scene_spec(script, timing_track, total_frames, narration_hash)

    prev_context = ""
    if prev_scene_spec:
        prev_ids = [e.element_id for e in prev_scene_spec.persistent_elements]
        prev_context = (
            f"\nPrevious Scene Continuity ({prev_scene_spec.scene_id}): "
            f"metaphor={prev_scene_spec.visual_metaphor!r}, persistent_elements={prev_ids}. "
            "Reuse element_ids where the same system/diagram evolves.\n"
        )

    prompt = (
        f"Topic: {kb.topic}\n"
        f"Scene ID: {script.scene_id}\n"
        f"Title: {script.title}\n"
        f"Rough Visual Idea: {script.rough_visual_idea}\n"
        f"Preferred Renderer: {script.preferred_renderer or 'auto'}\n"
        f"Total Frames ({timing_track.fps}fps): {total_frames}\n"
        f"{prev_context}\n"
        f"Indexed Words:\n{_format_indexed_words(timing_track)}\n\n"
        f"Relevant Equations: {kb.equations}\n"
        f"Relevant Examples: {kb.examples}"
    )
    data = await ask_json(
        prompt=prompt,
        system_prompt=DIRECTOR_SYSTEM_PROMPT,
        temperature=0.35,
    )
    if not data.get("beats") or not data.get("visual_metaphor"):
        data = await ask_json(
            prompt=(
                f"{prompt}\n\nIMPORTANT: Return ONLY a valid JSON object with top-level keys "
                '"title", "objective", "visual_metaphor", "renderer", "archetype", '
                '"visual_payload", "persistent_elements", and a non-empty "beats" array.'
            ),
            system_prompt=DIRECTOR_SYSTEM_PROMPT,
            temperature=0.2,
        )
    persistent = [
        PersistentElement(**pe)
        for pe in data.get("persistent_elements", [])
        if isinstance(pe, dict) and pe.get("element_id")
    ]
    beats = _resolve_beat_frames(
        data.get("beats", []), timing_track, segment_id=script.scene_id
    )
    renderer = data.get("renderer") or script.preferred_renderer or "remotion"
    if renderer not in ("manim", "remotion"):
        renderer = "remotion"

    inferred_arch, inferred_payload = _infer_remotion_archetype(script)
    degraded_reason: str | None = None
    if not data.get("archetype") and renderer == "remotion":
        degraded_reason = "Director omitted archetype; routed to custom_svg bespoke scene"
    elif renderer == "remotion" and not data.get("visual_payload") and data.get("archetype") not in ("custom_svg",):
        degraded_reason = "Director omitted visual_payload; used topic-grounded fallback"

    archetype = data.get("archetype") or ("custom_svg" if renderer == "remotion" else None)
    valid_archetypes = {
        "custom_svg",
        "data_story",
        "animated_flowchart",
        "token_matrix_sim",
        "comparison_split",
        "formula_substitution",
        "editorial_quote",
    }
    if renderer == "remotion" and archetype not in valid_archetypes:
        degraded_reason = f"Unknown archetype {archetype!r}; routed to custom_svg bespoke scene"
        archetype = "custom_svg"
    if renderer == "remotion" and archetype == prev_archetype and archetype not in ("custom_svg", "animated_flowchart"):
        cycle = ["animated_flowchart", "comparison_split", "editorial_quote", "formula_substitution"]
        archetype = next((a for a in cycle if a != prev_archetype), "animated_flowchart")
        if not data.get("visual_payload"):
            _, inferred_payload = _infer_remotion_archetype(
                SceneScript(
                    scene_id=script.scene_id,
                    order=script.order,
                    title=script.title,
                    narration_script=script.narration_script + (
                        " vs compare" if archetype == "comparison_split"
                        else " quote insight" if archetype == "editorial_quote"
                        else " memory bytes" if archetype == "formula_substitution"
                        else ""
                    ),
                    rough_visual_idea=script.rough_visual_idea,
                )
            )
    raw_vp = data.get("visual_payload")
    if isinstance(raw_vp, list):
        raw_vp = {"items": raw_vp}
    elif not isinstance(raw_vp, dict):
        raw_vp = None
    visual_payload = raw_vp or (inferred_payload if renderer == "remotion" else {})
    title = str(data.get("title") or script.title)
    if title.lower().startswith("part ") and len(title) <= 8:
        title = inferred_payload.get("subtitle", script.title)

    t_in = data.get("transition_in", "fade")
    if t_in not in ("cut", "camera_zoom", "morph", "fade"):
        t_in = "fade"
    t_out = data.get("transition_out", "fade")
    if t_out not in ("cut", "camera_zoom", "morph", "fade"):
        t_out = "morph"

    return SceneSpec(
        scene_id=script.scene_id,
        title=title,
        objective=str(data.get("objective", title)),
        visual_metaphor=str(data.get("visual_metaphor", script.rough_visual_idea or title)),
        renderer=renderer,
        archetype=archetype,
        visual_payload=visual_payload,
        transition_in=t_in,
        transition_out=t_out,
        persistent_elements=persistent,
        duration_frames=total_frames,
        fps=timing_track.fps,
        narration_hash=narration_hash,
        beats=beats,
        render_status="DEGRADED" if degraded_reason else "SUCCESS",
        degraded_reason=degraded_reason,
    )


def _offline_scene_spec(
    script: SceneScript,
    track: SceneTimingTrack,
    total_frames: int,
    narration_hash: str,
) -> SceneSpec:
    """Deterministic SceneSpec splitting sentences into word-indexed AnimationBeats."""
    n_words = max(1, len(track.words))
    mid = max(0, n_words // 2 - 1)
    if script.preferred_renderer == "manim":
        elements = [
            PersistentElement(element_id="qkv_matrices", kind="matrix", label="Q K V Matrices"),
            PersistentElement(element_id="kv_formula", kind="equation", label="KV Cache Memory"),
        ]
        raw_beats = [
            {
                "beat_id": "b1",
                "word_index_start": 0,
                "word_index_end": mid,
                "active_elements": ["qkv_matrices"],
                "element_states": {"qkv_matrices": "cache_locked"},
                "visual_intent": "Show past Key and Value slices locked in cache while only new Query projects.",
            },
            {
                "beat_id": "b2",
                "word_index_start": min(n_words - 1, mid + 1),
                "word_index_end": n_words - 1,
                "active_elements": ["qkv_matrices", "kv_formula"],
                "element_states": {"qkv_matrices": "shrunk", "kv_formula": "substituted"},
                "visual_intent": "Transform cached K/V dimensions into the 2 * L * H_kv * d_h * bytes equation with live values.",
            },
        ]
    else:
        elements = [
            PersistentElement(element_id="hook_title", kind="text_callout", label=script.title),
            PersistentElement(element_id="token_grid", kind="matrix", label="Token Recomputation Grid"),
        ]
        raw_beats = [
            {
                "beat_id": "b1",
                "word_index_start": 0,
                "word_index_end": mid,
                "active_elements": ["hook_title", "token_grid"],
                "element_states": {"token_grid": "growing_redundant"},
                "visual_intent": "Kinetic headline with amber highlight transitioning into token matrix recomputing past K/V rows.",
            },
            {
                "beat_id": "b2",
                "word_index_start": min(n_words - 1, mid + 1),
                "word_index_end": n_words - 1,
                "active_elements": ["token_grid"],
                "element_states": {"token_grid": "wasted_compute_highlighted"},
                "visual_intent": "Zoom into redundant amber cells to emphasize O(N^2) wasted compute.",
            },
        ]

    beats = _resolve_beat_frames(raw_beats, track, segment_id=script.scene_id)
    return SceneSpec(
        scene_id=script.scene_id,
        title=script.title,
        objective=script.title,
        visual_metaphor=script.rough_visual_idea,
        renderer=script.preferred_renderer or "remotion",
        transition_in="fade",
        transition_out="camera_zoom",
        persistent_elements=elements,
        duration_frames=total_frames,
        fps=track.fps,
        narration_hash=narration_hash,
        beats=beats,
        render_status="DEGRADED",
        degraded_reason="Offline/no-API-key fallback",
    )
