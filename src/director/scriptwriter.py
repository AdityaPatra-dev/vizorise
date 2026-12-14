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
from src.knowledge.researcher import ask_json
from src.llm.client import get_config

SCRIPT_SYSTEM_PROMPT = """You are an elite technical video scriptwriter (like 3Blue1Brown or ZacharyLLM).
Write a deeply explained, punchy, visual-first narration script split into sequential macro-scenes (~15-35s each) totaling roughly the target duration.

CRITICAL RULES (ZacharyLLM Educational Style):
1. STORY-FIRST ARC: Structure scenes as: (a) Relatable problem in one concrete scenario (`running_example` from KnowledgeBase when applicable), (b) Naive/baseline attempt and why it fails visually, (c) Core mechanism with plain-English intuition behind any math/code, (d) Side-by-side comparison or tradeoff on the same scenario.
2. CONCRETE CLAUSES + VISUAL CUES: Every sentence MUST correspond to a visible change on screen (a scatter line rotating, error boxes shrinking, a packet moving, a code line highlighting, a metric counting down). Emit `visual_cues` listing each visual event in order.
3. ADAPTIVE PACING: Use crisp, natural spoken narration (~130-150 wpm). Only insert `[pause:1.5s]` or `[pause:2.5s]` right after a complex equation or plot completes—never mid-sentence.
4. Choose `preferred_renderer` per scene:
   - "remotion" for `data_story` (scatter plots, error boxes, KaTeX math, bar series), `animated_flowchart` (system flows, pseudocode), `comparison_split`, `formula_substitution`, and `custom_svg`.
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
      "visual_cues": ["mount baseline plot", "rotate fitted line", "grow error bars"],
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
        return _offline_scripts_fallback(kb)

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
        return _offline_scripts_fallback(kb)
    return scripts


def _offline_scripts_fallback(kb: TopicKnowledgeBase) -> list[SceneScript]:
    """Deterministic vertical-slice scripts for offline testing (especially KV Caching)."""
    if "kv" in kb.topic.lower() and "cach" in kb.topic.lower():
        return [
            SceneScript(
                scene_id="scene_01_hook",
                order=1,
                title="The Redundant Recomputation Problem",
                narration_script=(
                    "Every time a language model generates one new token, "
                    "it would normally recompute keys and values for every single token before it. "
                    "That means generating a thousand tokens wastes most of its compute repeating old work."
                ),
                rough_visual_idea="Kinetic hook highlighting 'one new token' -> token grid growing row by row showing redundant K/V recomputation in amber.",
                preferred_renderer="remotion",
            ),
            SceneScript(
                scene_id="scene_02_kv_cache",
                order=2,
                title="How KV Caching Solves It",
                narration_script=(
                    "KV caching fixes this by storing past key and value vectors in memory. "
                    "Now, only the newest query is projected, while cached keys and values are simply read back. "
                    "For each token, the cache stores two matrices across layers, KV heads, and head size."
                ),
                rough_visual_idea="Manim/matrix visualization: Q, K, V slices where past K and V lock into cache, new Q attends to cached K/V, morphing into the KV bytes/token equation with live numbers.",
                preferred_renderer="manim",
            ),
        ]

    return [
        SceneScript(
            scene_id="scene_01_intro",
            order=1,
            title=kb.topic,
            narration_script=(
                f"Let's build a clear visual intuition for {kb.topic}. "
                f"{kb.claims[0].statement if kb.claims else ''} "
                f"Watch how each piece connects step by step."
            ),
            rough_visual_idea=f"Kinetic title intro transitioning into a progressive visual diagram of {kb.topic}.",
            preferred_renderer="remotion",
        )
    ]
