"""Action library for ASP Motion Lab films.

Pure Python (no Blender): a story plan (JSON) is compiled into per-frame
actor/prop states.  The Blender renderer only draws these states, so the
choreography can be unit-tested and previewed without rendering.

Every action is parameterized (actor, target/params, duration, emotion) and
produces smooth motion: anticipation before big moves, follow-through after,
planted feet while walking/running (foot targets come from world distance,
not from a cycling pose), and hand targets that touch the prop being
pushed/pulled/caught so hands never float near objects.
"""
import math

FPS = 30
ACTORS = ("yellow", "teal")
VERBS = (
    "idle", "look", "walk", "run", "jump", "climb", "push", "pull",
    "throw", "catch", "attack", "block", "fall", "celebrate", "react",
    "pickup", "give",
)
EMOTIONS = ("determined", "joy", "surprise", "fear", "sad", "calm")
PROP_TYPES = ("crate", "gem", "ball", "plank", "rock")
THEMES = ("snow", "meadow", "cave", "sunset")

# Articulated 2D poses (local space, facing +x). Same silhouette family as
# render-story.py so Yellow Hero / Teal Friend stay identical on screen.
BASE = {
    "hip": (0, .73), "shoulder": (0, 1.22), "head": (0, 1.64),
    "near_elbow": (.24, 1.04), "near_hand": (.45, .92),
    "far_elbow": (-.22, 1.0), "far_hand": (-.2, .80),
    "near_knee": (.18, .38), "near_foot": (.17, .07),
    "far_knee": (-.16, .38), "far_foot": (-.16, .07),
}


def _pose(**kw):
    return {**BASE, **kw}


