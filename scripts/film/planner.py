"""Optional free-AI story planner.

The AI's only job is to write a story plan JSON.  Rendering never depends on
it: with no API key (or if the AI returns an invalid plan) the built-in
story library is used, so films keep working with no premium subscription.

Supported free tiers via one secret, DIRECTOR_API_KEY:
  - Gemini (default): https://generativelanguage.googleapis.com
  - Grok / any OpenAI-compatible endpoint: set DIRECTOR_API_BASE + model.
"""
import json
import os
import urllib.request

from .actions import EMOTIONS, PROP_TYPES, THEMES, VERBS
from .plan import LIBRARY, PlanError, library_plan, validate

PROMPT = """You write story plans for a wordless 30-second stick-figure film.
Characters: "yellow" (Yellow Hero) and "teal" (Teal Friend) only.
Reply with ONLY a JSON object, no markdown, in this shape:
{"title": "...", "duration_seconds": 30, "theme": one of THEMES,
 "actors": {"yellow": {"x": -4, "face": 1}, "teal": {"x": -2.5, "face": 1}},
 "props": [{"id": "gem", "type": one of PROP_TYPES, "x": 3.5, "z": 0}],
 "actions": [{"actor": "yellow", "verb": one of VERBS, "start": 0,
              "duration": 2, "emotion": one of EMOTIONS,
              "params": {"to_x": 0, "to_z": 0, "prop": "gem", "face": 1}}]}
Rules: clear goal, obstacle, attempt, consequence, payoff. First 3 seconds
show hero + goal. No dialogue. Actions for one actor must not overlap.
Walk max 2.2 units/s, run max 4.5, push/pull max 1.6. Ground is z=0,
x from -6 to 6. End with celebrate or idle. Story idea: IDEA
""".replace("THEMES", str(list(THEMES))).replace(
    "PROP_TYPES", str(list(PROP_TYPES))).replace(
    "VERBS", str(list(VERBS))).replace("EMOTIONS", str(list(EMOTIONS)))


def _post(url, payload, headers):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read())


def ai_plan(idea, api_key=None, base=None, model=None):
    api_key = api_key or os.environ.get("DIRECTOR_API_KEY", "")
    if not api_key:
        raise PlanError("no DIRECTOR_API_KEY")
    base = base or os.environ.get("DIRECTOR_API_BASE", "")
    prompt = PROMPT.replace("IDEA", idea or "a rescue and a funny payoff")
    if base:  # Grok / OpenAI-compatible
        model = model or os.environ.get("DIRECTOR_MODEL", "grok-3-mini")
        data = _post(base.rstrip("/") + "/chat/completions",
                     {"model": model, "temperature": .7,
                      "messages": [{"role": "user", "content": prompt}]},
                     {"Authorization": f"Bearer {api_key}"})
        text = data["choices"][0]["message"]["content"]
    else:  # Gemini free tier
        model = model or os.environ.get("DIRECTOR_MODEL", "gemini-2.0-flash")
        data = _post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}",
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"responseMimeType": "application/json"}},
            {})
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    return validate(json.loads(text))


def choose_plan(story="gem-rescue", idea="", use_ai=False):
    """AI plan when asked and possible; library story otherwise. Never fails
    just because the AI/key is missing."""
    if use_ai:
        try:
            return ai_plan(idea), "ai"
        except Exception as exc:  # noqa: BLE001 - fallback is the point
            print(f"AI planner unavailable ({exc}); using library story")
    if story not in LIBRARY:
        story = "gem-rescue"
    return library_plan(story), "library"
