"""All Groq API calls. Three prompting techniques are combined here:
 1. Rule-based   -> prompts/01_rules_system.md        (hard rules, always the system message)
 2. Structured   -> prompts/02_brief_structured.md    (fixed headings)
                    prompts/03_allocation_structured.md (strict JSON schema, validated in code)
 3. Contextual   -> prompts/00_context_template.md    (computed tables injected into the prompt)
                    prompts/04_followup_contextual.md (context + chat history for follow-ups)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from groq import APIConnectionError, APIStatusError, AuthenticationError, Groq, RateLimitError

MODEL = "openai/gpt-oss-120b"
PROMPT_DIR = Path(__file__).parent / "prompts"
ALLOWED_ACTIONS = {"increase", "decrease", "hold"}
REQUIRED_KEYS = {"zone", "hour_window", "action", "driver_change_pct", "reason", "evidence"}


class LLMError(Exception):
    """Message is shown directly in the UI."""


def load_prompt(name: str) -> str:
    return (PROMPT_DIR / name).read_text(encoding="utf-8")


def render(template: str, values: dict) -> str:
    for k, v in values.items():
        template = template.replace("{{" + k + "}}", str(v))
    return template


def build_system(ctx_values: dict) -> str:
    """Technique 1 (rules) + Technique 3 (context) -> system message."""
    rules = load_prompt("01_rules_system.md")
    context = render(load_prompt("00_context_template.md"), ctx_values)
    return rules + "\n\n" + context


def _call(api_key: str | None, messages: list[dict], json_mode: bool = False) -> str:
    if not api_key:
        raise LLMError("GROQ_API_KEY not found. Add it to Streamlit Secrets or a local .env file.")
    kwargs = dict(model=MODEL, messages=messages, temperature=0.2, max_tokens=4000)
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    try:
        resp = Groq(api_key=api_key, timeout=45).chat.completions.create(**kwargs)
    except AuthenticationError:
        raise LLMError("Groq rejected the API key. Check GROQ_API_KEY.")
    except RateLimitError:
        raise LLMError("Groq rate limit reached. Wait a minute and try again.")
    except APIConnectionError:
        raise LLMError("Could not reach Groq. Check your internet connection and retry.")
    except APIStatusError as e:
        raise LLMError(f"Groq API error (status {e.status_code}). Please retry.")
    text = (resp.choices[0].message.content or "").strip()
    if not text:
        raise LLMError("The model returned an empty answer. Please try again.")
    return text


def generate_brief(api_key, ctx_values) -> str:
    task = load_prompt("02_brief_structured.md")
    text = _call(api_key, [{"role": "system", "content": build_system(ctx_values)},
                           {"role": "user", "content": task}])
    if "## 1." not in text or "## 6." not in text:      # structure check
        raise LLMError("The AI brief did not follow the required structure. Click Generate again.")
    return text


def parse_allocation(text: str, valid_zones: list[str] | None = None) -> list[dict]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.M).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        raise LLMError("The AI returned invalid JSON for allocation. Please click again.")
    recs = data.get("recommendations") if isinstance(data, dict) else None
    if not isinstance(recs, list) or not recs:
        raise LLMError("The AI returned no allocation recommendations. Please click again.")
    for r in recs:
        if not isinstance(r, dict) or not REQUIRED_KEYS.issubset(r):
            raise LLMError("An allocation item is missing required fields. Please click again.")
        if str(r["action"]).lower() not in ALLOWED_ACTIONS:
            raise LLMError("The AI used an invalid action value. Please click again.")
        if valid_zones and r["zone"] not in valid_zones:
            raise LLMError(f"The AI mentioned an unknown zone ({r['zone']}). Please click again.")
    return recs


def suggest_allocation(api_key, ctx_values, valid_zones) -> list[dict]:
    task = load_prompt("03_allocation_structured.md")
    text = _call(api_key, [{"role": "system", "content": build_system(ctx_values)},
                           {"role": "user", "content": task}], json_mode=True)
    return parse_allocation(text, valid_zones)


def answer_followup(api_key, ctx_values, history: list[dict], question: str) -> str:
    system = build_system(ctx_values) + "\n\n" + load_prompt("04_followup_contextual.md")
    msgs = [{"role": "system", "content": system}] + history[-6:] + [{"role": "user", "content": question}]
    return _call(api_key, msgs)