POSES = {
    "ready": _pose(),
    "runA": _pose(shoulder=(.08, 1.18), head=(.12, 1.59), near_elbow=(-.20, 1.06),
                  near_hand=(-.36, 1.15), far_elbow=(.33, 1.16), far_hand=(.53, 1.31),
                  near_knee=(.40, .42), near_foot=(.50, .07), far_knee=(-.28, .32),
                  far_foot=(-.56, .10)),
    "runB": _pose(shoulder=(.08, 1.18), head=(.12, 1.59), near_elbow=(.27, 1.13),
                  near_hand=(.47, 1.35), far_elbow=(-.28, 1.00), far_hand=(-.48, 1.13),
                  near_knee=(-.26, .32), near_foot=(-.5, .11), far_knee=(.37, .41),
                  far_foot=(.55, .07)),
    "jump": _pose(hip=(0, .76), shoulder=(.02, 1.28), head=(.04, 1.72),
                  near_elbow=(.25, 1.49), near_hand=(.41, 1.65), far_elbow=(-.25, 1.39),
                  far_hand=(-.48, 1.28), near_knee=(.40, .62), near_foot=(.28, .28),
                  far_knee=(-.32, .51), far_foot=(-.39, .23)),
    "windup": _pose(shoulder=(-.07, 1.23), head=(-.09, 1.65), near_elbow=(-.28, 1.43),
                    near_hand=(-.47, 1.56), far_elbow=(.21, 1.07), far_hand=(.40, .94),
                    near_knee=(.24, .36), near_foot=(.31, .07), far_knee=(-.23, .39),
                    far_foot=(-.34, .07)),
    "strike": _pose(shoulder=(.17, 1.23), head=(.20, 1.63), near_elbow=(.40, 1.14),
                    near_hand=(.68, 1.03), far_elbow=(-.19, 1.15), far_hand=(-.39, 1.10),
                    near_knee=(.36, .36), near_foot=(.43, .07), far_knee=(-.26, .41),
                    far_foot=(-.41, .07)),
    "block": _pose(shoulder=(-.06, 1.16), head=(-.04, 1.57), near_elbow=(.17, 1.37),
                   near_hand=(.40, 1.53), far_elbow=(.18, 1.08), far_hand=(.35, 1.25)),
    "recoil": _pose(hip=(-.03, .58), shoulder=(-.27, .99), head=(-.45, 1.35),
                    near_elbow=(-.02, 1.27), near_hand=(.16, 1.54), far_elbow=(-.52, .99),
                    far_hand=(-.66, .85), near_knee=(.25, .40), near_foot=(.51, .18),
                    far_knee=(-.15, .29), far_foot=(-.32, .10)),
    "slide": _pose(hip=(0, .35), shoulder=(.22, .56), head=(.54, .76),
                   near_elbow=(.39, .46), near_hand=(.65, .31), far_elbow=(-.16, .55),
                   far_hand=(-.37, .48), near_knee=(.39, .16), near_foot=(.72, .08),
                   far_knee=(-.32, .19), far_foot=(-.63, .08)),
    "crouch": _pose(hip=(0, .49), shoulder=(.10, .97), head=(.13, 1.38),
                    near_knee=(.36, .25), near_foot=(.24, .07), far_knee=(-.36, .26),
                    far_foot=(-.23, .07)),
    "cheer": _pose(near_elbow=(.25, 1.46), near_hand=(.42, 1.77),
                   far_elbow=(-.22, 1.47), far_hand=(-.43, 1.78)),
    "surprise": _pose(shoulder=(-.05, 1.2), head=(-.10, 1.65), near_elbow=(.20, 1.42),
                      near_hand=(.42, 1.55), far_elbow=(-.23, 1.39), far_hand=(-.42, 1.52)),
    "reach": _pose(hip=(.04, .69), shoulder=(.14, 1.12), head=(.19, 1.52),
                   near_elbow=(.38, 1.13), near_hand=(.65, 1.02), far_elbow=(-.20, 1.00),
                   far_hand=(-.35, .87), near_knee=(.26, .36), near_foot=(.25, .07),
                   far_knee=(-.21, .33), far_foot=(-.30, .07)),
    "pull": _pose(hip=(-.10, .59), shoulder=(-.18, 1.05), head=(-.24, 1.45),
                  near_elbow=(.20, 1.0), near_hand=(.46, .92), far_elbow=(.12, 1.12),
                  far_hand=(.40, 1.06), near_knee=(.28, .29), near_foot=(.48, .06),
                  far_knee=(-.37, .33), far_foot=(-.46, .07)),
    "push": _pose(hip=(-.12, .65), shoulder=(.20, 1.06), head=(.29, 1.45),
                  near_elbow=(.39, 1.03), near_hand=(.65, .99), far_elbow=(.36, .87),
                  far_hand=(.62, .86), near_knee=(.24, .30), near_foot=(.35, .07),
                  far_knee=(-.30, .33), far_foot=(-.47, .07)),
    "kneel": _pose(hip=(.04, .33), shoulder=(.12, .68), head=(.18, 1.08),
                   near_elbow=(.30, .60), near_hand=(.46, .41), far_elbow=(-.08, .60),
                   far_hand=(-.22, .4), near_knee=(.30, .15), near_foot=(.38, .06),
                   far_knee=(-.30, .13), far_foot=(-.38, .06)),
    "fall": _pose(hip=(0, .55), shoulder=(-.08, 1.05), head=(-.13, 1.45),
                  near_elbow=(.35, 1.37), near_hand=(.5, 1.62), far_elbow=(-.34, 1.36),
                  far_hand=(-.51, 1.6), near_knee=(.30, .43), near_foot=(.49, .25),
                  far_knee=(-.31, .38), far_foot=(-.4, .23)),
    "climb": _pose(hip=(0, .66), shoulder=(.10, 1.14), head=(.16, 1.55),
                   near_elbow=(.34, 1.42), near_hand=(.44, 1.72), far_elbow=(.28, 1.05),
                   far_hand=(.40, 1.30), near_knee=(.38, .34), near_foot=(.34, .10),
                   far_knee=(-.10, .30), far_foot=(-.22, .08)),
    "carry": _pose(near_elbow=(.30, 1.02), near_hand=(.52, 1.02),
                   far_elbow=(-.24, 1.02), far_hand=(-.40, .92)),
}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, u):
    return a + (b - a) * u


def blend_pose(a, b, u):
    return {k: (lerp(a[k][0], b[k][0], u), lerp(a[k][1], b[k][1], u)) for k in BASE}


def pose_at(name, u=0.0, other=None):
    """Pose `name`, optionally blended toward `other` by u."""
    if other is None:
        return dict(POSES[name])
    return blend_pose(POSES[name], POSES[other], ease(u))


def planted_feet(x, z, face, stride=0.70):
    """World-space foot targets locked to travelled distance (no foot slide).

    Each foot stays planted while it is in stance and swings forward in the
    last 44% of its cycle, exactly like render-story.py's gait.
    """
    dist = face * x
    out = {}
    for j, k in enumerate(("near", "far")):
        ph = ((dist / stride) + j * .5) % 1
        start = dist - ph * stride
        q = ease(clamp((ph - .56) / .44))
        # foot target = sole centre; stance sole sits ON the ground (z+.01),
        # swing foot lifts in an arc. No formula float above the surface.
        out[k] = (face * (start + stride * .25 + q * stride),
                  z + .01 + .22 * math.sin(math.pi * q))
    return out


