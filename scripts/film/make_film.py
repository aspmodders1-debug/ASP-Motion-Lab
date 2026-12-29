"""Pick a story plan and write plan.json (workflow step 1).

  python scripts/film/make_film.py --story gem-rescue --out plan.json
  python scripts/film/make_film.py --use-ai --idea "barish mein rescue" --out plan.json
  python scripts/film/make_film.py --plan-json '{...}' --out plan.json

AI is optional and only writes the JSON; without a key or on any AI error
the built-in library story is used.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.film.plan import compile_timeline, validate  # noqa: E402
from scripts.film.planner import choose_plan  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--story", default="gem-rescue")
    ap.add_argument("--idea", default="")
    ap.add_argument("--use-ai", action="store_true")
    ap.add_argument("--plan-json", default="")
    ap.add_argument("--out", type=Path, default=Path("plan.json"))
    args = ap.parse_args()
    if args.plan_json.strip():
        plan, source = validate(json.loads(args.plan_json)), "input"
    else:
        plan, source = choose_plan(args.story, args.idea, args.use_ai)
    compiled = compile_timeline(plan)  # fail here, not mid-render
    args.out.write_text(json.dumps(plan, indent=2))
    print(json.dumps({"title": plan["title"], "source": source,
                      "duration_seconds": plan["duration_seconds"],
                      "frames": compiled["frames"],
                      "audio_cues": len(compiled["cues"])}))


if __name__ == "__main__":
    main()
