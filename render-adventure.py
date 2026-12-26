"""ASP Motion Lab 2.5D Frostbridge outdoor adventure, Blender headless. Native flat 2D hero + 3D world.
Usage: blender --background --factory-startup --python render.py -- --output output
Optional --preview --engine CYCLES --width 540 --height 960 --samples 8.
All assets created procedurally; recorded CC0 action Foley is reused from scripts/v7.
"""
import bpy, math, random, json, os, sys, argparse, subprocess, wave
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt,atan2
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,default=ROOT/'adventure-spec.json');p.add_argument('--output',type=Path,default=Path('output'));p.add_argument('--engine',default='EEVEE',choices=['EEVEE','CYCLES']);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960);p.add_argument('--samples',type=int,default=8);p.add_argument('--preview',action='store_true');p.add_argument('--validate-only',action='store_true');p.add_argument('--denoise',action='store_true');p.add_argument('--assemble-only',action='store_true');p.add_argument('--audio-only',action='store_true');p.add_argument('--frames-only',action='store_true');p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=450);p.add_argument('--v7-dir',type=Path,default=ROOT/'scripts'/'v7');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
SPEC=json.loads(args.spec.read_text());FPS=SPEC['fps'];FR=int(FPS*SPEC['duration_seconds']);OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True);FOLDER=OUT/'frames';FOLDER.mkdir(exist_ok=True)
assert SPEC['wordless'] and FPS==30 and FR==450 and len(SPEC['beats'])==5
assert SPEC['shots'][0]['frames'][0]==1 and SPEC['shots'][-1]['frames'][1]==FR
assert all(a['frames'][1]+1==b['frames'][0] for a,b in zip(SPEC['shots'],SPEC['shots'][1:]))
assert all(b-a+1<=75 for a,b in [s['frames'] for s in SPEC['shots']])
(OUT/'Scene-Spec.json').write_text(json.dumps(SPEC,indent=2))
# Clear factory defaults; no UI/addons needed.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
try:scene.render.engine='BLENDER_EEVEE_NEXT' if args.engine=='EEVEE' else 'CYCLES'
except TypeError:scene.render.engine='BLENDER_EEVEE' if args.engine=='EEVEE' else 'CYCLES'
if scene.render.engine=='CYCLES':
 scene.cycles.samples=args.samples;scene.cycles.use_denoising=args.denoise;scene.cycles.device='CPU';scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=2;scene.cycles.glossy_bounces=1
else:
 if hasattr(scene,'eevee'):
  e=scene.eevee
  for k,v in [('taa_render_samples',max(8,args.samples)),('use_gtao',True),('gtao_distance',2.5),('gtao_factor',1.4),('use_soft_shadows',True),('use_bloom',True)]:
   if hasattr(e,k):setattr(e,k,v)
