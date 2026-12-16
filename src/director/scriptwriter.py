"""
Vizorise Educational Scriptwriter
---------------------------------
Converts a TopicKnowledgeBase into short, visualizable macro-scene scripts
(15-45s each, plus optional 1-3s kinetic interludes) designed specifically
for visual explanation rather than essay-style narration.
"""

from __future__ import annotations

import json
import re

from src.config import SceneScript, TopicKnowledgeBase
from src.knowledge.researcher import StageValidationError, ask_json
from src.llm.client import get_config

SCRIPT_SYSTEM_PROMPT = """You are a master technical teacher and video scriptwriter (like 3Blue1Brown or ZacharyLLM).
Every scene is 100% dynamically generated from scratch (NO templates or fallbacks). Your job is to **genuinely teach a human student** from intuition to concrete mastery in sequential macro-scenes (~15-30s each).

PEDAGOGY & VISUAL-SHOWING RULES:
1. TEACH WHY BEFORE HOW: Structure the arc as: (a) Concrete problem & why the naive baseline is slow/broken, (b) Core insight in plain English, (c) Step-by-step worked example with **real numbers/values** (e.g. a 10-element sorted array `[2,5,8,12,16,23,38,56,72,91]` tracing exact `low`, `mid`, `high` steps), (d) Complexity/tradeoff payoff + pseudocode/formula.
2. WRITE FOR VISUAL SHOWING (NO EMPTY TALK): Every clause must introduce, move, highlight, or compare a specific visual object on screen. For large scale (1,000 or 1M items), show a **readable 8-12 element sample** paired with a chart or counter—never ask to draw 1,000 tiny boxes.
3. SPEAKER-TRIGGERED LIFECYCLE: Emit `visual_cues` in spoken order: `"[on '<trigger words>'] <mount/move/highlight/dock/remove specific object>"`.
4. PACING: Crisp, conversational teaching (~130-150 wpm). Use `[pause:1.5s]` only after a key insight or formula settles.
5. `preferred_renderer`: `"remotion"` for custom React/SVG diagrams, arrays, code windows, tables, formulas, and charts; `"manim"` for continuous geometry, vectors, or calculus curves.
6. Return ONLY valid JSON:
{
  "scenes": [
    {
      "scene_id": "scene_01",
      "order": 1,
      "title": "...",
      "narration_script": "...",
      "rough_visual_idea": "...",
      "visual_cues": ["mount baseline plot on 'flat guess'", "rotate fitted line on 'tilt the line'", "shrink error boxes on 'drops'"],
      "preferred_renderer": "remotion"
    }
  ]
}"""


async def write_scene_scripts(
    kb: TopicKnowledgeBase,
    target_duration_sec: int = 55,
) -> list[SceneScript]:
    """Generate visualizable SceneScripts from a TopicKnowledgeBase."""
    cfg = get_config()
    if not cfg.api_key or cfg.api_key == "your-api-key-here":
        raise StageValidationError("LLM_API_KEY is not configured; cannot write dynamic scene scripts.")

    target_words = max(60, int(target_duration_sec * 2.3))
    target_scenes = max(3, min(14, round(target_duration_sec / 22)))
    prompt = (
        f"Topic: {kb.topic}\n"
        f"Audience: {kb.audience}\n"
        f"Target duration: ~{target_duration_sec}s (~{target_words} words total across ~{target_scenes} sequential scenes)\n"
        f"Locked Running Example (MUST use these exact values consistently across scenes): {kb.running_example}\n\n"
        f"Knowledge Base:\n{kb.model_dump_json(indent=2)}"
    )
    data = await ask_json(
        prompt=prompt,
        system_prompt=SCRIPT_SYSTEM_PROMPT,
        temperature=0.4,
    )
    raw_scenes = (
        data.get("scenes")
        or data.get("macro_scenes")
        or data.get("chapters")
        or []
    )
    scripts: list[SceneScript] = []
    for idx, item in enumerate(raw_scenes, start=1):
        if not isinstance(item, dict):
            continue
        narration = str(item.get("narration_script") or item.get("narration") or "").strip()
        if not narration:
            continue
        scripts.append(
            SceneScript(
                scene_id=item.get("scene_id") or f"scene_{idx:02d}",
                order=int(item.get("order", idx)),
                title=str(item.get("title", f"Part {idx}")),
                narration_script=narration,
                rough_visual_idea=str(item.get("rough_visual_idea", "")).strip(),
                preferred_renderer=item.get("preferred_renderer"),
                visual_cues=[str(c) for c in (item.get("visual_cues") or [])],
            )
        )
    if not scripts:
        raise StageValidationError(f"Scriptwriter returned 0 valid dynamic scenes for {kb.topic!r}")
    return scripts
