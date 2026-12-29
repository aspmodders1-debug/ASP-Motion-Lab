"""Story plan format, validator and timeline compiler.

A plan is plain JSON.  An AI (free Gemini/Grok) only has to write this JSON;
everything after that — choreography, camera, sound, render — is code in
this repo running on GitHub Actions.  The validator rejects anything the
engine cannot render (unknown verb/actor/prop, impossible speed, overlapping
actions for one actor, dialogue), so a bad AI plan fails loudly instead of
producing a broken film.
"""
import json
import math
from pathlib import Path

from .actions import (ACTORS, AUDIO_CUES, EMOTIONS, EVALUATORS, FPS,
                      PROP_TYPES, THEMES, VERBS, ActorState, clamp, ease, lerp)

MAX_SPEED = {"walk": 2.2, "run": 4.5, "push": 1.6, "pull": 1.6,
             "jump": 6.0, "climb": 2.0, "fall": 8.0}
PROP_SIZE = {"crate": (1.1, 1.1), "gem": (.28, .30), "ball": (.42, .42),
             "plank": (1.6, .16), "rock": (.8, .7)}


class PlanError(ValueError):
    pass


def validate(plan):
    """Return a normalised plan or raise PlanError with a clear reason."""
    if not isinstance(plan, dict):
        raise PlanError("plan must be a JSON object")
    if plan.get("dialogue") or plan.get("voiceover"):
        raise PlanError("dialogue/voiceover is not allowed: films are wordless")
    dur = float(plan.get("duration_seconds", 30))
    if not 5 <= dur <= 60:
        raise PlanError("duration_seconds must be 5..60")
    theme = plan.get("theme", "meadow")
    if theme not in THEMES:
        raise PlanError(f"theme must be one of {THEMES}")
    actors = plan.get("actors") or {}
    for name in actors:
        if name not in ACTORS:
            raise PlanError(
                f"unknown actor {name!r}: only Yellow Hero and Teal Friend "
                "are in the main pipeline (guest characters are a copyright risk)")
    props = {}
    for prop in plan.get("props", []):
        pid, ptype = prop.get("id"), prop.get("type")
        if not pid or ptype not in PROP_TYPES:
            raise PlanError(f"prop needs id and type in {PROP_TYPES}: {prop!r}")
        if pid in props:
            raise PlanError(f"duplicate prop id {pid!r}")
        props[pid] = prop
    actions = plan.get("actions") or []
    if not actions:
        raise PlanError("plan has no actions")
    per_actor = {a: [] for a in ACTORS}
    # track positions to check travel speed is physically plausible
    pos = {a: (float((actors.get(a) or {}).get("x", -3 if a == "yellow" else 3)),
               float((actors.get(a) or {}).get("z", 0))) for a in ACTORS}
    for i, act in enumerate(sorted(actions, key=lambda a: float(a.get("start", 0)))):
        actor, verb = act.get("actor"), act.get("verb")
        if actor not in ACTORS:
            raise PlanError(f"action {i}: actor must be one of {ACTORS}")
        if verb not in VERBS:
            raise PlanError(f"action {i}: unknown verb {verb!r}; allowed: {', '.join(VERBS)}")
        start, adur = float(act.get("start", 0)), float(act.get("duration", 1))
        if start < 0 or adur < .2 or start + adur > dur + .001:
            raise PlanError(f"action {i} ({verb}): start+duration must fit inside {dur}s")
        emotion = act.get("emotion", "determined")
        if emotion not in EMOTIONS:
            raise PlanError(f"action {i}: emotion must be one of {EMOTIONS}")
        params = act.get("params") or {}
        prop_id = params.get("prop")
        if verb in ("push", "pull", "throw", "catch", "pickup", "give") and prop_id:
            if prop_id not in props:
                raise PlanError(f"action {i} ({verb}): unknown prop {prop_id!r}")
        for (s0, e0, v0) in per_actor[actor]:
            if start < e0 - .001 and s0 < start + adur - .001:
                raise PlanError(
                    f"{actor} has overlapping actions {v0!r} and {verb!r} at {start}s")
        per_actor[actor].append((start, start + adur, verb))
        if verb in MAX_SPEED and ("to_x" in params or "to_z" in params):
            tx = float(params.get("to_x", pos[actor][0]))
            tz = float(params.get("to_z", pos[actor][1]))
            dist = math.hypot(tx - pos[actor][0], tz - pos[actor][1])
            if dist / adur > MAX_SPEED[verb]:
                raise PlanError(
                    f"action {i} ({verb}): {dist:.1f} units in {adur}s is too fast "
                    f"(max {MAX_SPEED[verb]} u/s) — give it more time")
            pos[actor] = (tx, tz)
    platforms = []
    for pf in plan.get("platforms", []):
        if pf.get("type", "stone") not in ("stone", "lava", "wood"):
            raise PlanError("platform type must be stone, lava or wood")
        platforms.append({"x": float(pf["x"]), "z": float(pf.get("z", 0)),
                          "w": float(pf.get("w", 2)), "h": float(pf.get("h", .5)),
                          "type": pf.get("type", "stone")})
    shots = plan.get("shots") or []
    for shot in shots:
        if shot.get("mode") not in ("WIDE", "TRACK", "CLOSE", "LOW"):
            raise PlanError("shot mode must be WIDE, TRACK, CLOSE or LOW")
    return {
        "title": str(plan.get("title", "Untitled"))[:80],
        "duration_seconds": dur, "fps": FPS, "theme": theme,
        "wordless": True,
        "actors": {a: {"x": float((actors.get(a) or {}).get("x", -3 if a == "yellow" else 3)),
                       "z": float((actors.get(a) or {}).get("z", 0)),
                       "y": float((actors.get(a) or {}).get("y", -.45 if a == "yellow" else .1)),
                       "face": 1 if (actors.get(a) or {}).get("face", 1) >= 0 else -1}
                   for a in ACTORS},
        "props": [{"id": p["id"], "type": p["type"],
                   "x": float(p.get("x", 0)), "z": float(p.get("z", 0)),
                   "y": float(p.get("y", 0))} for p in plan.get("props", [])],
        "actions": sorted(actions, key=lambda a: float(a.get("start", 0))),
        "shots": shots, "platforms": platforms,
    }