scene.render.resolution_x=args.width;scene.render.resolution_y=args.height;scene.render.resolution_percentage=55 if args.preview else 100
scene.render.fps=FPS;scene.frame_start=1;scene.frame_end=FR;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.film_transparent=False
scene.render.threads_mode='FIXED';scene.render.threads=min(6,os.cpu_count() or 4)
scene.view_settings.view_transform='Standard';scene.view_settings.exposure=-.3
scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.065,.105,.16,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.33
R=random.Random(73)
def clamp(x,a=0,b=1):return max(a,min(b,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def lerp(a,b,u):return a+(b-a)*u
def mixp(a,b,u):return tuple(lerp(x,y,u) for x,y in zip(a,b))
def sample(keys,f,curve=True):
 if f<=keys[0][0]:return keys[0][1]
 for (fa,a),(fb,b) in zip(keys,keys[1:]):
  if f<=fb:
   q=(f-fa)/(fb-fa);q=ease(q) if curve else q
   return mixp(a,b,q) if isinstance(a,(tuple,list)) else lerp(a,b,q)
 return keys[-1][1]
def mat(name,c,metal=0,rough=.75,emit=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;n=m.node_tree.nodes
 if emit:
  n.clear();sh=n.new('ShaderNodeEmission');sh.inputs[0].default_value=(*c,1);sh.inputs[1].default_value=emit;out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(sh.outputs[0],out.inputs[0])
 else:
  sh=n.get('Principled BSDF');sh.inputs['Base Color'].default_value=(*c,1);sh.inputs['Metallic'].default_value=metal;sh.inputs['Roughness'].default_value=rough
 return m
stone=[mat(f'Stone {i}',c) for i,c in enumerate([(0.12,.19,.24),(.15,.23,.28),(.19,.26,.30),(.11,.15,.20),(.22,.27,.29)])]
edge=mat('Dark grout',(.039,.059,.075));topmat=mat('Worn tile',(.21,.28,.31));brickdark=mat('Deep structure',(.055,.10,.14));copper=mat('Copper bands',(.52,.23,.08),.65,.36);iron=mat('Dark steel',(.2,.27,.30),.7,.33);wood=mat('Wood',(.37,.15,.055));bone=mat('Bone',(.76,.79,.68));bone2=mat('Weathered bone',(.43,.52,.45));black=mat('Mob eyes',(.008,.014,.02));green=mat('Slime',(.12,.62,.23),0,.42);green2=mat('Slime flecks',(.33,.84,.35));golem=mat('Golem basalt',(.35,.44,.43),.15,.8);golem2=mat('Golem trim',(.17,.24,.25),.4,.55);amber=mat('Torch light',(1,.33,.045),emit=3.4);cyan=mat('Crystal power',(.05,.7,1),emit=2.3);danger=mat('Danger red',(1,.095,.035),emit=2.8);smearmat=mat('Hit trail',(.4,.93,1),emit=1.6);sparkmat=mat('Impact sparks',(1,.69,.2),emit=2.3);white=mat('Impact white',(1,1,.92),emit=2.6)
# Flat hero palette. Native mesh polygons, no pasted photo or sprite texture.
outline=mat('Hero dark outline',(.018,.023,.036),emit=1);gold=mat('Hero warm yellow',(1,.62,.075),emit=1);goldshade=mat('Hero shadow',(.74,.30,.055),emit=1);goldhi=mat('Hero highlight',(1,.84,.35),emit=1);scarf=mat('Hero scarf',(.86,.14,.025),emit=1);scarflight=mat('Scarf edge',(1,.33,.08),emit=1);visor=mat('Black visor',(.012,.03,.052),emit=1);visglint=mat('Visor glint',(.10,.27,.33),emit=1);eye=mat('Square white eyes',(.98,.99,.92),emit=1);swordcyan=mat('Cyan sword',(.05,.77,.87),emit=1);swordlight=mat('Blade glint',(.65,1,1),emit=1);sworddark=mat('Blade darker facet',(.018,.35,.46),emit=1);hammermat=mat('Flat hammer stone',(.43,.56,.62),emit=1);hammerwood=mat('Flat hammer handle',(.53,.23,.07),emit=1)
# Warm/cool light responds on the flat native hero rather than imposing a heavy outline.
for m,base,strength in [(gold,(.84,.46,.055),.42),(goldhi,(1,.76,.27),.52),(hammermat,(.36,.46,.53),.32)]:
 n=m.node_tree.nodes;n.clear();sh=n.new('ShaderNodeBsdfPrincipled');sh.inputs['Base Color'].default_value=(*base,1);sh.inputs['Roughness'].default_value=.72;sh.inputs['Emission Color'].default_value=(*base,1);sh.inputs['Emission Strength'].default_value=strength;out=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(sh.outputs[0],out.inputs['Surface'])
# A shared bevel mesh makes real 3D blocks with economical render cost.
bpy.ops.mesh.primitive_cube_add(size=1);tmp=bpy.context.object;template=tmp.data.copy();bpy.data.objects.remove(tmp,do_unlink=True);meshes={}
def cube(name,loc,size,material,rot=None):
 if material.name not in meshes:
  m=template.copy();m.materials.clear();m.materials.append(material);meshes[material.name]=m
 o=bpy.data.objects.new(name,meshes[material.name]);scene.collection.objects.link(o);o.location=loc;o.scale=size
 if rot:o.rotation_euler=rot
 return o
def ball(name,loc,scale,material):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(material);return o
def light(name,typ,loc,energy,color,size=2):
 d=bpy.data.lights.new(name,typ);d.energy=energy;d.color=color
 if typ=='AREA':d.shape='DISK';d.size=size
 if typ=='POINT':d.shadow_soft_size=size
 o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;return o
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
# Real textured 3D cubic landscape and airy depth. These are original palette textures,
# not downloaded game assets. UV mapped manufactured pixel pattern, nearest filtering.
def pixelmat(name,c,spread=.13,metal=0,rough=.94):
 m=mat(name,c,metal,rough);n=m.node_tree.nodes;links=m.node_tree.links;im=bpy.data.images.new(name+' original pixel 16x16',width=16,height=16,alpha=False);rr=random.Random(name)
 pixels=[]
 for v in range(16):
  for u in range(16):
   shade=1+rr.uniform(-spread,spread)
   if (u//4+v//4)%2==0:shade*=.95
   pixels.extend([clamp(x*shade) for x in c]+[1])
 im.pixels[:]=pixels;im.pack();tex=n.new('ShaderNodeTexImage');tex.image=im;tex.interpolation='Closest';coord=n.new('ShaderNodeTexCoord');uv=n.new('ShaderNodeVectorMath');uv.operation='SCALE';uv.inputs['Scale'].default_value=4.0;links.new(coord.outputs['UV'],uv.inputs[0]);links.new(uv.outputs['Vector'],tex.inputs['Vector']);links.new(tex.outputs['Color'],n.get('Principled BSDF').inputs['Base Color']);return m
snow=[pixelmat('Snow cap '+str(i),c,.09) for i,c in enumerate([(0.80,.91,.98),(.66,.82,.92),(.92,.96,.97)])]
rock=[pixelmat('Slate voxel '+str(i),c,.27) for i,c in enumerate([(.23,.32,.40),(.33,.40,.44),(.15,.23,.32),(.41,.47,.52),(.25,.36,.47)])]
soil=[pixelmat('Frozen earth '+str(i),c,.23) for i,c in enumerate([(.31,.22,.14),(.39,.27,.19),(.24,.16,.14)])]
ice=pixelmat('Frosted ice',(.34,.67,.79),.22,.05,.37);icebright=pixelmat('Blue ice rim',(.55,.82,.92),.12,.19,.27);plank=pixelmat('Bridge timber',(.48,.25,.09),.22);plankdark=pixelmat('Dark timber',(.28,.14,.05),.20);pine=pixelmat('Conifer voxels',(.083,.22,.17),.28);pine2=pixelmat('Forest green',(.16,.33,.22),.25);distant=[mat('Haze ridge '+str(i),c) for i,c in enumerate([(.37,.52,.64),(.43,.58,.70),(.58,.70,.78)])];water=mat('River',(.08,.34,.55),.25,.29);lineblue=mat('Bridge power blue',(.09,.80,.90),emit=1.5);solar=mat('Distant warm ice glow',(1,.67,.24),emit=1.4)
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.49,.72,.98,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.52
scene.view_settings.exposure=-.45
# Hero's two physical cliff banks, continuous boxed cross sections visible below snow lip.
for side,xs in [('left',range(-8,-1)),('right',range(2,10))]:
 for xx in xs:
  for yy in range(-2,4):
   if abs(yy)>1 and (xx+yy)%4==0:continue
   cube('Snow walking surface '+side,(xx,yy,-.12),(.995,.995,.24),R.choice(snow))
   cube('Rough frozen soil '+side,(xx,yy,-.74),(.995,.995,1.0),R.choice(soil))
   if yy in (-2,3) or xx in (-2,2):
    for j in range(3):cube('Exposed canyon rock '+side,(xx,yy,-1.72-j*.99),(.98,.98,.98),R.choice(rock))
# Gap truly empty between x=-1.5 and +1.5; water below and ice formations.
cube('Deep turquoise river',(0,3.0,-4.8),(26,23,.20),water)
for xx in range(-7,9):
 for yy in (-3,4,5):
  if R.random()<.4:
   z=R.uniform(-4.4,-3.2);cube('Broken river ice',(xx,yy,z),(R.uniform(.4,.95),.85,.19),ice)
# Far Lands-inspired vast, irregular stepped mountains. Do not copy the reference landscape.
for layer,y,scale,m0 in [(0,12,1.5,rock),(1,23,2.4,distant),(2,39,3.6,distant)]:
 for ix in range(-11,12):
  x=ix*scale;h=max(2,int(5+3*sin(ix*.53+layer)+2*sin(ix*.97+layer*1.3)+R.uniform(-1,2)));base=-1.5-layer*.3
  if abs(ix)<3:h=max(2,h-3-layer)
  for band in range(0,h,2):
   z=base+band*scale+.98*scale;c=R.choice(m0);off=R.choice([-.18,0,.18])*scale
   cube('Jagged distant rock formation',(x+off,y+R.uniform(-.45,.45)*scale,z),(scale*.95,scale*R.uniform(.9,1.55),scale*1.91),c)
  cube('Stepped snowy mountain summit',(x,y,base+h*scale),(scale*.96,scale*1.3,scale*.27),snow[layer%3] if layer==0 else distant[-1])
# Snow-capped evergreens: block foliage and true-travel depth cues at believable scale.
for xx,yy,h in [(-6,2,1.8),(-4,3,2.1),(4,3,2.2),(7,2,2.4),(-8,4,2.8),(7,5,2.2)]:
 cube('Tree trunk',(xx,yy,h*.45),(.24,.24,h*.9),plankdark)
 for j,t in enumerate((.40,.62,.82)):
  w=1.1-j*.27;cube('Voxel pine crown',(xx,yy,h*t),(w,w,.56),pine if j%2==0 else pine2);cube('Snow pine cap',(xx,yy,h*t+.30),(w*.98,w*.98,.08),snow[j%3])
# Ice shards in foreground, and tiny snow edges for detail; no texture on our 2D hero.
for i in range(28):
 xx=R.choice([R.uniform(-7.4,-1.6),R.uniform(1.65,8.3)]);yy=R.choice([-1.6,2.25]);w=R.uniform(.10,.30);cube('Ice crystal',(xx,yy,w*.6),(w,w,w*1.2),icebright,rot=(0,.07,0))
# A single ice stepping block will shatter on contact. Its position is physically animated.
step=cube('Unsafe stepping block',(0.10,.05,-.30),(.92,.91,.61),ice)
step_cap=cube('Snow on stepping block',(0.10,.05,.022),(.92,.91,.05),snow[2])
# Hinge at near bank x=-1.5; plank length 3.0 exactly reaches x=1.5 on far bank.
hinge_x=-1.50;hinge_y=.05;hinge_z=.035
hinge=cube('Pivot axle',(hinge_x,hinge_y,hinge_z),(.27,1.48,.24),iron)
bridge=[]
for i in range(10):
 d=.16+i*.30;obj=cube('Hinged wooden plank',(0,0,-10),(.29,1.35,.15),plank if i%3 else plankdark);bridge.append((obj,d,0,.04))
for side in (-1,1):
 o=cube('Bridge beam',(0,0,-10),(3.06,.12,.14),plankdark);bridge.append((o,1.49,side*.59,-.055))
# Lever and cable visible together, genuine world-space lever cap at (-3.1,-.08,.66).
lever_base=cube('Lever metal base',(-3.1,-.08,.07),(.42,.46,.14),iron)
lever_stem=cube('Pivoting lever',(-3.1,-.08,.39),(.095,.095,.60),copper)
lever_tip=cube('Red lever handle',(-3.1,-.08,.66),(.23,.22,.19),danger)
lever_green=cube('Green bridge indicator',(-3.1,-.07,.13),(.19,.19,.07),lineblue);lever_green.hide_render=True
cable=[]
for i in range(9):cable.append(cube('Power cable',(-3.10+i*.18,-.32,.023),(.18,.045,.04),copper))
# 3D fox (authored from cubes), orange body and cream muzzle. Limbs are separate meshes.
foxorange=pixelmat('Fox orange',(.9,.29,.075),.12,.0,.8);foxcream=pixelmat('Fox cream',(.92,.83,.60),.09);foxdark=pixelmat('Fox foot brown',(.235,.085,.045),.16)
fox_parts={};fox_sizes={'body':(.60,.36,.36),'head':(.36,.35,.35),'muzzle':(.19,.22,.15),'ear1':(.12,.10,.19),'ear2':(.12,.10,.19),'eye1':(.045,.045,.065),'eye2':(.045,.045,.065),'tail':(.43,.18,.20),'tip':(.15,.18,.20),'leg0':(.12,.13,.29),'leg1':(.12,.13,.28),'leg2':(.12,.13,.28),'leg3':(.12,.13,.28)}
for k,v in fox_sizes.items():fox_parts[k]=cube('Fox '+k,(0,0,-10),v,foxcream if k in ('muzzle','tip') else black if k.startswith('eye') else foxdark if k.startswith('leg') else foxorange)
gem=cube('Fox small crystal',(2.4,.05,.12),(.16,.16,.18),cyan,rot=(.3,.24,.2))
gemlight=light('Gem actual cyan bounce','POINT',(2.4,-.03,.22),6.5,(.10,.75,1),.24)
# Local soft front-lit rim accents; subtle physically lit flat figure.
hero_warm=light('Amber hero key','AREA',(-4,-3,3),95,(1,.55,.22),3.0);aim(hero_warm,(-3,0,1))
hero_cool=light('Blue hero fill','AREA',(1,-2,3),85,(.20,.62,1),3.1);aim(hero_cool,(-2,0,1))

# Nearby snowball is a soft comedic tag, still voxel-style, not a random cut.
snowball=cube('Falling snow clump',(-2.2,.9,7),(.25,.25,.25),snow[1]);snowball.hide_render=True
# Daytime lighting, clear contacts and real shadows in the open world.
key=light('Mountain sun','SUN',(-4,-6,8),2.35,(1,.83,.62),.12);key.rotation_euler=(.37,-.62,-.38);key.data.angle=.15
rim=light('Cold sky','AREA',(1,4,8),750,(.40,.67,1),7);aim(rim,(0,0,0))
fill=light('Bounce','AREA',(-2,-5,4),380,(.76,.88,1),6);aim(fill,(0,0,1))
impact_light=light('Interactive hit','POINT',(0,0,1),0,(.75,.95,1),.45)
# Blue-white real atmospheric scattering bounded behind the action; distant light shafts.
fogmat=bpy.data.materials.new('Far canyon atmospheric scattering');fogmat.use_nodes=True;fn=fogmat.node_tree.nodes;fn.clear();vol=fn.new('ShaderNodeVolumeScatter');vol.inputs['Color'].default_value=(.70,.82,1,1);vol.inputs['Density'].default_value=.007;vol.inputs['Anisotropy'].default_value=.35;out=fn.new('ShaderNodeOutputMaterial');fogmat.node_tree.links.new(vol.outputs['Volume'],out.inputs['Volume'])
fogbox=cube('Very light atmosphere behind foreground',(0,25,3),(90,39,23),fogmat)
sunshaft=light('Soft upper canyon shaft','SPOT',(-5,10,18),4000,(.65,.84,1),1.8);sunshaft.data.spot_size=math.radians(25);sunshaft.data.spot_blend=.88;aim(sunshaft,(2,18,-2))
# Three world-space snow strata. Foreground flakes use smooth radial alpha, not hard blobs.
snow_far=[cube('Far tiny drifting snow',(R.uniform(-18,18),R.uniform(8,18),R.uniform(.3,12)),(.025,.025,.025),snow[2]) for _ in range(48)]
snow_mid=[cube('Mid crisp drifting snow',(R.uniform(-10,10),R.uniform(-2,5),R.uniform(.3,7)),(.035,.035,.035),snow[2]) for _ in range(46)]
def softmat(name,color,opacity,strength):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();ln=m.node_tree.links
 uv=n.new('ShaderNodeTexCoord');dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,.5,0);ln.new(uv.outputs['UV'],dist.inputs[0])
 ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=0;ramp.color_ramp.elements[0].color=(opacity,opacity,opacity,1);ramp.color_ramp.elements[1].position=.50;ramp.color_ramp.elements[1].color=(0,0,0,1);ramp.color_ramp.interpolation='EASE';ln.new(dist.outputs['Value'],ramp.inputs[0])
 tr=n.new('ShaderNodeBsdfTransparent');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(*color,1);em.inputs[1].default_value=strength;mix=n.new('ShaderNodeMixShader');ln.new(ramp.outputs['Color'],mix.inputs[0]);ln.new(tr.outputs[0],mix.inputs[1]);ln.new(em.outputs[0],mix.inputs[2]);out=n.new('ShaderNodeOutputMaterial');ln.new(mix.outputs[0],out.inputs['Surface']);return m
def softplane(name,loc,scale,material):
 bpy.ops.mesh.primitive_plane_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(material);return o
mote=softmat('Lens bokeh snow',(.73,.88,1),.47,1.3)
snow_near=[softplane('Soft near snow',(R.uniform(-10,10),R.uniform(-8,-4),R.uniform(.1,8)),(.18+R.random()*.19,)*3,mote) for _ in range(24)]
snow_layers=[(snow_far,[tuple(o.location) for o in snow_far],.004,12),(snow_mid,[tuple(o.location) for o in snow_mid],.009,7),(snow_near,[tuple(o.location) for o in snow_near],.022,8)]
# camera moves in genuine 3D using orthographic projection and low-angle shifts.
camd=bpy.data.cameras.new('Cinematic camera');camera=bpy.data.objects.new('Cinematic camera',camd);scene.collection.objects.link(camera);camd.type='ORTHO';camd.lens=45;scene.camera=camera;camd.clip_end=100
# Cool blue-gray depth mist (world-space distance pass, not a foreground wash).
scene.view_layers[0].use_pass_mist=True;scene.world.mist_settings.start=14.0;scene.world.mist_settings.depth=33.0;scene.world.mist_settings.falloff='LINEAR'
scene.use_nodes=True;nt=scene.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');ln=nt.links
# Distance-weighted far defocus, preserving crisp main play plane.
fac=nt.nodes.new('CompositorNodeMath');fac.operation='MULTIPLY';fac.inputs[1].default_value=.85;ln.new(rl.outputs['Mist'],fac.inputs[0])
blur=nt.nodes.new('CompositorNodeBlur');blur.filter_type='GAUSS';blur.size_x=4;blur.size_y=4;ln.new(rl.outputs['Image'],blur.inputs[0])
defocus=nt.nodes.new('CompositorNodeMixRGB');ln.new(fac.outputs[0],defocus.inputs[0]);ln.new(rl.outputs['Image'],defocus.inputs[1]);ln.new(blur.outputs[0],defocus.inputs[2])
blend=nt.nodes.new('CompositorNodeMixRGB');blend.inputs[2].default_value=(.46,.61,.75,1);ln.new(fac.outputs[0],blend.inputs[0]);ln.new(defocus.outputs[0],blend.inputs[1])
glow=nt.nodes.new('CompositorNodeGlare');glow.glare_type='FOG_GLOW';glow.quality='MEDIUM';glow.threshold=1.35;glow.size=8;glow.mix=-.80;ln.new(blend.outputs[0],glow.inputs[0])
ell=nt.nodes.new('CompositorNodeEllipseMask');ell.x=.5;ell.y=.5;ell.width=.92;ell.height=1.02
vblur=nt.nodes.new('CompositorNodeBlur');vblur.filter_type='GAUSS';vblur.size_x=max(20,int(args.width*.15));vblur.size_y=max(20,int(args.height*.15));ln.new(ell.outputs[0],vblur.inputs[0])
inv=nt.nodes.new('CompositorNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1;ln.new(vblur.outputs[0],inv.inputs[1])
vign=nt.nodes.new('CompositorNodeMixRGB');vign.blend_type='MULTIPLY';vign.inputs[2].default_value=(.83,.87,.91,1);ln.new(inv.outputs[0],vign.inputs[0]);ln.new(glow.outputs[0],vign.inputs[1])
comp=nt.nodes.new('CompositorNodeComposite');ln.new(vign.outputs[0],comp.inputs['Image'])
# Flat 2D meshes on XZ planes: local vertices updated each frame.
def poly_obj(name,n,material):
 m=bpy.data.meshes.new(name+' mesh');m.from_pydata([(0,0,0)]*n,[],[list(range(n))]);m.materials.append(material);o=bpy.data.objects.new(name,m);scene.collection.objects.link(o);return o
def setpoly(o,pts,y):
 for v,(x,z) in zip(o.data.vertices,pts):v.co=(x,y,z)
 o.data.update()
def circlepts(x,z,rx,rz,n=48):return [(x+rx*cos(2*pi*i/n),z+rz*sin(2*pi*i/n)) for i in range(n)]
def rectpts(x,z,w,h):return [(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)]
def capsulepts(a,b,w,n=20):
 dx,dz=b[0]-a[0],b[1]-a[1];th=atan2(dz,dx);r=w/2
 return [(a[0]+r*cos(th+pi/2+pi*i/(n-1)),a[1]+r*sin(th+pi/2+pi*i/(n-1))) for i in range(n)]+[(b[0]+r*cos(th-pi/2+pi*i/(n-1)),b[1]+r*sin(th-pi/2+pi*i/(n-1))) for i in range(n)]
class FlatRig:
 def __init__(self):
  self.parts={};self.shape={};self.y=-.68
  for name in ['far_upper_arm','far_forearm','far_thigh','far_shin','near_thigh','near_shin','torso','near_upper_arm','near_forearm']:
   self.parts[name]=(poly_obj(name+' hidden contour',40,outline),poly_obj(name+' seamless solid',40,gold))
  for name,n,m in [('head_o',48,outline),('head',48,gold),('head_high',48,goldhi),('visor_o',4,outline),('visor',4,visor),('glint',4,visglint),('eye1',4,eye),('eye2',4,eye),('scarf_o',6,outline),('scarf',6,scarf),('scarf_tail_o',6,outline),('scarf_tail',6,scarflight),('sword_o',6,outline),('sword',6,swordcyan),('blade_facet',4,swordlight),('grip',4,hammerwood),('cross',4,hammermat),('mallet_o',4,outline),('mallet',4,hammermat),('mallet_facet',4,swordlight),('mouth',4,outline)]:self.shape[name]=poly_obj(name,n,m)
  self.last_tip=None
 def segment(self,k,a,b,width,layer):
  o,i=self.parts[k];o.hide_render=True;setpoly(i,capsulepts(a,b,width+.018),self.y-layer-.008)
 def shape_set(self,k,pts,layer,vis=True):
  o=self.shape[k];o.hide_render=not vis
  if vis:setpoly(o,pts,self.y-layer)
 def pose(self,x,z,y,face,joints,scale_x,scale_z,scarf_vel,weapon,weapon_angle,impact_point=None,emotion='determined'):
  self.y=y;defp=lambda p:(x+face*p[0]*scale_x,z+p[1]*scale_z)
  J={k:defp(v) for k,v in joints.items()};sh=J['shoulder'];hip=J['hip'];head=J['head']
  # At the solid contact frame, inverse kinematic hand placement preserves weapon length.
  hand=J['near_hand'];el=J['near_elbow'];l=.95 if weapon=='sword' else 1.02
  c,s=cos(weapon_angle),sin(weapon_angle)
  if impact_point is not None:
   hand=(impact_point[0]-l*c,impact_point[1]-l*s);dx,dz=hand[0]-sh[0],hand[1]-sh[1];D=max(.001,sqrt(dx*dx+dz*dz));
   if D>.73:hand=(sh[0]+dx*.73/D,sh[1]+dz*.73/D);dx,dz=hand[0]-sh[0],hand[1]-sh[1];D=.73
   ux,uz=dx/D,dz/D;bend=sqrt(max(0,.38**2-(D/2)**2));el=(sh[0]+dx/2-uz*bend,sh[1]+dz/2+ux*bend)
  self.segment('far_upper_arm',sh,J['far_elbow'],.145,.012);self.segment('far_forearm',J['far_elbow'],J['far_hand'],.135,.014)
  for side,layer in [('far',.015),('near',.040)]:
   self.segment(side+'_thigh',hip,J[side+'_knee'],.19,layer);self.segment(side+'_shin',J[side+'_knee'],J[side+'_foot'],.17,layer+.002)
  self.segment('torso',hip,sh,.29,.062);self.segment('near_upper_arm',sh,el,.165,.08);self.segment('near_forearm',el,hand,.155,.082)
  hx,hz=head;r=.325;rx=r*scale_x;rz=r*scale_z;self.shape_set('head_o',circlepts(hx,hz,rx+.025,rz+.025),.085,False);self.shape_set('head',circlepts(hx,hz,rx,rz),.09);self.shape_set('head_high',circlepts(hx-.12*scale_x,hz+.12*scale_z,.085,.026),.096,False)
  self.shape_set('visor_o',rectpts(hx+face*.025,hz+.025,.517*scale_x,.225*scale_z),.097);self.shape_set('visor',rectpts(hx+face*.025,hz+.025,.48*scale_x,.19*scale_z),.102);self.shape_set('glint',rectpts(hx-.10,hz+.094,.16,.024),.108)
  eh=.105 if emotion=='surprise' else .077 if emotion=='determined' else .035;shift=face*.035
  self.shape_set('eye1',rectpts(hx-.105+shift,hz+.02,.066,eh),.114);self.shape_set('eye2',rectpts(hx+.10+shift,hz+.02,.066,eh),.114)
  self.shape_set('mouth',rectpts(hx+face*.035,hz-.14,.088,.045 if emotion=='surprise' else .02),.11)
  sx,sz=sh;sc=[(sx-.20,sz+.08),(sx+.20,sz+.08),(sx+.23,sz-.09),(sx+.04,sz-.15),(sx-.12,sz-.12),(sx-.22,sz-.05)];self.shape_set('scarf_o',sc,.100,False);self.shape_set('scarf',[(sx+(a-sx)*.88,sz+(b-sz)*.82) for a,b in sc],.106)
  tail=face*(-.48-.12*min(1,abs(scarf_vel)));wave=.11*sin(CURRENT_F*.27);pts=[(sx-face*.08,sz+.02),(sx+tail*.56,sz+.07+wave),(sx+tail,sz+.02+wave),(sx+tail*.84,sz-.09+wave),(sx+tail*.55,sz-.11+wave),(sx-face*.08,sz-.08)];self.shape_set('scarf_tail_o',[(sx+(a-sx)*1.04,sz+(b-sz)*1.15) for a,b in pts],.073,False);self.shape_set('scarf_tail',pts,.078)
  # Weapon remains flat in the hero plane; grip follows wrist, blade/hilt are separate shapes.
  nx,nz=-s,c;wp=lambda along,across:(hand[0]+c*along+nx*across,hand[1]+s*along+nz*across)
  blade=[wp(.08,-.11),wp(.77,-.11),wp(l,0),wp(.77,.11),wp(.08,.11),wp(-.015,0)]
  self.shape_set('sword_o',[wp(.04,-.14),wp(.80,-.14),wp(l+.025,0),wp(.80,.14),wp(.04,.14),wp(-.04,0)],.126,weapon=='sword');self.shape_set('sword',blade,.132,weapon=='sword');self.shape_set('blade_facet',[wp(.13,.025),wp(.76,.025),wp(l,0),wp(.73,.09)],.138,weapon=='sword')
  self.shape_set('grip',[wp(-.19,-.055),wp(.14,-.055),wp(.14,.055),wp(-.19,.055)],.14,weapon!='none');self.shape_set('cross',[wp(.12,-.19),wp(.18,-.19),wp(.18,.19),wp(.12,.19)],.145,weapon=='sword')
  if weapon=='hammer':
   self.shape_set('grip',[wp(-.16,-.055),wp(.82,-.055),wp(.82,.055),wp(-.16,.055)],.14)
  self.shape_set('mallet_o',[wp(.66,-.32),wp(1.04,-.32),wp(1.04,.32),wp(.66,.32)],.144,False);self.shape_set('mallet',[wp(.69,-.29),wp(1.02,-.29),wp(1.02,.29),wp(.69,.29)],.149,weapon=='hammer');self.shape_set('mallet_facet',[wp(.71,-.24),wp(.78,-.24),wp(.78,.24),wp(.71,.24)],.153,weapon=='hammer');self.last_tip=wp(l,0)
# 2D articulated poses, identical silhouette, animated by continuous joint interpolation.
BASE={'hip':(0,.73),'shoulder':(0,1.22),'head':(0,1.64),'near_elbow':(.24,1.04),'near_hand':(.45,.92),'far_elbow':(-.22,1.0),'far_hand':(-.2,.80),'near_knee':(.18,.38),'near_foot':(.17,.07),'far_knee':(-.16,.38),'far_foot':(-.16,.07)}
def pose(**k):return {**BASE,**k}
P={
 'ready':pose(),
 'runA':pose(shoulder=(.08,1.18),head=(.12,1.59),near_elbow=(-.20,1.06),near_hand=(-.36,1.15),far_elbow=(.33,1.16),far_hand=(.53,1.31),near_knee=(.40,.42),near_foot=(.50,.07),far_knee=(-.28,.32),far_foot=(-.56,.10)),
 'runB':pose(shoulder=(.08,1.18),head=(.12,1.59),near_elbow=(.27,1.13),near_hand=(.47,1.35),far_elbow=(-.28,1.00),far_hand=(-.48,1.13),near_knee=(-.26,.32),near_foot=(-.5,.11),far_knee=(.37,.41),far_foot=(.55,.07)),
 'jump':pose(hip=(0,.76),shoulder=(.02,1.28),head=(.04,1.72),near_elbow=(.25,1.49),near_hand=(.41,1.65),far_elbow=(-.25,1.39),far_hand=(-.48,1.28),near_knee=(.40,.62),near_foot=(.28,.28),far_knee=(-.32,.51),far_foot=(-.39,.23)),
 'windup':pose(shoulder=(-.07,1.23),head=(-.09,1.65),near_elbow=(-.28,1.43),near_hand=(-.47,1.56),far_elbow=(.21,1.07),far_hand=(.40,.94),near_knee=(.24,.36),near_foot=(.31,.07),far_knee=(-.23,.39),far_foot=(-.34,.07)),
 'strike':pose(shoulder=(.17,1.23),head=(.20,1.63),near_elbow=(.40,1.14),near_hand=(.68,1.03),far_elbow=(-.19,1.15),far_hand=(-.39,1.10),near_knee=(.36,.36),near_foot=(.43,.07),far_knee=(-.26,.41),far_foot=(-.41,.07)),
 'block':pose(shoulder=(-.06,1.16),head=(-.04,1.57),near_elbow=(.17,1.37),near_hand=(.40,1.53),far_elbow=(.18,1.08),far_hand=(.35,1.25)),
 'recoil':pose(hip=(-.03,.58),shoulder=(-.27,.99),head=(-.45,1.35),near_elbow=(-.02,1.27),near_hand=(.16,1.54),far_elbow=(-.52,.99),far_hand=(-.66,.85),near_knee=(.25,.40),near_foot=(.51,.18),far_knee=(-.15,.29),far_foot=(-.32,.10)),
 'slide':pose(hip=(0,.35),shoulder=(.22,.56),head=(.54,.76),near_elbow=(.39,.46),near_hand=(.65,.31),far_elbow=(-.16,.55),far_hand=(-.37,.48),near_knee=(.39,.16),near_foot=(.72,.08),far_knee=(-.32,.19),far_foot=(-.63,.08)),
 'crouch':pose(hip=(0,.49),shoulder=(.10,.97),head=(.13,1.38),near_knee=(.36,.25),near_foot=(.24,.07),far_knee=(-.36,.26),far_foot=(-.23,.07)),
 'cheer':pose(near_elbow=(.25,1.46),near_hand=(.42,1.77),far_elbow=(-.22,1.47),far_hand=(-.43,1.78)),
 'surprise':pose(shoulder=(-.05,1.2),head=(-.10,1.65),near_elbow=(.20,1.42),near_hand=(.42,1.55),far_elbow=(-.23,1.39),far_hand=(-.42,1.52))}
rig=FlatRig()
ROOT_KEYS=[(1,(-3.65,-.0,-.35)),(36,(-3.50,0,-.35)),(45,(-3.3,0,-.35)),(61,(-2.55,0,-1.30)),(78,(-1.90,0,-1.40)),(87,(-1.45,.25,-1.40)),(98,(-.68,1.05,-1.40)),(103,(-.40,.79,-.86)),(112,(.06,.05,.05)),(115,(.10,.0,.05)),(119,(.10,.0,.05)),(133,(.08,-.36,.05)),(139,(-.03,.26,.02)),(147,(-.20,.80,-.76)),(157,(-.55,1.04,-1.40)),(176,(-1.54,.26,-1.40)),(186,(-1.8,0,-1.40)),(195,(-1.97,0,-1.40)),(207,(-2.42,0,-1.20)),(220,(-3.05,0,-.39)),(239,(-3.92,0,-.36)),(251,(-4.05,0,-.30)),(265,(-4.02,0,-.25)),(269,(-4.02,0,-.25)),(290,(-3.94,0,-.34)),(318,(-3.92,0,-.34)),(347,(-3.42,0,-.30)),(377,(-2.9,0,-.26)),(392,(-2.95,0,-.30)),(450,(-2.90,0,-.30))]
POSE_KEYS=[(1,'ready'),(18,'surprise'),(40,'ready'),(46,'runA'),(53,'runB'),(61,'runA'),(68,'runB'),(78,'crouch'),(83,'jump'),(101,'jump'),(115,'crouch'),(119,'crouch'),(128,'recoil'),(133,'crouch'),(139,'jump'),(166,'jump'),(186,'crouch'),(195,'slide'),(205,'ready'),(210,'runA'),(220,'runB'),(230,'runA'),(240,'ready'),(258,'windup'),(261,'windup'),(263,'strike'),(265,'strike'),(269,'strike'),(282,'ready'),(318,'ready'),(333,'runA'),(340,'runB'),(347,'runA'),(357,'runB'),(377,'ready'),(392,'crouch'),(405,'cheer'),(423,'surprise'),(450,'ready')]
def joints(f):
 for (a,pa),(b,pb) in zip(POSE_KEYS,POSE_KEYS[1:]):
  if f<=b:
   u=ease((f-a)/(b-a));return {k:mixp(P[pa][k],P[pb][k],u) for k in BASE}
 return P[POSE_KEYS[-1][1]]
ANGLE_KEYS=[(1,.9),(245,1.2),(258,2.5),(261,2.3),(263,.8),(265,-.55),(269,-.55),(281,.2),(335,.2),(377,.55),(405,1.4),(430,.5),(450,.3)]
particles=[cube('Ice debris',(0,0,-20),(.09,.09,.09),icebright if i%2 else snow[i%3]) for i in range(32)]
trail=[poly_obj('Hammer curved smear '+str(i),4,smearmat) for i in range(6)]
land_dust=[cube('Landing snow powder',(0,0,-20),(.08,.08,.08),snow[j%3]) for j in range(22)]
white_sparks=[cube('Crisp white lever spark',(0,0,-20),(.06,.06,.10),white) for j in range(12)]

shadow=softplane('Soft radial hero foot contact shadow',(0,-.35,.012),(.72,.29,1),softmat('Soft floor contact shadow',(.014,.026,.04),.25,.5))
bridge_dust=[cube('Bridge impact snow puff',(0,0,-20),(.08,.08,.08),snow[j%3]) for j in range(20)]
camera_log=[];contact_log=[];IMPACTS={e['frame']:e for e in SPEC['impacts']}
def freeze(f):
 for k,e in IMPACTS.items():
  if 0<=f-k<e['hitstop']:return k,e
 return f,None

def drawfox(x,y,z,face,f,carry=False):
 # Face left during bridge crossing; body and tail match that world direction.
 pos=lambda a,b,c:(x+face*a,y+b,z+c)
 centers={'body':pos(0,0,.33),'head':pos(.38,0,.47),'muzzle':pos(.57,0,.39),'ear1':pos(.28,-.10,.69),'ear2':pos(.28,.10,.69),'eye1':pos(.44,-.185,.50),'eye2':pos(.44,.185,.50),'tail':pos(-.48,0,.47),'tip':pos(-.69,0,.53)}
 for j,k in enumerate(['leg0','leg1','leg2','leg3']):
  df=.065*sin(f*.33+j*pi/2)*clamp((399-f)/13) if 330<=f<399 else 0;centers[k]=pos((.17 if j<2 else -.18)+df,(-.105 if j%2==0 else .105),.13+abs(df)*.4)
 for k,o in fox_parts.items():o.location=centers[k];o.rotation_euler=(0,face*.18*sin(f*.18),0) if k in ('tail','tip') else (0,0,0)
 if carry:gem.location=pos(.66,0,.39)
 else:gem.location=(2.4,.05,.12)
 gemlight.location=gem.location+Vector((0,-.13,.08));gemlight.data.energy=4.6 if carry else 3.0

def motion(f):
 global CURRENT_F
 tf,impact=freeze(f);CURRENT_F=tf;x,z,y=sample(ROOT_KEYS,tf);prev=sample(ROOT_KEYS,max(1,tf-1));vel=(x-prev[0])*FPS
 # Actual changing camera yaw and height, not left/right cropped static artwork.
 shot=next(s for s in SPEC['shots'] if s['frames'][0]<=f<=s['frames'][1]);a,b=shot['frames'];q=ease((f-a)/max(1,b-a));cx=lerp(*shot['center'],q);zlook=lerp(*shot['look_z'],q);theta=lerp(*shot['azimuth'],q);h=lerp(*shot['height'],q);ortho=lerp(*shot['ortho'],q)
 recent=next(((k,e) for k,e in IMPACTS.items() if 0<=f-k<32),None);shake=0
 if recent:
  k,e=recent;shake=.10*e['strength']*math.exp(-(f-k)/5)*sin((f-k)*2.5);cx+=shake;zlook+=shake*.35
 if f<=45:
  cx+=.06*sin((f-1)*pi/44);zlook+=.07*sin((f-1)*pi/44)
 if 329<=f<=336:
  d=f-329;delta=.065*math.exp(-d/3)*sin(d*2.1);cx+=delta;zlook+=delta*.6
 camera.location=(cx+12*sin(theta),-12*cos(theta),zlook+h);aim(camera,(cx,0,zlook));camd.ortho_scale=ortho
 # Mirror the hero's pose only, and billboard the native flat geometry to camera yaw.
 face=-1 if 136<=tf<=180 or 199<=tf<=245 else 1;weapon='hammer' if tf>=247 else 'none';angle=sample(ANGLE_KEYS,tf)
 target=None
 if impact and impact['target']=='bridge_lever':
  tx,ty,tz=impact['point'];y=ty-(tx-x)*math.tan(theta);u=cos(theta)*(tx-x)+sin(theta)*(ty-y);target=(x+u,tz)
 sx=sz=1.
 for k in (115,195):
  v=1-abs(tf-k)/4
  if v>0:sx=1+.2*v;sz=1-.17*v
 v=1-abs(tf-186)/6
 if v>0:sx=1+.26*v;sz=1-.25*v
 for k in (83,139):
  v=1-abs(tf-k)/4
  if v>0:sx=1-.12*v;sz=1+.16*v
 emotion='surprise' if 1<=tf<=36 or 119<=tf<=194 or 414<=tf<=433 else 'joy' if tf>=392 else 'determined'
 j=joints(tf)
 # The ice block gives way: quickly alternating limb arcs, clear vertical stretch.
 if 116<=tf<=143:
  u=(tf-116)/27;blend_fall=sin(pi*clamp(u));phase=(tf-116)*.73
  sx*=1-.10*blend_fall;sz*=1+.19*blend_fall
  for name,dx,dz in [('near_elbow',.13,.16),('near_hand',.20,.27),('far_elbow',-.13,.16),('far_hand',-.20,.27),('near_knee',.14,-.09),('near_foot',.20,-.14),('far_knee',-.14,-.09),('far_foot',-.20,-.14)]:
   a,b=j[name];ph=phase+(pi if name.startswith('far') else 0);j[name]=(a+dx*blend_fall*sin(ph),b+dz*blend_fall*cos(ph))
 hero_stretch=sz;rig.pose(x,z,y,face,j,sx,sz,vel,weapon,angle,target,emotion)
 # Rotate in the physical XY plane but preserve the exact 2D silhouette. Same rotation
 # applies to every joint, visor, scarf and weapon. Thus camera angle can change freely.
 objs=[o for pair in rig.parts.values() for o in pair]+list(rig.shape.values());ct=cos(theta);st=sin(theta)
 for o in objs:
  if o.hide_render:continue
  for v in o.data.vertices:
   vx,vy,vz=v.co;dx=vx-x;dy=vy-y;v.co=(x+ct*dx-st*dy,y+st*dx+ct*dy,vz)
  o.data.update()
 # Upright bridge: conservative envelope includes planks, beams and pivot margin.
 # A real planned depth lane handles passage; final guard enforces zero overlap even during animated poses.
 body=[o for pair in rig.parts.values() for o in pair if not o.hide_render]+[o for o in rig.shape.values() if not o.hide_render]
 def bounds():
  v=[tuple(vertex.co) for obj in body for vertex in obj.data.vertices];return [(min(q[k] for q in v),max(q[k] for q in v)) for k in range(3)]
 doorx=(-1.70,-1.31);doory=(-.70,.80);doorz=(-.10,3.22);bb=bounds();corr=0.0
 def overlap(one,two):return one[0]<two[1] and one[1]>two[0]
 if tf<278 and overlap(bb[0],doorx) and overlap(bb[2],doorz) and overlap(bb[1],doory):
  corr=-.78-bb[1][1]
  for o in body:
   for v in o.data.vertices:v.co.y+=corr
   o.data.update()
  y+=corr;bb=bounds()
 collision=bool(tf<278 and overlap(bb[0],doorx) and overlap(bb[1],doory) and overlap(bb[2],doorz))
 if collision:raise ValueError('Upright bridge collision at frame '+str(f))
 if target and f==impact['frame']:

  tipx,tipz=rig.last_tip;tip=(x+ct*(tipx-x),y+st*(tipx-x),tipz);err=math.dist(tip,impact['point']);contact_log.append({'frame':f,'target':'bridge_lever','blade_tip_error_world':round(err,4)})
 for o in trail:o.hide_render=True
 if 263<=tf<265:
  for j,o in enumerate(trail):
   tx,tz=rig.last_tip;cx0=x+.16;cz0=z+1.19;rad=math.hypot(tx-cx0,tz-cz0);ang0=atan2(tz-cz0,tx-cx0);a0=ang0+j*.20;a1=a0+.20;outer=rad+.05;inner=max(.02,rad-.065);setpoly(o,[(cx0+outer*cos(a0),cz0+outer*sin(a0)),(cx0+outer*cos(a1),cz0+outer*sin(a1)),(cx0+inner*cos(a1),cz0+inner*sin(a1)),(cx0+inner*cos(a0),cz0+inner*sin(a0))],y-.20);o.hide_render=False
 # True collapsing ice platform and falling cubic debris; no fake vanish before impact.
 fall=clamp((tf-119)/31);zz=-.30-5.8*fall*fall;step.location.z=zz;step_cap.location.z=zz+.322;step.rotation_euler.y=fall*.5;step_cap.rotation_euler.y=fall*.5;step.hide_render=step_cap.hide_render=tf>150
 # Hinge is real 3D rigid transform. Lever pivots at its base, cable visibly changes state.
 lq=ease(clamp((tf-265)/16));lv=-.85*lq;lever_stem.rotation_euler.y=lv;lever_stem.location=(-3.1+.30*sin(lv),-.08,.09+.30*cos(lv));lever_tip.location=(-3.1+.59*sin(lv),-.08,.09+.59*cos(lv));lever_tip.hide_render=tf>=281;lever_green.hide_render=tf<281
 for o in cable:o.hide_render=False;o.data=meshes[(lineblue if tf>=281 else copper).name] if (lineblue if tf>=281 else copper).name in meshes else o.data
 # Change individual object material by using prebuilt mesh (power indicator cable).
 if lineblue.name not in meshes:
  m=template.copy();m.materials.clear();m.materials.append(lineblue);meshes[lineblue.name]=m
 for o in cable:o.data=meshes[lineblue.name if tf>=281 else copper.name]
 ang=-pi/2*(1-ease(clamp((tf-278)/51)))
 for o,d,dy,dz in bridge:
  o.location=(hinge_x+d*cos(ang)+dz*sin(ang),hinge_y+dy,hinge_z-d*sin(ang)+dz*cos(ang));o.rotation_euler.y=ang
 # Fox follows the wood surface only after the bridge is fully horizontal.
 fx=sample([(1,3.15),(40,3.24),(100,3.10),(200,3.13),(329,3.02),(344,2.2),(367,.35),(385,-1.20),(399,-1.75),(450,-1.75)],tf,True)
 fz=.10 if 338<=tf<=385 else .03;fz+=.045*abs(sin(tf*.36))*clamp((399-tf)/13) if 330<=tf<399 else 0
 drawfox(fx,.19,fz,-1,tf,carry=tf>=330)
 # Conservative per-part fox/hero mesh envelope check through the reunion, not just a root gap.
 fox_collision=False
 if tf>=330:
  for kf in ('body','head','muzzle','leg0','leg1','leg2','leg3'):
   o=fox_parts[kf];fb=[(o.location[j]-o.scale[j]/2-.006,o.location[j]+o.scale[j]/2+.006) for j in range(3)]
   for hobj in body:
    if hobj.name in ('mallet','mallet_o','mallet_facet','grip','sword','sword_o','blade_facet','cross'):continue
    hb=[(min(v.co[j] for v in hobj.data.vertices),max(v.co[j] for v in hobj.data.vertices)) for j in range(3)]
    if all(overlap(hb[j],fb[j]) for j in range(3)):fox_collision=True
 if fox_collision:raise ValueError('Fox/hero body collision at frame '+str(f))
 # Direct contact shadow, hidden in the open canyon except on the real step and bridge.
 shadow.hide_render=not(x< -1.51 or x>1.51 or (108<=tf<=119) or (tf>=330 and -1.5<x<1.5));shadow.location=(x,y,.018);shadow.scale=(.72+min(.12,abs(z)*.08),.30,1);shadow.hide_render=shadow.hide_render or (abs(x+3.1)<.55 and abs(y+.08)<.5)
 # A tiny harmless snow clump drops after the reunion.
 snowball.hide_render=tf<412
 if 412<=tf<=450:
  k=clamp((tf-412)/14);snowball.location=(-1.85,.55,max(.16,2.8-3.0*k*k)+.18*abs(sin((tf-426)*.40))*math.exp(-max(0,tf-426)/10) if tf>=426 else max(.16,2.8-3*k*k));snowball.rotation_euler=(tf*.1,tf*.06,0)
 # Fine drifting snow in world space gives foreground and background parallax.
 for layer,(flakes,base,rate,span) in enumerate(snow_layers):
  for j,o in enumerate(flakes):
   xx,yy,zz=base[j];o.location=(xx+(.15+.22*layer)*sin(f*.022+j),yy,((zz-f*rate)%span)+.24)
   if layer==2:o.rotation_euler=(camera.location-o.location).to_track_quat('Z','Y').to_euler()
 for o in bridge_dust:o.hide_render=True
 if 329<=f<=350:
  dt=(f-329)/FPS
  for j,o in enumerate(bridge_dust):
   th=j*2.399;v=.45+.13*(j%5);o.location=(1.48+cos(th)*v*dt,.05+sin(th)*v*dt,.06+max(0,.68*dt-1.4*dt*dt));a=max(.012,.085*(1-dt/.8));o.scale=(a,a,a);o.hide_render=False
 for o in particles:o.hide_render=True
 if recent:
  k,e=recent;px,py,pz=e['point'];dt=(f-k)/FPS
  for j,o in enumerate(particles):
   if j>= (32 if k==115 else 13):continue
   th=j*2.399;v=.6+(j%6)*.19;o.location=(px+sin(th)*v*dt,py+cos(th)*v*dt*.76,pz+.9*dt-2.6*dt*dt);size=max(.01,(.07+.025*(j%4))*(1-dt));o.scale=(size,size,size);o.rotation_euler=(dt*5+j,dt*3+j,dt*4);o.hide_render=False
 for o in land_dust:o.hide_render=True
 if 186<=f<=205:
  dt=(f-186)/FPS;lx,lz,ly=sample(ROOT_KEYS,186)
  for j,o in enumerate(land_dust):
   th=j*2.399;v=.40+(j%6)*.10;o.location=(lx+cos(th)*v*dt,ly+sin(th)*v*dt*.75,max(.04,.03+(.68+(j%4)*.09)*dt-1.5*dt*dt));sz=max(.012,(.055+.014*(j%5))*(1-dt/.75));o.scale=(sz,sz,sz);o.hide_render=False
 for o in white_sparks:o.hide_render=True
 if 265<=f<=269:
  dt=(f-265)/FPS;px,py,pz=IMPACTS[265]['point']
  for j,o in enumerate(white_sparks):
   th=j*2.399;r=.09+(1.25+j%3*.4)*dt;o.location=(px+cos(th)*r,py-.15+(j%3)*.035,pz+sin(th)*r);sz=.067 if f==265 else .032*(1-dt*2);o.scale=(sz,sz,sz*1.3);o.rotation_euler.y=th;o.hide_render=False
 impact_light.data.energy=0
 if recent:
  k,e=recent;impact_light.location=e['point'];impact_light.data.energy=(330 if f==k else 70)*math.exp(-(f-k)/4)
 camera_log.append({'frame':f,'center':round(cx,4),'ortho':round(ortho,4),'azimuth':round(theta,4),'shot':shot['mode'],'hitstop':bool(impact),'flash':f in IMPACTS,'bridge_angle_deg':round(math.degrees(ang),2),'fox_x':round(fx,3),'hero_x':round(x,3),'hero_y':round(y,3),'fox_gap':round(fx-x,3),'upright_bridge_overlap':collision,'fox_body_overlap':fox_collision,'collision_guard_shift':round(corr,4),'hero_outline_visible':sum(not o.hide_render for o,_ in rig.parts.values())+int(not rig.shape['head_o'].hide_render),'fall_stretch':round(hero_stretch,3),'landing_dust':186<=f<=205,'lever_white_flash':f==265,'hammer_outline_visible':not rig.shape['mallet_o'].hide_render,'snow_layers':len(snow_layers),'gem_light_energy':gemlight.data.energy,'bridge_dust':329<=f<=350})
CURRENT_F=1
# Export audio sheet before rendering. Actual impact timestamps derive from same frame as physics.
def audio_sheet():
 ev=[]
 def add(f,name,material,strength=.65,dur=None,actor='hero'):
  if 1<=f<=450:
   a={'time':round((f-1)/FPS,4),'name':name,'actor':actor,'material':material,'strength':strength,'pan':0}
   if dur:a['duration']=dur
   ev.append(a)
 for f in (47,54,62,70,78,204,211,220,228,236,335,343,352,360):add(f,'step','snow',.42)
 for f in (84,136):add(f,'jump','snow',.60)
 for f in (115,186):add(f,'land','snow',.8)
 add(117,'stone_hit','stone',.67);add(121,'branch_snap','wood',.35);add(128,'slide','ice',.52,.45);add(186,'slide','snow',.65,.41)
 add(261,'dodge','air',.42);add(265,'wood_hit','wood',.71,.20);add(265,'stone_hit','stone',.48,.17);add(329,'wood_hit','wood',.52,.18)
 for f in (334,344,354,364,374,384,394):add(f,'step','wood',.33,actor='fox')
 add(424,'land','snow',.34);add(437,'step','snow',.25,actor='fox');ev.sort(key=lambda a:a['time']);return {'duration_seconds':15,'sound_cues':ev,'no_voice':True,'original_chord_cue':{'frame':330,'seconds':(330-1)/FPS,'duration':4.0,'description':'original soft piano and string-like emotional swell during crossing'},'removed_creak_events':['gear','door_creak'],'silence_drops_seconds':SPEC['audio']['silence_drops_seconds'],'impacts':[{'time':(f-1)/FPS,'target':e['target']} for f,e in IMPACTS.items()]}
sheet=audio_sheet();(OUT/'Audio-Sheet.json').write_text(json.dumps(sheet,indent=2))
if args.validate_only:
 for f in range(args.start,args.end+1):motion(f)
elif args.preview:
 for f in (1,45,128,186,265,329,365,405):
  scene.frame_set(f);motion(f);scene.render.filepath=str(OUT/f'preview_{f:04}.png');bpy.ops.render.render(write_still=True)
elif not args.assemble_only and not args.audio_only:
 for f in range(args.start,args.end+1):
  scene.frame_set(f);motion(f);scene.render.filepath=str(FOLDER/f'frame_{f:04}.png');bpy.ops.render.render(write_still=True)
  if f%30==0:print('ASP_FRAME',f,flush=True)
if not args.assemble_only and not args.audio_only:(OUT/'Motion-QA.json').write_text(json.dumps({'frames_rendered':len(camera_log),'planned_frames':FR,'camera':camera_log,'weapon_contacts':contact_log,'impact_freeze_frames':sum(a['hitstop'] for a in camera_log),'flash_frames':sum(a['flash'] for a in camera_log),'render_engine':scene.render.engine,'resolution':[args.width,args.height]},indent=2))
if args.preview or args.frames_only or args.validate_only:sys.exit(0)
if not args.assemble_only and not args.audio_only and (args.start!=1 or args.end!=FR):raise ValueError('MP4 export needs full 450 frames; use --frames-only for chunk')
# Audio: existing verified CC0 real Foley. No music source fetch, no voices.
V7=args.v7_dir
if not V7.is_dir():V7=ROOT.parent/'v7-engine'/'public'
if not V7.is_dir():raise FileNotFoundError('Missing verified Foley library: scripts/v7')
sys.path.insert(0,str(V7))
import numpy as np
from v7_foley import mix,save_wave,measure,eq,amp,rms,peak,fade,RATE
from score_v7 import score
# Existing established original procedural music workflow; no externally fetched music.
scoreplan={'scenes':[{'seconds':b['range'][1]-b['range'][0],'actions':[{'emotion':'fear' if b['name']=='backfire' else 'joy','verb':'attack' if b['name']!='payoff_tag' else 'idle'}]} for b in SPEC['beats']]}
score(scoreplan,OUT/'score.wav')
def readw(path):
 with wave.open(str(path),'rb') as w:return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(np.float32)/32768
bg=readw(OUT/'score.wav');n=len(bg)
for a,b in SPEC['audio']['silence_drops_seconds']:
 a=round(a*RATE);b=round(b*RATE);m=round(.04*RATE);bg[a-m:a]*=np.linspace(1,0,m)[:,None];bg[a:b]=0;bg[b:b+m]*=np.linspace(0,1,m)[:,None]
save_wave(OUT/'score.wav',bg)
report=mix(sheet['sound_cues'],15,OUT/'foley.wav',OUT/'Foley-QA.json',music=OUT/'score.wav',strict=True)
assert all(l['mode']!='voice' for e in report['events'] for l in e['layers'])
x=readw(OUT/'foley.wav');rng=np.random.default_rng(72);amb=eq(rng.normal(0,1,len(x)),85,490);amod=.80+.12*np.sin(2*pi*.21*np.arange(len(x))/RATE);amb=fade(amb*amod*amp(-35)/max(rms(amb),1e-8),.28,.28);x+=amb[:,None]*.72
for e in SPEC['impacts']:
 t=np.arange(round(.18*RATE))/RATE;k=round((e['frame']-1)/FPS*RATE);th=np.sin(2*pi*65*t)*np.exp(-t*24)*np.minimum(t/.008,1)*amp(-27);x[k:k+len(th)]+=th[:,None]
# Original quiet piano and bowed-string-like harmonic swell, timed to safe bridge crossing.
# No recognizable melody or reference soundtrack.
start=round((330-1)/FPS*RATE);N=min(round(4.0*RATE),len(x)-start);tt=np.arange(N)/RATE;warm=np.zeros(N);strings=np.zeros(N)
for f0,w in [(261.6256,.38),(329.6276,.31),(392.0,.31)]:
 warm+=w*(np.sin(2*pi*f0*tt)+.11*np.sin(2*pi*2*f0*tt)+.035*np.sin(2*pi*3*f0*tt))*np.exp(-tt*1.8)*np.minimum(tt/.028,1)
 strings+=w*(np.sin(2*pi*f0*tt+.10*np.sin(2*pi*4.7*tt))+.16*np.sin(2*pi*(f0*1.002)*tt)+.065*np.sin(4*pi*f0*tt))
env=np.sin(pi*np.clip(tt/(N/RATE),0,1))**1.25
warm=fade(warm,.025,.4);strings*=env
warm*=amp(-27)/max(peak(warm),1e-8);strings*=amp(-32)/max(peak(strings),1e-8);x[start:start+N]+=(warm+strings)[:,None]
x*=min(1,amp(-4)/max(peak(x),1e-8));save_wave(OUT/'mix.wav',x)
if args.audio_only:print('ASP_AUDIO_OK',len(sheet['sound_cues']));sys.exit(0)
subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number','1','-i',str(FOLDER/'frame_%04d.png'),'-i',str(OUT/'mix.wav'),'-frames:v',str(FR),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','144k','-movflags','+faststart',str(OUT/'video.mp4')],check=True)
subprocess.run(['ffmpeg','-v','error','-i',str(OUT/'video.mp4'),'-f','null','-'],check=True)
ff=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUT/'video.mp4')],text=True));v=next(s for s in ff['streams'] if s['codec_type']=='video');assert int(v['nb_frames'])==450 and abs(float(ff['format']['duration'])-15)<.1
ff['audio_measure']=measure(OUT/'mix.wav');ff['no_voice']=True;ff['audio_cues']=len(sheet['sound_cues']);ff['human_review']='Frame and decode checks only; audience and listening not mechanically proven.';(OUT/'QA.json').write_text(json.dumps(ff,indent=2));print('ASP_HYBRID_DONE',OUT/'video.mp4',flush=True)

