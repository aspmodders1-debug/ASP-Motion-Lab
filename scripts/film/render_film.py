"""Blender renderer for ASP Motion Lab films (the one main pipeline).

Usage (inside Blender):
  blender --background --factory-startup --python scripts/film/render_film.py -- \
      --plan plan.json --output output --width 1080 --height 1920 \
      --engine CYCLES --samples 8 --denoise [--frames-only --start 1 --end 45]
      [--assemble-only] [--preview]

Choreography comes from scripts/film/actions.py via plan.compile_timeline;
this file only builds the voxel world, the flat 2D Yellow/Teal rigs, props,
cinematic camera, Foley/score mix and MP4 assembly.  No AI is involved.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import wave
from math import atan2, cos, pi, sin
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

p = argparse.ArgumentParser()
p.add_argument("--plan", type=Path, required=True)
p.add_argument("--output", type=Path, default=Path("output"))
p.add_argument("--engine", default="CYCLES", choices=["EEVEE", "CYCLES"])
p.add_argument("--width", type=int, default=1080)
p.add_argument("--height", type=int, default=1920)
p.add_argument("--samples", type=int, default=8)
p.add_argument("--denoise", action="store_true")
p.add_argument("--preview", action="store_true")
p.add_argument("--frames-only", action="store_true")
p.add_argument("--assemble-only", action="store_true")
p.add_argument("--start", type=int, default=1)
p.add_argument("--end", type=int, default=0)
args = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])

from scripts.film.plan import compile_timeline, ground_height, validate  # noqa: E402

PLAN = validate(json.loads(args.plan.read_text()))
COMPILED = compile_timeline(PLAN)
FRAMES, FPS = COMPILED["frames"], 30
OUT = args.output.resolve()
OUT.mkdir(parents=True, exist_ok=True)
FOLDER = OUT / "frames"
FOLDER.mkdir(exist_ok=True)
(OUT / "plan.json").write_text(json.dumps(PLAN, indent=2))
END = args.end or FRAMES

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT" if args.engine == "EEVEE" else "CYCLES"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE" if args.engine == "EEVEE" else "CYCLES"
if scene.render.engine == "CYCLES":
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = args.denoise
    scene.cycles.device = "CPU"
    scene.cycles.max_bounces = 3
scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
scene.render.resolution_percentage = 40 if args.preview else 100
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.image_settings.file_format = "PNG"
scene.render.threads_mode = "FIXED"
scene.render.threads = min(6, os.cpu_count() or 4)
scene.view_settings.view_transform = "Standard"
scene.view_settings.exposure = -.35
scene.world.use_nodes = True

THEME = PLAN["theme"]
SKY = {"snow": (.49, .72, .98), "meadow": (.45, .75, .95),
       "cave": (.05, .07, .12), "sunset": (.98, .62, .38)}[THEME]
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (*SKY, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = .55
R = random.Random(73)


def clamp(x, a=0, b=1):
    return max(a, min(b, x))


def mat(name, c, metal=0, rough=.8, emit=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*c, 1)
    m.use_nodes = True
    n = m.node_tree.nodes
    if emit:
        n.clear()
        sh = n.new("ShaderNodeEmission")
        sh.inputs[0].default_value = (*c, 1)
        sh.inputs[1].default_value = emit
        out = n.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(sh.outputs[0], out.inputs[0])
    else:
        sh = n.get("Principled BSDF")
        sh.inputs["Base Color"].default_value = (*c, 1)
        sh.inputs["Metallic"].default_value = metal
        sh.inputs["Roughness"].default_value = rough
    return m


def pixelmat(name, c, spread=.16):
    """Original 16x16 pixel texture, nearest filtering (voxel look)."""
    m = mat(name, c, rough=.94)
    n, links = m.node_tree.nodes, m.node_tree.links
    im = bpy.data.images.new(name + " px", width=16, height=16, alpha=False)
    rr = random.Random(name)
    pixels = []
    for v in range(16):
        for u in range(16):
            shade = 1 + rr.uniform(-spread, spread)
            if (u // 4 + v // 4) % 2 == 0:
                shade *= .95
            pixels.extend([clamp(x * shade) for x in c] + [1])
    im.pixels[:] = pixels
    im.pack()
    tex = n.new("ShaderNodeTexImage")
    tex.image = im
    tex.interpolation = "Closest"
    coord = n.new("ShaderNodeTexCoord")
    uv = n.new("ShaderNodeVectorMath")
    uv.operation = "SCALE"
    uv.inputs["Scale"].default_value = 4.0
    links.new(coord.outputs["UV"], uv.inputs[0])
    links.new(uv.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], n.get("Principled BSDF").inputs["Base Color"])
    return m


GROUND = {
    "snow": [pixelmat(f"Snow{i}", c, .09) for i, c in
             enumerate([(.80, .91, .98), (.66, .82, .92), (.92, .96, .97)])],
    "meadow": [pixelmat(f"Grass{i}", c, .21) for i, c in
               enumerate([(.20, .49, .18), (.25, .58, .20), (.13, .39, .16)])],
    "cave": [pixelmat(f"Cave{i}", c, .27) for i, c in
             enumerate([(.23, .32, .40), (.33, .40, .44), (.15, .23, .32)])],
    "sunset": [pixelmat(f"Dusk{i}", c, .21) for i, c in
               enumerate([(.30, .42, .16), (.38, .48, .18), (.22, .34, .14)])],
}[THEME]
soil = [pixelmat(f"Soil{i}", c, .23) for i, c in
        enumerate([(.31, .22, .14), (.39, .27, .19), (.24, .16, .14)])]
rock = [pixelmat(f"Rock{i}", c, .27) for i, c in
        enumerate([(.23, .32, .40), (.33, .40, .44), (.41, .47, .52)])]
plank = pixelmat("Plank", (.48, .25, .09), .22)
plankdark = pixelmat("Dark timber", (.28, .14, .05), .20)
pine = pixelmat("Pine", (.083, .22, .17), .28)
iron = mat("Iron", (.2, .27, .30), .7, .33)
cyan = mat("Crystal", (.05, .7, 1), emit=2.3)
ballmat = mat("Ball", (.85, .16, .12), rough=.45)
edge = mat("Shadow", (.02, .03, .04))
distant = [mat(f"Haze{i}", c) for i, c in
           enumerate([(.37, .52, .64), (.43, .58, .70), (.58, .70, .78)])]

bpy.ops.mesh.primitive_cube_add(size=1)
_tmp = bpy.context.object
_template = _tmp.data.copy()
bpy.data.objects.remove(_tmp, do_unlink=True)
_meshes = {}


def cube(name, loc, size, material, rot=None):
    if material.name not in _meshes:
        m = _template.copy()
        m.materials.clear()
        m.materials.append(material)
        _meshes[material.name] = m
    o = bpy.data.objects.new(name, _meshes[material.name])
    scene.collection.objects.link(o)
    o.location, o.scale = loc, size
    if rot:
        o.rotation_euler = rot
    return o


def ball_obj(name, loc, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=loc)
    o = bpy.context.object
    o.name, o.scale = name, scale
    o.data.materials.append(material)
    return o


def light(name, typ, loc, energy, color, size=2):
    d = bpy.data.lights.new(name, typ)
    d.energy, d.color = energy, color
    if typ == "AREA":
        d.shape, d.size = "DISK", size
    o = bpy.data.objects.new(name, d)
    scene.collection.objects.link(o)
    o.location = loc
    return o


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


# --- voxel world: ground, cliff faces, layered mountains, trees -----------
for xx in range(-10, 11) if not PLAN.get("platforms") else []:
    for yy in range(-2, 4):
        cube("Ground", (xx, yy, -.12), (.995, .995, .24), R.choice(GROUND))
        cube("Earth", (xx, yy, -.74), (.995, .995, 1.0), R.choice(soil))
        if yy == 3:
            for j in range(3):
                cube("Cliff", (xx, yy, -1.72 - j * .96), (.985, .985, .95), R.choice(rock))
for layer, y, scale in [(0, 8, 1.25), (1, 14, 1.9), (2, 24, 2.7)]:
    for ix in range(-11, 12):
        h = max(2, int(5 + 3 * sin(ix * .53 + layer) + 2 * sin(ix * .97) + R.uniform(-1, 2)))
        if abs(ix) < 3:
            h = max(2, h - 3 - layer)
        for j in range(0, h, 2):
            cube("Mountain", (ix * scale, y, -2.5 + (j + .95) * scale),
                 (scale * .95, scale * 1.24, scale * 1.9),
                 R.choice(rock if layer == 0 else distant))
        cube("Crown", (ix * scale, y, -2.5 + h * scale),
             (scale * .96, scale * 1.3, scale * .24), GROUND[0])
for xx, yy, h in [(-7, 2, 2.2), (-4.5, 3, 2.5), (4.5, 3, 2.6), (7.5, 2, 2.4), (-9, 4, 3)]:
    cube("Trunk", (xx, yy, h * .45), (.25, .25, h * .9), plankdark)
    for j, t in enumerate((.4, .62, .82)):
        w = 1.12 - j * .28
        cube("Canopy", (xx, yy, h * t), (w, w, .54), pine)
        if THEME == "snow":
            cube("Snow cap", (xx, yy, h * t + .29), (w * .97, w * .97, .07), GROUND[0])

lava_mat = mat("Lava", (1, .32, .02), emit=2.6)
lava_dark = mat("Lava crust", (.45, .08, .01), emit=1.2)
for pf in PLAN.get("platforms", []):
    if pf["type"] == "lava":
        cube("Lava", (pf["x"], 0, pf["z"] - .1), (pf["w"], 5.5, .2), lava_mat)
        for _ in range(14):
            cube("Lava crust", (pf["x"] + R.uniform(-pf["w"] / 2, pf["w"] / 2),
                                R.uniform(-2, 2.5), pf["z"] + .01),
                 (R.uniform(.3, .9), R.uniform(.3, .8), .05), lava_dark)
    else:
        m = plank if pf["type"] == "wood" else rock[1]
        cube("Platform", (pf["x"], 0, pf["z"] - pf["h"] / 2),
             (pf["w"], 4.6, pf["h"]), m)
        cube("Platform top", (pf["x"], 0, pf["z"] - .035),
             (pf["w"] + .06, 4.7, .07),
             mat("Stone top", (.52, .58, .64), emit=.45))
        # support pillar down into the chasm so platforms read as stone
        cube("Pillar", (pf["x"], .6, pf["z"] - pf["h"] - 1.6),
             (pf["w"] * .55, 2.2, 3.2), rock[0])

key = light("Sun", "SUN", (-4, -6, 8), 2.4, (1, .83, .62), .12)
key.rotation_euler = (.37, -.62, -.38)
key.data.angle = .15
rim = light("Sky", "AREA", (1, 4, 8), 750, (.40, .67, 1), 7)
aim(rim, (0, 0, 0))
fill = light("Bounce", "AREA", (-2, -5, 4), 380, (.76, .88, 1), 6)
aim(fill, (0, 0, 1))
if THEME == "cave":
    key.data.energy = .7
    for x in (-5, 0, 5):
        light("Torch", "POINT", (x, -1, 2.2), 260, (1, .55, .2), .5)

camd = bpy.data.cameras.new("Cinematic camera")
camera = bpy.data.objects.new("Cinematic camera", camd)
scene.collection.objects.link(camera)
camd.type = "ORTHO"
camd.clip_end = 100
scene.camera = camera

# --- flat 2D rig (Yellow Hero / Teal Friend), same look as render-story ---
outline = mat("Outline", (.018, .023, .036), emit=1)
visor = mat("Visor", (.012, .03, .052), emit=1)
eye = mat("Eyes", (.98, .99, .92), emit=1)
swordcyan = mat("Sword", (.05, .77, .87), emit=1)
swordlight = mat("Blade glint", (.65, 1, 1), emit=1)
gripmat = mat("Grip", (.53, .23, .07), emit=1)
PALETTES = {
    "yellow": (mat("Yellow", (1, .62, .075), emit=1),
               mat("Yellow shade", (.74, .30, .055), emit=1),
               mat("Yellow hi", (1, .84, .35), emit=1),
               mat("Scarf", (.86, .14, .025), emit=1),
               mat("Scarf edge", (1, .33, .08), emit=1)),
    "teal": (mat("Teal", (.04, .74, .72), emit=1),
             mat("Teal shade", (.02, .38, .46), emit=1),
             mat("Teal hi", (.46, 1, .93), emit=1),
             mat("Teal scarf", (.04, .15, .30), emit=1),
             mat("Teal scarf edge", (.08, .45, .64), emit=1)),
}


def poly_obj(name, n, material):
    m = bpy.data.meshes.new(name + " mesh")
    m.from_pydata([(0, 0, 0)] * n, [], [list(range(n))])
    m.materials.append(material)
    o = bpy.data.objects.new(name, m)
    scene.collection.objects.link(o)
    return o


def setpoly(o, pts, y):
    for v, (x, z) in zip(o.data.vertices, pts):
        v.co = (x, y, z)
    o.data.update()


def circlepts(x, z, rx, rz, n=28):
    return [(x + rx * cos(2 * pi * i / n), z + rz * sin(2 * pi * i / n)) for i in range(n)]


def rectpts(x, z, w, h):
    return [(x - w / 2, z - h / 2), (x + w / 2, z - h / 2),
            (x + w / 2, z + h / 2), (x - w / 2, z + h / 2)]


def capsulepts(a, b, w, n=10):
    th = atan2(b[1] - a[1], b[0] - a[0])
    r = w / 2
    return ([(a[0] + r * cos(th + pi / 2 + pi * i / (n - 1)),
              a[1] + r * sin(th + pi / 2 + pi * i / (n - 1))) for i in range(n)] +
            [(b[0] + r * cos(th - pi / 2 + pi * i / (n - 1)),
              b[1] + r * sin(th - pi / 2 + pi * i / (n - 1))) for i in range(n)])


class FlatRig:
    def __init__(self, who):
        body, shade, hi, scarf, scarflight = PALETTES[who]
        self.body, self.hi, self.scarf, self.scarflight = body, hi, scarf, scarflight
        self.parts = {}
        for name in ("far_upper_arm", "far_forearm", "far_thigh", "far_shin",
                     "near_thigh", "near_shin", "torso",
                     "near_upper_arm", "near_forearm"):
            self.parts[name] = (poly_obj(who + name + " o", 20, outline),
                                poly_obj(who + name, 20, shade if name.startswith("far") else body))
        self.shape = {}
        for name, n, m in [("head_o", 28, outline), ("head", 28, body),
                           ("head_high", 28, hi), ("visor_o", 4, outline),
                           ("visor", 4, visor), ("eye1", 4, eye), ("eye2", 4, eye),
                           ("mouth", 4, outline), ("scarf_o", 6, outline),
                           ("scarf", 6, scarf), ("scarf_tail_o", 6, outline),
                           ("scarf_tail", 6, scarflight), ("sword_o", 6, outline),
                           ("sword", 6, swordcyan), ("blade_facet", 4, swordlight),
                           ("grip", 4, gripmat), ("cross", 4, iron),
                           ("near_foot_o", 6, outline), ("near_foot", 6, shade),
                           ("near_sole", 4, outline), ("far_foot_o", 6, outline),
                           ("far_foot", 6, shade), ("far_sole", 4, outline)]:
            self.shape[name] = poly_obj(who + name, n, m)
        self.y = -.45
        self.last_hand = (0, 0)

    def segment(self, k, a, b, width, layer):
        o, i = self.parts[k]
        setpoly(o, capsulepts(a, b, width + .045), self.y - layer)
        setpoly(i, capsulepts(a, b, width), self.y - layer - .008)

    def shape_set(self, k, pts, layer, vis=True):
        o = self.shape[k]
        o.hide_render = not vis
        if vis:
            setpoly(o, pts, self.y - layer)

    def pose(self, st, frame):
        x, z, face = st.x, st.z, st.face
        self.y = st.y
        sx, sz = st.squash_x, st.squash_z
        J = {k: (x + face * v[0] * sx, z + v[1] * sz) for k, v in st.joints.items()}
        sh, hip, head = J["shoulder"], J["hip"], J["head"]

        def ik2(start, target, L=.39, side=1):
            dx, dz = target[0] - start[0], target[1] - start[1]
            d = max(.0001, math.hypot(dx, dz))
            d0 = min(d, 2 * L - .003)
            ux, uz = dx / d, dz / d
            end = (start[0] + ux * d0, start[1] + uz * d0)
            bend = math.sqrt(max(0, L * L - d0 * d0 / 4))
            joint = (start[0] + ux * d0 / 2 - side * uz * bend,
                     start[1] + uz * d0 / 2 + side * ux * bend)
            return joint, end

        if st.foot_targets:
            for side_name, target in st.foot_targets.items():
                J[side_name + "_knee"], J[side_name + "_foot"] = ik2(
                    hip, (target[0], target[1] + .07), .405, face)
        hand, el = J["near_hand"], J["near_elbow"]
        if st.hand_target is not None:
            el, hand = ik2(sh, st.hand_target, .39, face)
        if st.far_target is not None:
            J["far_elbow"], J["far_hand"] = ik2(sh, st.far_target, .39, -face)
        self.last_hand = hand
        self.segment("far_upper_arm", sh, J["far_elbow"], .145, .012)
        self.segment("far_forearm", J["far_elbow"], J["far_hand"], .135, .014)
        for side_name, layer in (("far", .015), ("near", .040)):
            self.segment(side_name + "_thigh", hip, J[side_name + "_knee"], .19, layer)
            self.segment(side_name + "_shin", J[side_name + "_knee"],
                         J[side_name + "_foot"], .17, layer + .002)
        # visible foot pads with dark soles, toe in facing direction.
        # Ankle sits .07 above the sole; foot_targets are sole centres.
        for side_name, layer in (("far", .020), ("near", .045)):
            ax, az = J[side_name + "_foot"]
            sole_z = az - .07
            toe, heel = ax + face * .17, ax - face * .09
            pad = [(heel, sole_z), (toe, sole_z), (toe + face * .03, sole_z + .045),
                   (ax + face * .10, sole_z + .11), (ax - face * .05, sole_z + .11),
                   (heel, sole_z + .06)]
            self.shape_set(side_name + "_foot_o",
                           [(ax + (a - ax) * 1.12, sole_z + (b - sole_z) * 1.25)
                            for a, b in pad], layer)
            self.shape_set(side_name + "_foot", pad, layer + .004)
            self.shape_set(side_name + "_sole",
                           rectpts((toe + heel) / 2, sole_z + .016,
                                   abs(toe - heel) + .04, .032), layer + .008)
        self.segment("torso", hip, sh, .265, .062)
        self.segment("near_upper_arm", sh, el, .165, .08)
        self.segment("near_forearm", el, hand, .155, .082)
        hx, hz = head
        rx, rz = .325 * sx, .325 * sz
        self.shape_set("head_o", circlepts(hx, hz, rx + .025, rz + .025), .085)
        self.shape_set("head", circlepts(hx, hz, rx, rz), .09)
        self.shape_set("head_high", circlepts(hx - .12 * sx, hz + .12 * sz, .085, .026), .096)
        self.shape_set("visor_o", rectpts(hx + face * .025, hz + .025, .517 * sx, .225 * sz), .097)
        self.shape_set("visor", rectpts(hx + face * .025, hz + .025, .48 * sx, .19 * sz), .102)
        eh = .105 if st.emotion == "surprise" else .077 if st.emotion == "determined" else .05
        shift = face * .035
        self.shape_set("eye1", rectpts(hx - .105 + shift, hz + .02, .066, eh), .114)
        self.shape_set("eye2", rectpts(hx + .10 + shift, hz + .02, .066, eh), .114)
        self.shape_set("mouth", rectpts(hx + face * .035, hz - .14, .088,
                                        .045 if st.emotion == "surprise" else .02), .11)
        sxp, szp = sh
        sc = [(sxp - .20, szp + .08), (sxp + .20, szp + .08), (sxp + .23, szp - .09),
              (sxp + .04, szp - .15), (sxp - .12, szp - .12), (sxp - .22, szp - .05)]
        self.shape_set("scarf_o", sc, .100)
        self.shape_set("scarf", [(sxp + (a - sxp) * .88, szp + (b - szp) * .82)
                                 for a, b in sc], .106)
        tail = face * (-.48 - .12 * min(1, abs(st.vel)))
        wave = .11 * sin(frame * .27)
        pts = [(sxp - face * .08, szp + .02), (sxp + tail * .56, szp + .07 + wave),
               (sxp + tail, szp + .02 + wave), (sxp + tail * .84, szp - .09 + wave),
               (sxp + tail * .55, szp - .11 + wave), (sxp - face * .08, szp - .08)]
        self.shape_set("scarf_tail_o", [(sxp + (a - sxp) * 1.04, szp + (b - szp) * 1.15)
                                        for a, b in pts], .073)
        self.shape_set("scarf_tail", pts, .078)
        # sword in the hero plane, grip follows the wrist
        ang = st.weapon_angle if face > 0 else pi - st.weapon_angle
        c, s = cos(ang), sin(ang)
        nx, nz = -s, c
        wp = lambda along, across: (hand[0] + c * along + nx * across,  # noqa: E731
                                    hand[1] + s * along + nz * across)
        show = st.weapon == "sword"
        self.shape_set("sword_o", [wp(.04, -.14), wp(.80, -.14), wp(.975, 0),
                                   wp(.80, .14), wp(.04, .14), wp(-.04, 0)], .126, show)
        self.shape_set("sword", [wp(.08, -.11), wp(.77, -.11), wp(.95, 0),
                                 wp(.77, .11), wp(.08, .11), wp(-.015, 0)], .132, show)
        self.shape_set("blade_facet", [wp(.13, .025), wp(.76, .025), wp(.95, 0),
                                       wp(.73, .09)], .138, show)
        self.shape_set("grip", [wp(-.19, -.055), wp(.14, -.055),
                                wp(.14, .055), wp(-.19, .055)], .14, show)
        self.shape_set("cross", [wp(.12, -.19), wp(.18, -.19),
                                 wp(.18, .19), wp(.12, .19)], .145, show)


rigs = {who: FlatRig(who) for who in ("yellow", "teal")}
shadows = {who: ball_obj(who + " shadow", (0, 0, .005), (.39, .14, .006), edge)
           for who in rigs}

# --- props ------------------------------------------------------------------
prop_objs = {}
for prop in PLAN["props"]:
    pid, ptype = prop["id"], prop["type"]
    if ptype == "crate":
        body = cube(pid, (prop["x"], prop["y"], prop["z"] + .55), (1.1, 1.1, 1.1), plank)
        bands = [cube(pid + " band", (0, 0, -20), (.08, 1.14, .1), iron) for _ in range(2)]
        prop_objs[pid] = (body, bands)
    elif ptype == "gem":
        prop_objs[pid] = (cube(pid, (prop["x"], prop["y"], prop["z"] + .15),
                               (.4, .4, .42), cyan, rot=(.3, .25, .2)), [])
    elif ptype == "ball":
        prop_objs[pid] = (ball_obj(pid, (prop["x"], prop["y"], prop["z"] + .21),
                                   (.21, .21, .21), ballmat), [])
    elif ptype == "plank":
        prop_objs[pid] = (cube(pid, (prop["x"], prop["y"], prop["z"] + .08),
                               (1.6, .5, .16), plank), [])
    else:  # rock
        prop_objs[pid] = (cube(pid, (prop["x"], prop["y"], prop["z"] + .35),
                               (.8, .8, .7), rock[0], rot=(0, .12, .08)), [])

snowflakes = []
if THEME == "snow":
    snowflakes = [cube("Snow mote", (R.uniform(-9, 9), R.uniform(-2, 6),
                                     R.uniform(0, 7)), (.033, .033, .033), GROUND[0])
                  for _ in range(38)]
flake_base = [tuple(o.location) for o in snowflakes]

timeline = {e["frame"]: e for e in COMPILED["timeline"]}
camera_track = {c["frame"]: c for c in COMPILED["camera"]}
qa_contacts = []


def draw_frame(f):
    entry = timeline[f]
    cam = camera_track[f]
    theta = cam["azimuth"]
    camera.location = (cam["center_x"] + 12 * sin(theta), -12 * cos(theta),
                       cam["look_z"] + cam["height"])
    aim(camera, (cam["center_x"], 0, cam["look_z"]))
    camd.ortho_scale = cam["ortho"]
    for who, rig in rigs.items():
        st = entry["actors"][who]
        rig.pose(st, f)
        # rotate the whole flat drawing into the camera-facing plane
        ct, stn = cos(theta), sin(theta)
        for o in [o for pair in rig.parts.values() for o in pair] + list(rig.shape.values()):
            if o.hide_render:
                continue
            for v in o.data.vertices:
                vx, vy, vz = v.co
                dx, dy = vx - st.x, vy - st.y
                v.co = (st.x + ct * dx - stn * dy, st.y + stn * dx + ct * dy, vz)
            o.data.update()
        sh = shadows[who]
        sh.location = (st.x, st.y, ground_height(PLAN, st.x, hint=st.z) + .012)
        sh.scale = (.40 + min(.15, abs(st.z) * .04), .16, .006)
        if st.hand_target is not None:
            qa_contacts.append({"frame": f, "actor": who,
                                "hand": [round(v, 3) for v in rig.last_hand],
                                "target": [round(v, 3) for v in st.hand_target]})
    for pid, (body, bands) in prop_objs.items():
        pr = entry["props"][pid]
        half = {"crate": .55, "gem": .2, "ball": .21, "plank": .08, "rock": .35}[pr["type"]]
        body.location = (pr["x"], pr["y"], pr["z"] + (half if pr["z"] <= .01 else 0))
        for i, band in enumerate(bands):
            band.location = (pr["x"] + (-.5 if i == 0 else .5), pr["y"],
                             body.location.z + .35)
    for j, o in enumerate(snowflakes):
        xx, yy, zz = flake_base[j]
        o.location = (xx + .20 * sin(f * .02 + j), yy, ((zz - f * .008) % 7))


def audio_and_assemble():
    v7 = ROOT / "scripts" / "v7"
    sys.path.insert(0, str(v7))
    import numpy as np
    from score_v7 import score
    from v7_foley import amp, eq, fade, measure, mix, peak, rms, save_wave, RATE
    dur = PLAN["duration_seconds"]
    beats = max(1, int(dur // 6))
    scoreplan = {"scenes": [{"seconds": dur / beats,
                             "actions": [{"emotion": "joy", "verb": "idle"}]}
                            for _ in range(beats)]}
    score(scoreplan, OUT / "score.wav")
    sheet = {"duration_seconds": dur, "sound_cues": COMPILED["cues"],
             "no_voice": True}
    (OUT / "Audio-Sheet.json").write_text(json.dumps(sheet, indent=2))
    report = mix(sheet["sound_cues"], dur, OUT / "foley.wav",
                 OUT / "Foley-QA.json", music=OUT / "score.wav", strict=True)
    assert all(l["mode"] != "voice" for e in report["events"] for l in e["layers"])

    def readw(path):
        with wave.open(str(path), "rb") as w:
            return (np.frombuffer(w.readframes(w.getnframes()), "<i2")
                    .reshape(-1, 2).astype(np.float32) / 32768)

    x = readw(OUT / "foley.wav")
    # silence drop just before the payoff (last 15%): impact lands harder
    drop_at = round(dur * .85 * RATE)
    m = round(.04 * RATE)
    x[drop_at - m:drop_at] *= np.linspace(1, 0, m)[:, None]
    x[drop_at:drop_at + round(.25 * RATE)] = 0
    rng = np.random.default_rng(72)
    amb = eq(rng.normal(0, 1, len(x)), 80, 600)
    amb = fade(amb * amp(-36) / max(rms(amb), 1e-8), .2, .2)
    x += amb[:, None] * .8
    x *= min(1, amp(-4) / max(peak(x), 1e-8))
    save_wave(OUT / "mix.wav", x)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-start_number", "1",
         "-i", str(FOLDER / "frame_%04d.png"), "-i", str(OUT / "mix.wav"),
         "-frames:v", str(FRAMES), "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "144k",
         "-movflags", "+faststart", str(OUT / "video.mp4")], check=True)
    # contact sheet for phone review
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(OUT / "video.mp4"),
         "-vf", f"fps={max(1, int(12 / dur * 10)) / 10},scale=270:480,tile=4x3",
         "-frames:v", "1", str(OUT / "contact-sheet.jpg")], check=False)
    ff = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(OUT / "video.mp4")], text=True))
    v = next(s for s in ff["streams"] if s["codec_type"] == "video")
    assert int(v["nb_frames"]) == FRAMES
    assert abs(float(ff["format"]["duration"]) - dur) < .15
    qa = {"title": PLAN["title"], "frames": FRAMES, "duration": dur,
          "resolution": [args.width, args.height], "engine": scene.render.engine,
          "audio_cues": len(sheet["sound_cues"]), "no_voice": True,
          "audio_measure": measure(OUT / "mix.wav"),
          "hand_contacts_checked": len(qa_contacts),
          "foot_qa": COMPILED.get("foot_qa"),
          "human_review": "Frame/decode checks only; watch the contact sheet."}
    (OUT / "QA.json").write_text(json.dumps(qa, indent=2))
    print("ASP_FILM_DONE", OUT / "video.mp4", flush=True)


if args.assemble_only:
    # QA contacts are recomputed from the compiled timeline, no render needed
    for f in range(1, FRAMES + 1):
        draw_frame(f)
    audio_and_assemble()
elif args.preview:
    picks = sorted({max(1, int(FRAMES * q)) for q in
                    (.03, .15, .3, .45, .6, .75, .88, .97)})
    for f in picks:
        scene.frame_set(f)
        draw_frame(f)
        scene.render.filepath = str(OUT / f"preview_{f:04}.png")
        bpy.ops.render.render(write_still=True)
    print("ASP_FILM_PREVIEW", picks, flush=True)
else:
    for f in range(args.start, END + 1):
        scene.frame_set(f)
        draw_frame(f)
        scene.render.filepath = str(FOLDER / f"frame_{f:04}.png")
        bpy.ops.render.render(write_still=True)
        if f % 30 == 0:
            print("ASP_FRAME", f, flush=True)
    (OUT / "Motion-QA.json").write_text(json.dumps(
        {"frames_rendered": END - args.start + 1, "start": args.start,
         "end": END, "hand_contacts": qa_contacts}, indent=2))
    if not args.frames_only:
        if args.start != 1 or END != FRAMES:
            raise ValueError("MP4 export needs all frames; use --frames-only for chunks")
        audio_and_assemble()