# --------------------------------------------------------------------------
# Compiler: plan -> per-frame states + audio cues + camera track
# --------------------------------------------------------------------------

def ground_height(plan, x, hint=0.0):
    """Highest walkable platform top at world x at/below hint+.15.

    No platforms in the plan = the classic flat ground at z=0.
    Lava is never walkable.
    """
    tops = [pf["z"] for pf in plan.get("platforms", [])
            if pf["type"] != "lava" and abs(x - pf["x"]) <= pf["w"] / 2
            and pf["z"] <= hint + .15]
    if tops:
        return max(tops)
    return 0.0 if not plan.get("platforms") else hint


def compile_timeline(plan):
    plan = validate(plan)
    dur, frames = plan["duration_seconds"], int(round(plan["duration_seconds"] * FPS))
    starts = {a: ActorState(v["x"], v["z"], v["y"], v["face"])
              for a, v in plan["actors"].items()}
    prop_start = {p["id"]: dict(p) for p in plan["props"]}
    # Each actor: sorted segments; state at segment start is carried forward.
    segments = {a: [] for a in ACTORS}
    for act in plan["actions"]:
        segments[act["actor"]].append(act)
    # Prop motion events derived from actions that reference a prop.
    prop_events = {pid: [] for pid in prop_start}
    cues = []
    for act in plan["actions"]:
        actor, verb = act["actor"], act["verb"]
        start, adur = float(act["start"]), float(act["duration"])
        params = dict(act.get("params") or {})
        for phase, name, material in AUDIO_CUES.get(verb, []):
            cues.append({"time": round(start + phase * adur, 4), "name": name,
                         "actor": actor, "material": material,
                         "strength": .62,
                         **({"duration": round(adur * .8, 3)}
                            if name == "drag" else {})})
        if verb in ("walk", "run"):
            steps = max(2, int(adur * (3.2 if verb == "run" else 2.2)))
            for k in range(steps):
                cues.append({"time": round(start + adur * (k + .5) / steps, 4),
                             "name": "step", "actor": actor,
                             "material": {"snow": "snow", "cave": "stone"}.get(
                                 plan["theme"], "grass"), "strength": .42})
        pid = params.get("prop")
        if pid and verb in ("push", "pull", "throw", "catch", "pickup", "give"):
            prop_events[pid].append((start, adur, verb, actor, params))

    def actor_state_at(actor, t):
        state = starts[actor]
        for act in segments[actor]:
            start, adur = float(act["start"]), float(act["duration"])
            params = dict(act.get("params") or {})
            params["_dur"] = adur
            if t < start:
                break
            if t <= start + adur:
                u = clamp((t - start) / adur)
                st = EVALUATORS[act["verb"]](state, params, u, t)
                st.emotion = act.get("emotion", "determined")
                st.verb = act["verb"]
                return st, act, u
            state = EVALUATORS[act["verb"]](state, params, 1.0, start + adur)
            state.emotion = act.get("emotion", "determined")
        idle = EVALUATORS["idle"](state, {}, 0, t)
        idle.emotion = state.emotion
        return idle, None, 0.0

    def prop_state_at(pid, t, actor_states):
        p = dict(prop_start[pid])
        held_by = None
        for (start, adur, verb, actor, params) in prop_events[pid]:
            if t < start:
                break
            u = clamp((t - start) / adur)
            astate = actor_states[actor]
            hand = (astate.x + astate.face * .52, astate.z + 1.02)
            if verb in ("push", "pull"):
                # prop travels with the actor; hand touches its near face
                w = PROP_SIZE[p["type"]][0]
                face = astate.face
                p["x"] = astate.x + face * (.62 + w / 2)
                p["z"] = astate.z
                held_by = None
            elif verb == "throw":
                if u < .5:
                    p["x"], p["z"] = hand
                else:
                    q = (u - .5) / .5
                    tx = float(params.get("to_x", p["x"] + astate.face * 3))
                    tz = float(params.get("to_z", 0))
                    p["x"] = lerp(hand[0], tx, q)
                    p["z"] = lerp(hand[1], tz, q) + 1.5 * 4 * q * (1 - q) * .5
                held_by = actor if u < .5 else None
            elif verb in ("catch", "pickup"):
                if u >= .6:
                    p["x"], p["z"] = hand
                    held_by = actor
            elif verb == "give":
                if u < .5:
                    p["x"], p["z"] = hand
                    held_by = actor
                else:
                    other = "teal" if actor == "yellow" else "yellow"
                    o = actor_states[other]
                    p["x"] = lerp(hand[0], o.x - o.face * .52, ease((u - .5) / .5))
                    p["z"] = lerp(hand[1], o.z + 1.02, ease((u - .5) / .5))
                    held_by = other if u >= .95 else None
            if t > start + adur and verb in ("catch", "pickup", "give"):
                held_by = actor if verb != "give" else (
                    "teal" if actor == "yellow" else "yellow")
        if held_by:
            astate = actor_states[held_by]
            p["x"] = astate.x + astate.face * .52
            p["z"] = astate.z + 1.02
            p["y"] = astate.y
        return p

    timeline = []
    foot_qa = {"max_penetration": 0.0, "max_stance_error": 0.0, "stance_contacts": 0}
    for f in range(1, frames + 1):
        t = (f - 1) / FPS
        states, active = {}, {}
        for actor in ACTORS:
            st, act, u = actor_state_at(actor, t)
            states[actor] = st
            active[actor] = (act, u)
        props = {pid: prop_state_at(pid, t, states) for pid in prop_start}
        # hand contact: push/pull/catch/pickup hands touch the prop face
        for actor in ACTORS:
            act, u = active[actor]
            if not act:
                continue
            pid = (act.get("params") or {}).get("prop")
            if pid and pid in props and act["verb"] in ("push", "pull", "catch", "pickup", "give"):
                pr = props[pid]
                w = PROP_SIZE[pr["type"]][0]
                st = states[actor]
                if act["verb"] in ("push", "pull"):
                    st.hand_target = (pr["x"] - st.face * w / 2, pr["z"] + .95)
                    st.far_target = (pr["x"] - st.face * w / 2, pr["z"] + .78)
                elif u >= .55:
                    st.hand_target = (pr["x"], pr["z"])
        for actor in ACTORS:
            st = states[actor]
            if st.foot_targets:
                snapped = {}
                for side, (fx, fz) in st.foot_targets.items():
                    g = ground_height(plan, fx, hint=fz)
                    # stance sole (near ground) locks exactly onto the surface
                    snapped[side] = (fx, g + .01 if fz - g < .05 else fz)
                    err = snapped[side][1] - .01 - g
                    if err < -.001:
                        foot_qa["max_penetration"] = max(foot_qa["max_penetration"], -err)
                    if abs(err) < .05:
                        foot_qa["max_stance_error"] = max(foot_qa["max_stance_error"], abs(err))
                        foot_qa["stance_contacts"] += 1
                st.foot_targets = snapped
        timeline.append({"frame": f, "time": round(t, 4), "actors": states,
                         "props": props})
    cues = [c for c in cues if 0 <= c["time"] < dur]
    cues.sort(key=lambda c: c["time"])
    return {"plan": plan, "frames": frames, "timeline": timeline, "cues": cues,
            "foot_qa": foot_qa, "camera": camera_track(plan, timeline)}