def stance_feet(x, z, face, spread=.17):
    """Both soles locked on the ground at world x (landing/anticipation)."""
    return {"near": (x + face * spread, z + .01),
            "far": (x - face * spread, z + .01)}


class ActorState:
    __slots__ = ("x", "z", "y", "face", "joints", "emotion", "weapon",
                 "weapon_angle", "hand_target", "far_target", "foot_targets",
                 "squash_x", "squash_z", "vel", "verb")

    def __init__(self, x, z, y, face):
        self.x, self.z, self.y, self.face = x, z, y, face
        self.joints = dict(POSES["ready"])
        self.emotion = "determined"
        self.weapon = "none"
        self.weapon_angle = .1
        self.hand_target = None
        self.far_target = None
        self.foot_targets = None
        self.squash_x = self.squash_z = 1.0
        self.vel = 0.0
        self.verb = "idle"

    def copy(self):
        s = ActorState(self.x, self.z, self.y, self.face)
        for k in self.__slots__:
            setattr(s, k, getattr(self, k))
        s.joints = dict(self.joints)
        return s


# --------------------------------------------------------------------------
# Action evaluation.  Each verb receives (state_at_start, params, u, t) and
# returns a fresh ActorState for phase u in [0, 1].  Prop motion is handled
# by the compiler, which knows which prop an action references.
# --------------------------------------------------------------------------

def _idle(s, p, u, t):
    st = s.copy()
    breathe = math.sin(t * 2.2) * .012
    st.joints = blend_pose(POSES["ready"], POSES["ready"], 0)
    st.joints["shoulder"] = (st.joints["shoulder"][0], st.joints["shoulder"][1] + breathe)
    st.joints["head"] = (st.joints["head"][0], st.joints["head"][1] + breathe * 1.4)
    st.foot_targets = stance_feet(st.x, st.z, st.face)
    return st


def _look(s, p, u, t):
    st = _idle(s, p, u, t)
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    lean = math.sin(clamp(u) * math.pi) * .10 * st.face
    st.joints["head"] = (st.joints["head"][0] + lean, st.joints["head"][1] + .03)
    st.joints["shoulder"] = (st.joints["shoulder"][0] + lean * .5, st.joints["shoulder"][1])
    return st


def _travel(s, p, u, t, run=False):
    st = s.copy()
    to_x = float(p.get("to_x", s.x))
    to_z = float(p.get("to_z", s.z))
    # ease in/out so starts and stops have weight, never a teleport
    e = ease(u)
    st.x = lerp(s.x, to_x, e)
    st.z = lerp(s.z, to_z, e)
    if abs(to_x - s.x) > .01:
        st.face = 1 if to_x > s.x else -1
    dist = abs(to_x - s.x)
    st.vel = dist / max(.1, float(p.get("_dur", 1))) * (1 if to_x >= s.x else -1)
    bob = abs(math.sin(st.x * (7.5 if run else 5.5))) * (.07 if run else .035)
    st.z += bob
    phase = (abs(st.x) * (2.6 if run else 1.9)) % 1
    a, b = ("runA", "runB") if phase < .5 else ("runB", "runA")
    st.joints = blend_pose(POSES[a], POSES[b], ease((phase % .5) * 2))
    if not run:  # walking arms swing less than running arms
        st.joints = blend_pose(POSES["ready"], st.joints, .72)
    st.foot_targets = planted_feet(st.x, s.z, st.face, .78 if run else .62)
    st.squash_x = 1 + .05 * math.sin(u * math.pi)
    st.squash_z = 1 - .04 * math.sin(u * math.pi)
    return st


