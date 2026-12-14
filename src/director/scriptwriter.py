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

SCRIPT_SYSTEM_PROMPT = """You are an elite technical video scriptwriter (like 3Blue1Brown or ZacharyLLM).
Every single scene in this video will be 100% dynamically generated from scratch (there are NO pre-built templates or fallback scenes).
Write a deeply explained, punchy, visual-first narration script split into sequential macro-scenes (~15-35s each) totaling roughly the target duration.

CRITICAL RULES (Richly Populated, Object-Dense, Speaker-Triggered Visuals):
1. STORY-FIRST ARC: Structure scenes as: (a) Relatable problem in one concrete scenario (`running_example` from KnowledgeBase when applicable), (b) Naive/baseline attempt and why it fails visually, (c) Core mechanism with plain-English intuition behind any math/code, (d) Side-by-side comparison or tradeoff on the same scenario.
2. WRITE FOR VISUAL SHOWING (ZERO ABSTRACT FILLER & READABLE SCALE): Write concrete, visualizable narration where EVERY clause introduces, moves, highlights, compares, or transforms a specific visual object on screen. When illustrating large datasets (e.g. 10,000 items or 1M requests), NEVER ask to draw 10,000 literal tiles/boxes—always show a **readable 8-12 element sample** (with real numbers/labels) paired with a `BarSeries` or `ScatterPlot` or counter for scale. Never write vague essay sentences that leave the screen idle.
3. SPEAKER-TRIGGERED OBJECT LIFECYCLE: Emit detailed `visual_cues` in exact spoken order using the format `"[on '<trigger words>'] <action: mount/move/highlight/remove specific object>"`. Explicitly note when old objects should exit so non-required items are cleared before new ones enter.
4. ADAPTIVE PACING: Use crisp, natural spoken narration (~130-150 wpm). Only insert `[pause:1.5s]` or `[pause:2.5s]` right after a complex equation or plot completes—never mid-sentence.
5. Choose `preferred_renderer` per scene:
   - "remotion" for dynamic custom React/SVG compositions (data plots, error boxes, KaTeX math, system flows, code windows, comparisons, custom diagrams).
   - "manim" for continuous geometry, vector projections, calculus curves, or 3D-like transformations.
5. Return ONLY valid JSON:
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
        f"Target duration: ~{target_duration_sec}s (~{target_words} words total across ~{target_scenes} sequential scenes)\n\n"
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