def camera_track(plan, timeline):
    """Cinematic shots: wide hook, tracking action, close payoff.

    Shot changes every <=2.5s; the camera follows the midpoint of the two
    actors with a slow azimuth drift, tightening for the final payoff.
    """
    dur = plan["duration_seconds"]
    platforms = []
    for pf in plan.get("platforms", []):
        if pf.get("type", "stone") not in ("stone", "lava", "wood"):
            raise PlanError("platform type must be stone, lava or wood")
        platforms.append({"x": float(pf["x"]), "z": float(pf.get("z", 0)),
                          "w": float(pf.get("w", 2)), "h": float(pf.get("h", .5)),
                          "type": pf.get("type", "stone")})
    shots = plan.get("shots") or []
    if not shots:
        bounds = [0.0]
        while bounds[-1] < dur - 2.5:
            bounds.append(bounds[-1] + 2.5)
        bounds.append(dur)
        modes = ["WIDE", "TRACK", "TRACK", "CLOSE", "TRACK", "LOW",
                 "TRACK", "CLOSE", "TRACK", "TRACK", "CLOSE", "WIDE"]
        shots = [{"start": bounds[i], "end": bounds[i + 1],
                  "mode": modes[i % len(modes)]} for i in range(len(bounds) - 1)]
        shots[-1]["mode"] = "CLOSE"
    ortho_for = {"WIDE": 5.6, "TRACK": 3.9, "CLOSE": 3.1, "LOW": 3.6}
    track = []
    for entry in timeline:
        t = entry["time"]
        shot = next((s for s in shots if s["start"] <= t < s["end"]), shots[-1])
        ys, ts = entry["actors"]["yellow"], entry["actors"]["teal"]
        focus = shot.get("focus", "mid")
        if focus == "yellow":
            cx, cz = ys.x, ys.z + 1.05
        elif focus == "teal":
            cx, cz = ts.x, ts.z + 1.05
        else:
            cx = (ys.x + ts.x) / 2
            cz = (ys.z + ts.z) / 2 + 1.05
        span = abs(ys.x - ts.x)
        ortho = ortho_for[shot["mode"]] if focus != "mid" else max(ortho_for[shot["mode"]], min(span + 2.0, 6.4))
        track.append({"frame": entry["frame"], "mode": shot["mode"],
                      "center_x": round(cx, 4), "look_z": round(cz, 4),
                      "ortho": round(ortho, 4),
                      "azimuth": round(-.20 + .07 * math.sin(t * .35), 4),
                      "height": 1.6 if shot["mode"] == "LOW" else 2.6})
    # smooth the track so cuts in framing never jump mid-shot
    for _ in range(2):
        for i in range(1, len(track)):
            if track[i]["mode"] == track[i - 1]["mode"]:
                for k in ("center_x", "look_z", "ortho"):
                    track[i][k] = round(lerp(track[i - 1][k], track[i][k], .35), 4)
    return track


