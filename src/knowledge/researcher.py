"""
Vizorise Topic Knowledge Engine
-------------------------------
Builds a source-grounded TopicKnowledgeBase (claims, mental models, analogies,
equations, misconceptions, and concrete examples) from a topic prompt and
optional user-provided reference text.
"""

from __future__ import annotations

import json
import re
from typing import Optional

from src.config import TopicKnowledgeBase, VerifiedClaim
from src.llm.client import get_config, simple_prompt


def extract_json_object(raw: str) -> dict:
    """Extract the largest valid JSON object from an LLM response."""
    import ast

    stripped = raw.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        try:
            direct = json.loads(stripped)
            if isinstance(direct, dict):
                return direct
        except json.JSONDecodeError:
            pass

    candidates: list[str] = []
    for fence in re.findall(r"```(?:json)?\s*([\s\S]*?)```", raw):
        candidates.append(fence.strip())
    candidates.append(raw.strip())

    decoder = json.JSONDecoder()
    best_obj: dict | None = None
    best_score = -1

    for text in candidates:
        for idx, ch in enumerate(text):
            if ch != "{":
                continue
            snippet = text[idx:]
            cleaned = re.sub(r"//[^\n]*", "", snippet)
            cleaned = re.sub(r",\s*([}\]])", r"\1", cleaned)
            fixed_tex = re.sub(r'\\([tfnr])(?=[a-zA-Z])', r'\\\\\1', cleaned)
            fixed_tex = re.sub(r'\\(?!["\\/bfnrtu])', r"\\\\", fixed_tex)
            for attempt_str in (snippet, cleaned, fixed_tex):
                try:
                    obj, _ = decoder.raw_decode(attempt_str)
                    if isinstance(obj, dict):
                        score = len(json.dumps(obj))
                        if score > best_score:
                            best_obj, best_score = obj, score
                        break
                except json.JSONDecodeError:
                    pass
            else:
                end = snippet.rfind("}")
                if end != -1:
                    try:
                        obj = ast.literal_eval(snippet[: end + 1])
                        if isinstance(obj, dict):
                            score = len(str(obj))
                            if score > best_score:
                                best_obj, best_score = obj, score
                    except Exception:
                        pass

    if best_obj is not None:
        return best_obj
    raise ValueError(f"Could not extract valid JSON object from response: {raw[:300]!r}")


async def ask_json(
    prompt: str,
    system_prompt: str,
    temperature: float = 0.3,
) -> dict:
    """Call LLM and guarantee a parsed JSON dict (with clean fallback + 1 repair retry)."""
    cfg = get_config()
    use_json_mode = not (cfg.base_url and ("127.0.0.1" in cfg.base_url or "localhost" in cfg.base_url))
    try:
        kwargs = {"response_format": {"type": "json_object"}} if use_json_mode else {}
        raw = await simple_prompt(
            prompt=prompt,
            system_prompt=system_prompt,
            model=cfg.storyboard_model,
            temperature=temperature,
            **kwargs,
        )
    except Exception:
        raw = await simple_prompt(
            prompt=prompt,
            system_prompt=system_prompt,
            model=cfg.storyboard_model,
            temperature=temperature,
        )

    try:
        parsed = extract_json_object(raw)
        if parsed and list(parsed.keys()) != [""]:
            return parsed
    except ValueError:
        pass

    repair_prompt = (
        "Your previous response was not valid JSON. "
        "Convert it into ONLY a single valid JSON object (no markdown, no prose, no code fences):\n\n"
        f"{raw[:4000]}"
    )
    repaired = await simple_prompt(
        prompt=repair_prompt,
        system_prompt="You are a strict JSON formatter. Return ONLY a single valid JSON object.",
        model=cfg.storyboard_model,
        temperature=0.1,
    )
    return extract_json_object(repaired)


RESEARCH_SYSTEM_PROMPT = """You are an expert technical educator and researcher.
Given a topic, target audience, and optional source material, extract a structured, factually accurate knowledge base for creating a clear, visual explainer video.
Return ONLY valid JSON matching this schema:
{
  "claims": [{"statement": "...", "source": "...", "verified": true}],
  "mental_models": ["..."],
  "analogies": ["..."],
  "equations": ["..."],
  "misconceptions": ["..."],
  "examples": ["..."],
  "running_example": "One concrete persistent scenario & dataset (e.g., 200 delivery orders across a city, or 10k API requests) reused across all scenes when appropriate."
}
Keep claims concise, accurate, and grounded in the provided source when one is given."""


class StageValidationError(RuntimeError):
    """Raised when an upstream knowledge/script stage returns invalid or empty output."""


def _to_str_list(items: object) -> list[str]:
    if not isinstance(items, list):
        return []
    out: list[str] = []
    for item in items:
        if isinstance(item, str):
            out.append(item)
        elif isinstance(item, dict):
            parts = [f"{k}: {v}" for k, v in item.items() if k != "id" and v]
            out.append(" | ".join(parts) if parts else json.dumps(item))
        else:
            out.append(str(item))
    return out


async def research_topic(
    topic: str,
    audience: str = "technical_curious",
    source_text: Optional[str] = None,
) -> TopicKnowledgeBase:
    """Research a topic and return a structured TopicKnowledgeBase."""
    cfg = get_config()
    if not cfg.api_key or cfg.api_key == "your-api-key-here":
        raise StageValidationError("LLM_API_KEY is not configured; cannot research topic dynamically.")

    source_block = f"\n\nUSER SOURCE MATERIAL:\n{source_text[:6000]}" if source_text else ""
    prompt = (
        f"Topic: {topic}\n"
        f"Target Audience: {audience}\n"
        f"Extract 4-6 verified claims, 2-3 mental models, 1-2 analogies, "
        f"key equations/formulas (if applicable), 1-2 common misconceptions, "
        f"and 2-3 concrete numerical or real-world examples.{source_block}"
    )
    data = await ask_json(
        prompt=prompt,
        system_prompt=RESEARCH_SYSTEM_PROMPT,
        temperature=0.3,
    )
    if not data.get("claims"):
        data = await ask_json(
            prompt=f"{prompt}\n\nIMPORTANT: Top-level JSON MUST include a non-empty \"claims\" array.",
            system_prompt=RESEARCH_SYSTEM_PROMPT,
            temperature=0.2,
        )
    claims = [
        VerifiedClaim(**c) if isinstance(c, dict) else VerifiedClaim(statement=str(c))
        for c in data.get("claims", [])
    ]
    if not claims:
        raise StageValidationError(f"Invalid topic research for {topic!r}: 0 claims returned")
    return TopicKnowledgeBase(
        topic=topic,
        audience=audience,
        claims=claims,
        mental_models=_to_str_list(data.get("mental_models", [])),
        analogies=_to_str_list(data.get("analogies", [])),
        equations=_to_str_list(data.get("equations", [])),
        misconceptions=_to_str_list(data.get("misconceptions", [])),
        examples=_to_str_list(data.get("examples", [])),
        running_example=str(data.get("running_example", "")),
    )
