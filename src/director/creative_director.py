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
    CameraMoment,
    PersistentElement,
    SceneScript,
    SceneSpec,
    TopicKnowledgeBase,
    compute_content_hash,
)
from src.knowledge.researcher import StageValidationError, ask_json
from src.llm.client import get_config

DIRECTOR_SYSTEM_PROMPT = """You are the Creative Director for Vizorise, creating 3Blue1Brown / ZacharyLLM-grade visual explanations.
Every single scene is 100% DYNAMICALLY GENERATED from scratch (there are NO pre-built scene templates or fallbacks—only background/font style tokens).
Given a SceneScript and its exact indexed TTS words, design a richly populated, object-controlled SceneSpec:
1. `title`: a crisp, descriptive 3-6 word title (never "Part 1" or "Part 2").
2. `objective`: what the viewer should understand.
3. `visual_metaphor`: a clean, legible visual story that populates EVERY frame from frame 0 onward. NEVER try to draw `N > 20` literal boxes/tiles on screen—for large-N topics (e.g. 10,000 items), show a readable **8-12 item sample** with clear labels paired with a bar chart or counter for scale. Keep the EXACT entities, numbers, and scenario from `Narration`. ALGORITHMIC FIDELITY: when animating an algorithm or math step, model the **exact discrete rules** (e.g. in binary search, only ONE bound moves per step: `low = mid + 1` or `high = mid - 1`, discarding the rejected half while the other bound stays fixed—never converge `low` and `high` symmetrically to the middle).
4. `renderer`: "manim" (continuous math, geometry, vector projections, calculus curves, physics) or "remotion" (dynamic custom React + SVG + charts + formulas + system diagrams).
5. `archetype`: when `renderer` is "remotion", ALWAYS set `archetype` to `"custom_svg"`. When `renderer` is "manim", set `archetype` to `null`.
6. `visual_payload`: scene-specific data/labels/numbers/equations/points needed to populate the screen (do NOT include background_color or font_family; those come from global style tokens).
7. `persistent_elements`: 6-14 fine-grained visual objects (including tiny sub-objects like `metric_badge`, `highlight_ring`, `error_boxes`, `packet_1`, `axis_callout`, `cursor_marker`, etc.) with:
   - `element_id`: unique ID
   - `kind`: e.g., `"plot"`, `"node"`, `"wire"`, `"packet"`, `"equation"`, `"code"`, `"badge"`, `"grid"`, `"cursor"`, `"callout"`
   - `label`: concise display text
   - `zone`: spatial slot (`"top_left" | "top_right" | "left" | "center" | "right" | "bottom" | "full"`) so objects are cleanly arranged without overlap
   - `parent_id`: optional parent `element_id` for tiny child objects
   - `enter_word_index` & `exit_word_index`: exact word indices when the object enters and exits (remove non-required items when moving to a new concept!).
8. `beats`: 6-10 tight, speaker-triggered micro-beats covering sequential, non-overlapping `word_index_start`..`word_index_end` ranges. Instead of blind camera zooming (which crops content), choreograph elements using `element_slots`:
   - `"main"`: maximized in the center of the stage (what the speaker is explaining right now)
   - `"dock_tl"` | `"dock_tr"` | `"dock_bl"` | `"dock_br"` | `"dock_top"` | `"dock_left"` | `"dock_right"`: minimized (`~0.45-0.62` scale) and docked to a corner/side as context when another element takes `"main"`
   - `"hidden"`: cleanly removed when no longer needed
   Each beat MUST specify:
   - `active_elements`: elements visible/active in this beat
   - `exit_elements`: elements to fade out/remove in this beat so non-required items are never left cluttering the frame
   - `element_states`: per-object state (e.g. `"mounted"`, `"highlighted"`, `"moving"`, `"docked"`)
   - `element_slots`: `{element_id: "main" | "dock_tl" | "dock_tr" | ... | "hidden"}` showing which object is maximized in `"main"` and which prior objects minimize to a corner
   - `visual_intent`: exact visual change triggered when the speaker says the words in this range. NEVER put the entire word range on beat 1!

CRITICAL: Output ONLY the single SceneSpec JSON object matching the schema below. Do NOT output package.json, file trees, or React/TSX/Python code.

Return ONLY valid JSON:
{
  "title": "...",
  "objective": "...",
  "visual_metaphor": "...",
  "renderer": "remotion",
  "archetype": "custom_svg",
  "visual_payload": {},
  "transition_in": "fade",
  "transition_out": "morph",
  "persistent_elements": [
    {"element_id": "main_array", "kind": "grid", "label": "...", "zone": "center", "enter_word_index": 0, "exit_word_index": null},
    {"element_id": "formula_card", "kind": "equation", "label": "...", "zone": "center", "enter_word_index": 10, "exit_word_index": null}
  ],
  "beats": [
    {
      "beat_id": "b1",
      "word_index_start": 0,
      "word_index_end": 9,
      "active_elements": ["main_array"],
      "exit_elements": [],
      "element_states": {"main_array": "mounted"},
      "element_slots": {"main_array": "main"},
      "visual_intent": "Triggered as speaker introduces the scenario: maximize main array in center"
    },
    {
      "beat_id": "b2",
      "word_index_start": 10,
      "word_index_end": 18,
      "active_elements": ["main_array", "formula_card"],
      "exit_elements": [],
      "element_states": {"main_array": "docked", "formula_card": "highlighted"},
      "element_slots": {"main_array": "dock_tl", "formula_card": "main"},
      "visual_intent": "Minimize array to top-left corner and maximize formula in main stage"
    }
  ]
}"""