def _jump(s, p, u, t):
    st = s.copy()
    to_x = float(p.get("to_x", s.x))
    to_z = float(p.get("to_z", s.z))
    height = float(p.get("height", 1.1))
    if u < .16:  # anticipation crouch
        q = ease(u / .16)
        st.joints = blend_pose(POSES["ready"], POSES["crouch"], q)
        st.squash_x, st.squash_z = 1 + .14 * q, 1 - .16 * q
        st.foot_targets = stance_feet(s.x, s.z, st.face)  # feet planted to push off
        return st
    if u > .86:  # landing squash + follow-through
        q = ease((u - .86) / .14)
        st.x, st.z = to_x, to_z
        st.joints = blend_pose(POSES["crouch"], POSES["ready"], q)
        w = math.sin(q * math.pi)
        st.squash_x, st.squash_z = 1 + .16 * w, 1 - .15 * w
        # feet lock first, body settles after: lead foot lands, then trailing
        feet = stance_feet(to_x, to_z, st.face)
        if q < .45:
            feet["far"] = (feet["far"][0], feet["far"][1] + .16 * (1 - q / .45))
        st.foot_targets = feet
        return st
    q = (u - .16) / .70
    st.x = lerp(s.x, to_x, q)
    st.z = lerp(s.z, to_z, q) + height * 4 * q * (1 - q)
    if abs(to_x - s.x) > .01:
        st.face = 1 if to_x > s.x else -1
    st.joints = blend_pose(POSES["jump"], POSES["fall"], ease(clamp((q - .55) / .45)))
    st.squash_x, st.squash_z = 1 - .06 * math.sin(q * math.pi), 1 + .08 * math.sin(q * math.pi)
    return st


def _climb(s, p, u, t):
    st = s.copy()
    to_x = float(p.get("to_x", s.x))
    to_z = float(p.get("to_z", s.z + 1.2))
    e = ease(u)
    st.x = lerp(s.x, to_x, e)
    st.z = lerp(s.z, to_z, e)
    if abs(to_x - s.x) > .01:
        st.face = 1 if to_x > s.x else -1
    reach = math.sin(u * math.pi * 4)  # alternating hand reaches
    st.joints = dict(POSES["climb"])
    st.joints["near_hand"] = (.44, 1.62 + .16 * max(0, reach))
    st.joints["far_hand"] = (.40, 1.62 + .16 * max(0, -reach))
    st.joints["near_foot"] = (.34, .10 + .14 * max(0, -reach))
    st.joints["far_foot"] = (-.22, .08 + .14 * max(0, reach))
    return st


def _push_pull(s, p, u, t, push=True):
    st = s.copy()
    to_x = float(p.get("to_x", s.x + (1.2 if push else -1.2)))
    e = ease(u)
    st.x = lerp(s.x, to_x, e)
    st.face = 1 if (to_x >= s.x) == push else -1
    strain = math.sin(u * math.pi * 3) * .03
    st.joints = blend_pose(POSES["push" if push else "pull"],
                           POSES["push" if push else "pull"], 0)
    st.joints["shoulder"] = (st.joints["shoulder"][0] + strain, st.joints["shoulder"][1])
    st.foot_targets = planted_feet(st.x, s.z, st.face, .55)
    return st