# --------------------------------------------------------------------------
# Built-in story library: films that need no AI at all.
# --------------------------------------------------------------------------

def _a(actor, verb, start, duration, emotion="determined", **params):
    return {"actor": actor, "verb": verb, "start": start,
            "duration": duration, "emotion": emotion, "params": params}


LIBRARY = {
    "gem-rescue": {
        "title": "Gem Rescue", "duration_seconds": 30, "theme": "snow",
        "actors": {"yellow": {"x": -4.2, "face": 1}, "teal": {"x": -2.6, "face": 1}},
        "props": [{"id": "gem", "type": "gem", "x": 3.6, "z": 0},
                  {"id": "crate", "type": "crate", "x": .6, "z": 0}],
        "actions": [
            _a("teal", "run", 0, 2.2, "joy", to_x=.2),
            _a("teal", "jump", 2.2, 1.1, "joy", to_x=1.8, height=1.0),
            _a("teal", "fall", 3.3, 1.0, "fear", to_x=2.2, to_z=0),
            _a("yellow", "react", 2.6, 1.0, "surprise"),
            _a("yellow", "run", 3.6, 2.0, to_x=-.6),
            _a("yellow", "jump", 5.6, 1.2, to_x=1.2, height=1.2),
            _a("teal", "react", 4.6, 1.2, "fear"),
            _a("yellow", "push", 7.2, 3.4, prop="crate", to_x=2.6),
            _a("teal", "walk", 7.2, 3.4, "joy", to_x=3.4),
            _a("teal", "climb", 11.0, 1.8, "joy", to_x=3.9, to_z=0),
            _a("yellow", "climb", 13.2, 1.8, to_x=4.3, to_z=0),
            _a("teal", "run", 15.4, 1.6, "joy", to_x=3.1),
            _a("teal", "pickup", 17.2, 1.4, "joy", prop="gem", face=1),
            _a("teal", "walk", 18.8, 1.6, "joy", to_x=3.8),
            _a("teal", "give", 20.6, 1.6, "joy", prop="gem", face=1),
            _a("yellow", "catch", 20.6, 1.6, "joy", prop="gem", face=-1),
            _a("yellow", "celebrate", 22.6, 2.4, "joy"),
            _a("teal", "celebrate", 22.6, 2.4, "joy"),
            _a("yellow", "look", 25.4, 2.0, "surprise", face=1),
            _a("teal", "react", 25.8, 1.6, "surprise"),
            _a("yellow", "idle", 27.6, 2.2, "joy"),
            _a("teal", "idle", 27.6, 2.2, "joy"),
        ],
    },
    "ball-friends": {
        "title": "Ball Friends", "duration_seconds": 24, "theme": "meadow",
        "actors": {"yellow": {"x": -3.4, "face": 1}, "teal": {"x": 3.2, "face": -1}},
        "props": [{"id": "ball", "type": "ball", "x": -2.8, "z": 0}],
        "actions": [
            _a("yellow", "pickup", 0, 1.4, "joy", prop="ball", face=1),
            _a("yellow", "throw", 1.8, 1.2, "joy", prop="ball", to_x=2.6, to_z=0, face=1),
            _a("teal", "catch", 2.6, 1.4, "surprise", prop="ball", face=-1),
            _a("teal", "celebrate", 4.4, 1.8, "joy"),
            _a("teal", "throw", 6.6, 1.2, "joy", prop="ball", to_x=-2.8, to_z=0, face=-1),
            _a("yellow", "jump", 7.4, 1.2, "joy", to_x=-2.6, height=1.3),
            _a("yellow", "catch", 8.6, 1.2, "joy", prop="ball", face=1),
            _a("yellow", "run", 10.2, 2.4, "joy", to_x=1.4),
            _a("teal", "react", 11.0, 1.2, "surprise", face=-1),
            _a("yellow", "give", 13.0, 1.6, "joy", prop="ball", face=1),
            _a("teal", "catch", 13.0, 1.6, "joy", prop="ball", face=-1),
            _a("yellow", "celebrate", 15.2, 2.4, "joy"),
            _a("teal", "celebrate", 15.2, 2.4, "joy"),
            _a("yellow", "walk", 18.0, 2.4, "calm", to_x=-.4),
            _a("teal", "walk", 18.0, 2.4, "calm", to_x=.6),
            _a("yellow", "idle", 20.8, 3.0, "joy"),
            _a("teal", "idle", 20.8, 3.0, "joy"),
        ],
    },
    "bridge-builder": {
        "title": "Bridge Builder", "duration_seconds": 30, "theme": "sunset",
        "actors": {"yellow": {"x": -4.4, "face": 1}, "teal": {"x": -3.2, "face": 1}},
        "props": [{"id": "plank", "type": "plank", "x": -1.8, "z": 0},
                  {"id": "rock", "type": "rock", "x": 2.8, "z": 0}],
        "actions": [
            _a("yellow", "run", 0, 2.0, to_x=-1.2),
            _a("yellow", "react", 2.2, 1.2, "surprise"),
            _a("teal", "run", 0.6, 2.2, "joy", to_x=-2.0),
            _a("yellow", "pull", 3.8, 3.0, prop="plank", to_x=-2.6),
            _a("teal", "walk", 3.8, 3.0, "joy", to_x=-.9),
            _a("yellow", "walk", 7.2, 2.2, to_x=.4),
            _a("teal", "walk", 7.6, 2.2, "joy", to_x=-.2),
            _a("yellow", "jump", 9.8, 1.2, to_x=1.8, height=1.1),
            _a("teal", "jump", 10.6, 1.2, "joy", to_x=1.1, height=1.0),
            _a("yellow", "attack", 12.6, 1.6, face=1),
            _a("teal", "block", 12.6, 1.6, "fear", face=1),
            _a("yellow", "push", 14.8, 3.2, prop="rock", to_x=3.6),
            _a("teal", "walk", 14.8, 3.2, "joy", to_x=3.0),
            _a("yellow", "climb", 18.6, 1.8, "joy", to_x=4.3, to_z=.7),
            _a("teal", "climb", 19.2, 1.8, "joy", to_x=3.7, to_z=.7),
            _a("yellow", "celebrate", 21.6, 2.6, "joy"),
            _a("teal", "celebrate", 21.6, 2.6, "joy"),
            _a("yellow", "look", 24.8, 2.2, "calm", face=-1),
            _a("teal", "look", 24.8, 2.2, "calm", face=-1),
            _a("yellow", "idle", 27.4, 2.4, "joy"),
            _a("teal", "idle", 27.4, 2.4, "joy"),
        ],
    },
}


# The Last Bridge lives as JSON so it can be edited without touching code.
try:
    LIBRARY["last-bridge"] = json.loads(
        (Path(__file__).resolve().parents[2] / "stories" / "last-bridge.json")
        .read_text())
except Exception:
    pass


def library_plan(name):
    if name not in LIBRARY:
        raise PlanError(f"unknown library story {name!r}; choose from {sorted(LIBRARY)}")
    return validate(json.loads(json.dumps(LIBRARY[name])))


def load_plan(path):
    return validate(json.loads(Path(path).read_text()))