def _format_indexed_words(track: SceneTimingTrack) -> str:
    return " ".join(f"[{i}:{w.word}@f{w.start_frame}]" for i, w in enumerate(track.words))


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
                exit_elements=list(rb.get("exit_elements", [])),
                element_states={str(k): str(v) for k, v in (rb.get("element_states") or {}).items()},
                element_slots={str(k): str(v) for k, v in (rb.get("element_slots") or {}).items()},
                element_positions={
                    str(k): {
                        str(pk): float(pv)
                        for pk, pv in v.items()
                        if isinstance(pv, (int, float)) or (isinstance(pv, str) and pv.replace(".", "", 1).lstrip("-").isdigit())
                    }
                    for k, v in (rb.get("element_positions") or {}).items()
                    if isinstance(v, dict)
                },
                visual_intent=str(rb.get("visual_intent", "")),
            )
        )
    return resolved


def _resolve_camera_moments(
    raw_moments: list[dict],
    track: SceneTimingTrack,
) -> list[CameraMoment]:
    """Anchor LLM camera moments to exact TTS frame boundaries."""
    total_words = len(track.words)
    total_frames = max(30, track.total_frames or 30)
    moments: list[CameraMoment] = []
    for rm in raw_moments:
        if not isinstance(rm, dict):
            continue
        if "frame" in rm and rm["frame"] is not None:
            frame = max(0, min(total_frames - 1, int(rm["frame"])))
        elif total_words > 0:
            w_idx = max(0, min(total_words - 1, int(rm.get("word_index", 0))))
            frame = max(0, min(total_frames - 1, track.words[w_idx].start_frame or 0))
        else:
            frame = 0
        moments.append(
            CameraMoment(
                frame=frame,
                scale=max(0.95, min(1.14, float(rm.get("scale", 1.0)))),
                translate_x=max(-100.0, min(100.0, float(rm.get("translate_x", 0.0)))),
                translate_y=max(-80.0, min(80.0, float(rm.get("translate_y", 0.0)))),
                focus_element=rm.get("focus_element"),
                intent=str(rm.get("intent", "")),
            )
        )
    moments.sort(key=lambda m: m.frame)
    return moments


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
        raise StageValidationError("LLM_API_KEY is not configured; cannot direct dynamic scene.")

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
        f"Narration: {script.narration_script}\n"
        f"Visual Cues: {script.visual_cues}\n"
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
    if isinstance(data.get("scene_spec"), dict):
        data = data["scene_spec"]
    elif isinstance(data.get("SceneSpec"), dict):
        data = data["SceneSpec"]
    for attempt in range(2):
        raw_beats = data.get("beats") or []
        total_words = len(timing_track.words)
        first_hogs_all = (
            len(raw_beats) >= 2
            and total_words > 0
            and int(raw_beats[0].get("word_index_start", 0)) == 0
            and int(raw_beats[0].get("word_index_end", total_words - 1)) >= max(1, int(total_words * 0.65))
        )
        if raw_beats and data.get("visual_metaphor") and not first_hogs_all:
            break
        retry_data = await ask_json(
            prompt=(
                f"{prompt}\n\nIMPORTANT: Return ONLY a valid JSON object with top-level keys "
                '"title", "objective", "visual_metaphor", "renderer", "archetype", '
                '"visual_payload", "persistent_elements", "camera_moments", and a non-empty "beats" array. '
                "Each beat MUST cover a distinct sequential subset of word_index_start..word_index_end "
                "(do NOT put >=65% of words on beat 1!)."
            ),
            system_prompt=DIRECTOR_SYSTEM_PROMPT,
            temperature=0.2,
        )
        if isinstance(retry_data.get("scene_spec"), dict):
            retry_data = retry_data["scene_spec"]
        elif isinstance(retry_data.get("SceneSpec"), dict):
            retry_data = retry_data["SceneSpec"]
        if retry_data.get("beats") and retry_data.get("visual_metaphor"):
            data = retry_data
    if not data.get("beats") or not data.get("visual_metaphor"):
        raise StageValidationError(f"Creative Director returned incomplete SceneSpec for {script.scene_id!r}")
    persistent = [
        PersistentElement(**pe)
        for pe in data.get("persistent_elements", [])
        if isinstance(pe, dict) and pe.get("element_id")
    ]
    beats = _resolve_beat_frames(
        data.get("beats", []), timing_track, segment_id=script.scene_id
    )
    camera_moments = _resolve_camera_moments(
        data.get("camera_moments", []), timing_track
    )
    renderer = data.get("renderer") or script.preferred_renderer or "remotion"
    if renderer not in ("manim", "remotion"):
        renderer = "remotion"

    archetype = "custom_svg" if renderer == "remotion" else None
    raw_vp = data.get("visual_payload")
    if isinstance(raw_vp, list):
        raw_vp = {"items": raw_vp}
    elif not isinstance(raw_vp, dict):
        raw_vp = {}
    visual_payload = raw_vp
    title = str(data.get("title") or script.title)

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
        camera_moments=camera_moments,
        duration_frames=total_frames,
        fps=timing_track.fps,
        narration_hash=narration_hash,
        beats=beats,
        render_status="SUCCESS",
        degraded_reason=None,
    )