def _throw(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    if u < .35:
        st.joints = blend_pose(POSES["ready"], POSES["windup"], ease(u / .35))
    elif u < .55:
        st.joints = blend_pose(POSES["windup"], POSES["strike"], ease((u - .35) / .20))
    else:
        st.joints = blend_pose(POSES["strike"], POSES["ready"], ease((u - .55) / .45))
    return st


def _catch(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    if u < .6:
        st.joints = blend_pose(POSES["ready"], POSES["reach"], ease(u / .6))
    else:
        st.joints = blend_pose(POSES["reach"], POSES["carry"], ease((u - .6) / .4))
        w = math.sin(clamp((u - .6) / .4) * math.pi)
        st.squash_x, st.squash_z = 1 + .08 * w, 1 - .08 * w
    return st


def _attack(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    st.weapon = "sword"
    if u < .38:  # windup (anticipation)
        q = ease(u / .38)
        st.joints = blend_pose(POSES["ready"], POSES["windup"], q)
        st.weapon_angle = lerp(.1, 2.45, q)
    elif u < .52:  # fast strike
        q = ease((u - .38) / .14)
        st.joints = blend_pose(POSES["windup"], POSES["strike"], q)
        st.weapon_angle = lerp(2.45, .05, q)
        st.x = s.x + st.face * .18 * q
    else:  # follow-through / recover
        q = ease((u - .52) / .48)
        st.joints = blend_pose(POSES["strike"], POSES["ready"], q)
        st.weapon_angle = lerp(.05, .1, q)
        st.x = s.x + st.face * .18 * (1 - q)
    return st


def _block(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    st.weapon = "sword"
    st.weapon_angle = 1.35
    if u < .3:
        st.joints = blend_pose(POSES["ready"], POSES["block"], ease(u / .3))
    elif u > .75:
        st.joints = blend_pose(POSES["block"], POSES["ready"], ease((u - .75) / .25))
    else:
        st.joints = dict(POSES["block"])
        shake = math.sin(t * 40) * .012  # impact tremble while holding
        st.joints["near_hand"] = (st.joints["near_hand"][0] + shake, st.joints["near_hand"][1])
    return st


def _fall(s, p, u, t):
    st = s.copy()
    to_x = float(p.get("to_x", s.x))
    to_z = float(p.get("to_z", s.z - 1.0))
    if u < .7:
        q = u / .7
        st.x = lerp(s.x, to_x, q)
        st.z = lerp(s.z, to_z, q * q)  # gravity accelerates
        st.joints = blend_pose(POSES["surprise"], POSES["fall"], ease(q))
    else:
        q = ease((u - .7) / .3)
        st.x, st.z = to_x, to_z
        st.joints = blend_pose(POSES["slide"], POSES["crouch"], q)
        w = math.sin(clamp((u - .7) / .3) * math.pi)
        st.squash_x, st.squash_z = 1 + .18 * w, 1 - .17 * w
        st.foot_targets = stance_feet(to_x, to_z, st.face, .24)
    return st


def _celebrate(s, p, u, t):
    st = s.copy()
    hops = abs(math.sin(u * math.pi * 3))
    st.z = s.z + hops * .22
    st.joints = blend_pose(POSES["ready"], POSES["cheer"], ease(clamp(u * 3)))
    if u > .8:
        st.joints = blend_pose(POSES["cheer"], POSES["ready"], ease((u - .8) / .2))
    st.squash_x = 1 - .05 * hops
    st.squash_z = 1 + .06 * hops
    return st


def _react(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    if u < .25:
        st.joints = blend_pose(POSES["ready"], POSES["surprise"], ease(u / .25))
        st.z = s.z + math.sin(clamp(u / .25) * math.pi) * .09
    elif u > .7:
        st.joints = blend_pose(POSES["surprise"], POSES["ready"], ease((u - .7) / .3))
    else:
        st.joints = dict(POSES["surprise"])
    return st


def _pickup(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    if u < .45:
        st.joints = blend_pose(POSES["ready"], POSES["kneel"], ease(u / .45))
    elif u < .6:
        st.joints = blend_pose(POSES["kneel"], POSES["reach"], ease((u - .45) / .15))
    else:
        st.joints = blend_pose(POSES["reach"], POSES["carry"], ease((u - .6) / .4))
    return st


def _give(s, p, u, t):
    st = s.copy()
    if "face" in p:
        st.face = 1 if p["face"] >= 0 else -1
    if u < .5:
        st.joints = blend_pose(POSES["carry"], POSES["reach"], ease(u / .5))
    else:
        st.joints = blend_pose(POSES["reach"], POSES["ready"], ease((u - .5) / .5))
    return st


EVALUATORS = {
    "idle": _idle, "look": _look,
    "walk": lambda s, p, u, t: _travel(s, p, u, t, run=False),
    "run": lambda s, p, u, t: _travel(s, p, u, t, run=True),
    "jump": _jump, "climb": _climb,
    "push": lambda s, p, u, t: _push_pull(s, p, u, t, push=True),
    "pull": lambda s, p, u, t: _push_pull(s, p, u, t, push=False),
    "throw": _throw, "catch": _catch, "attack": _attack, "block": _block,
    "fall": _fall, "celebrate": _celebrate, "react": _react,
    "pickup": _pickup, "give": _give,
}

# Foley cue emitted at a phase of each verb: (phase, cue name, material)
AUDIO_CUES = {
    "jump": [(0.16, "jump", "stone"), (0.90, "land", "stone")],
    "fall": [(0.72, "land", "stone")],
    "attack": [(0.40, "sword_swing", "metal"), (0.52, "wall_hit", "stone")],
    "block": [(0.32, "metal_hit", "metal")],
    "throw": [(0.50, "dodge", "air")],
    "catch": [(0.60, "cloth", "cloth")],
    "pickup": [(0.58, "pickup_gem", "stone")],
    "give": [(0.50, "cloth", "cloth")],
    "push": [(0.05, "drag", "wood")],
    "pull": [(0.05, "drag", "wood")],
    "celebrate": [(0.05, "jump", "grass"), (0.38, "land", "grass"),
                  (0.70, "jump", "grass")],
    "react": [(0.10, "dodge", "air")],
    "climb": [(0.10, "cloth", "cloth"), (0.55, "cloth", "cloth")],
}
