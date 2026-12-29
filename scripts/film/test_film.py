"""Tests for the film plan/action library. Run: python -m pytest scripts/film/test_film.py
or plain: python scripts/film/test_film.py"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.film.actions import VERBS, planted_feet  # noqa: E402
from scripts.film.plan import LIBRARY, PlanError, compile_timeline, library_plan, validate  # noqa: E402
from scripts.film.planner import choose_plan  # noqa: E402


def test_library_stories_compile():
    for name in LIBRARY:
        out = compile_timeline(library_plan(name))
        assert out["frames"] == int(out["plan"]["duration_seconds"] * 30)
        assert len(out["timeline"]) == out["frames"]
        assert out["cues"], name
        assert all(0 <= c["time"] < out["plan"]["duration_seconds"] for c in out["cues"])


def test_no_teleporting():
    for name in LIBRARY:
        out = compile_timeline(library_plan(name))
        for actor in ("yellow", "teal"):
            prev = None
            for entry in out["timeline"]:
                st = entry["actors"][actor]
                if prev is not None:
                    step = math.hypot(st.x - prev.x, st.z - prev.z)
                    assert step < .45, (name, actor, entry["frame"], step)
                prev = st


def test_planted_feet_do_not_slide():
    # during stance a planted foot must stay at the same world x
    seen = {}
    for i in range(200):
        x = i * .02
        feet = planted_feet(x, 0, 1, .7)
        for k, (fx, fz) in feet.items():
            if fz <= .065:  # stance
                if k in seen and abs(fx - seen[k]) > .001 and fx > seen[k] + .5:
                    seen[k] = fx  # new stride planted ahead: fine
                elif k in seen:
                    assert abs(fx - seen[k]) < .12, (k, x, fx, seen[k])
                seen[k] = fx


def test_validator_rejects_bad_plans():
    base = library_plan("gem-rescue")
    for mutate in (
        lambda p: p["actions"].append({"actor": "doraemon", "verb": "idle",
                                       "start": 0, "duration": 1}),
        lambda p: p["actions"].append({"actor": "yellow", "verb": "fly",
                                       "start": 0, "duration": 1}),
        lambda p: p.update(dialogue="hello"),
        lambda p: p["actions"].append({"actor": "yellow", "verb": "walk",
                                       "start": 28, "duration": 1,
                                       "params": {"to_x": 60}}),
        lambda p: p["actions"].append({"actor": "yellow", "verb": "idle",
                                       "start": 1, "duration": 2}),
    ):
        import copy
        plan = copy.deepcopy(base)
        mutate(plan)
        try:
            validate(plan)
        except PlanError:
            continue
        raise AssertionError("validator accepted a bad plan")


def test_all_verbs_evaluate():
    actions = []
    t = 0.0
    for verb in VERBS:
        params = {}
        if verb in ("walk", "run", "jump", "fall", "climb"):
            params = {"to_x": -2 + (t % 3), "to_z": 0}
        if verb in ("push", "pull"):
            params = {"prop": "crate", "to_x": -1}
        if verb in ("throw", "catch", "pickup", "give"):
            params = {"prop": "gem"}
        actions.append({"actor": "yellow", "verb": verb, "start": t,
                        "duration": 1.6, "params": params})
        t += 1.7
    plan = {"title": "verbs", "duration_seconds": 30, "theme": "meadow",
            "actors": {"yellow": {"x": -3}, "teal": {"x": 3}},
            "props": [{"id": "crate", "type": "crate", "x": 0},
                      {"id": "gem", "type": "gem", "x": 1}],
            "actions": actions}
    out = compile_timeline(plan)
    assert out["frames"] == 900


def test_planner_falls_back_without_key():
    plan, source = choose_plan("ball-friends", use_ai=True)
    assert source == "library" and plan["title"] == "Ball Friends"


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
    print("ALL FILM TESTS PASSED")
