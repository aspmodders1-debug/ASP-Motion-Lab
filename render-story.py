"""ASP Motion Lab 30-second hybrid story, Blender headless. Native flat 2D hero + 3D world.
Usage: blender --background --factory-startup --python render.py -- --output output
Optional --preview --engine CYCLES --width 540 --height 960 --samples 8.
All assets created procedurally; recorded CC0 action Foley is reused from scripts/v7.
"""
import bpy, math, random, json, os, sys, argparse, subprocess, wave
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt,atan2
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,default=ROOT/'story-spec.json');p.add_argument('--output',type=Path,default=Path('output'));p.add_argument('--engine',default='EEVEE',choices=['EEVEE','CYCLES']);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960);p.add_argument('--samples',type=int,default=8);p.add_argument('--preview',action='store_true');p.add_argument('--validate-only',action='store_true');p.add_argument('--denoise',action='store_true');p.add_argument('--assemble-only',action='store_true');p.add_argument('--audio-only',action='store_true');p.add_argument('--frames-only',action='store_true');p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=900);p.add_argument('--v7-dir',type=Path,default=ROOT/'scripts'/'v7');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
SPEC=json.loads(args.spec.read_text());FPS=SPEC['fps'];FR=int(FPS*SPEC['duration_seconds']);OUT=args.output.resolve();OUT.mkdir(parents=True,exist_ok=True);FOLDER=OUT/'frames';FOLDER.mkdir(exist_ok=True)
assert SPEC['wordless'] and FPS==30 and FR==900 and len(SPEC['beats'])==5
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
# One continuous real 3D geography, not per-shot pasted backgrounds.
# From cold snowy cliff, into a dark lower ravine, to grassy far bank.
grass=[pixelmat('Meadow pixel grass '+str(i),c,.21) for i,c in enumerate([(.20,.49,.18),(.25,.58,.20),(.13,.39,.16)])]
for xx in range(-9,-1):
 for yy in range(-2,4):
  cube('Snow walk',(xx,yy,-.12),(.995,.995,.24),R.choice(snow));cube('Snow bank soil',(xx,yy,-.74),(.995,.995,1.0),R.choice(soil))
  if yy in (-2,3) or xx==-2:
   for j in range(3):cube('Left cliff face',(xx,yy,-1.72-j*.96),(.985,.985,.95),R.choice(rock))
# Right bank x=2.5+, greener region forms genuine contrasting exit.
for xx in range(3,11):
 for yy in range(-2,4):
  cube('Bright grass path',(xx,yy,-.12),(.995,.995,.24),R.choice(grass));cube('Grass bank earth',(xx,yy,-.74),(.995,.995,1.0),R.choice(soil))
  if yy in (-2,3) or xx==3:
   for j in range(3):cube('Right ravine cliff',(xx,yy,-1.72-j*.96),(.985,.985,.95),R.choice(rock))
# Narrow lower shelf, the story continues here after rope snaps. Real steps toward right bank.
for xx in range(-2,3):
 for yy in range(-1,3):
  cube('Dark ravine walking plane',(xx,yy,-2.48),(.995,.995,.25),rock[(xx+yy)%5]);cube('Deep lower shelf',(xx,yy,-3.1),(.995,.995,1.0),R.choice(rock))
# Rugged background layered cliff blocks, river far below, broad open sky through pass.
cube('Deep water',(0,3,-5.4),(35,25,.25),water)
for layer,y,scale,matset in [(0,8,1.25,rock),(1,14,1.9,distant),(2,24,2.7,distant)]:
 for ix in range(-11,12):
  h=max(2,int(5+3*sin(ix*.53+layer)+2*sin(ix*.97+layer*1.3)+R.uniform(-1,2)))
  if abs(ix)<3:h=max(2,h-3-layer)
  z0=-2.5-layer*.3
  for j in range(0,h,2):cube('Depth mountain',(ix*scale+R.choice([-.12,0,.15])*scale,y+R.uniform(-.3,.3)*scale,z0+(j+.95)*scale),(scale*.95,scale*1.24,scale*1.9),R.choice(matset))
  cube('Mountain crown',(ix*scale,y,z0+h*scale),(scale*.96,scale*1.3,scale*.24),snow[layer%3] if layer==0 else distant[-1])
for xx,yy,h,green_world in [(-6,2,2,False),(-4,3,2.3,False),(4,3,2.4,True),(7,2,2.6,True),(-8,4,2.8,False),(8,5,2.5,True)]:
 cube('Trunk',(xx,yy,h*.45),(.25,.25,h*.9),plankdark)
 for j,t in enumerate((.4,.62,.82)):
  w=1.12-j*.28;cube('Conifer canopy',(xx,yy,h*t),(w,w,.54),pine if j%2==0 else pine2)
  if not green_world:cube('Snow pine cap',(xx,yy,h*t+.29),(w*.97,w*.97,.07),snow[j%3])
for i in range(24):
 xx=R.choice([R.uniform(-7.4,-1.6),R.uniform(2.7,8.3)]);yy=R.choice([-1.7,2.3]);w=R.uniform(.10,.27);cube('Little landscape voxel detail',(xx,yy,w*.45),(w,w,w*.89),icebright if xx<0 else R.choice(grass),rot=(0,.05,0))
# Two real interactable props; all central action geographically consistent.
slab=cube('Fragile stepping slab',(.10,.02,-.31),(.95,.95,.62),ice);slabcap=cube('Frost on slab',(.10,.02,.025),(.95,.95,.05),snow[0])
crate=cube('Large timber rescue crate',(1.20,1.10,-1.75),(1.23,1.30,1.20),plank)
cratebands=[cube('Crate reinforcement',(1.2,1.10,-1.4),(.07,1.35,.10),iron) for _ in range(4)]
# Shared real rope rendered as connected 3D segments; no hidden teleporting contact.
rope_mat=mat('Rope fibers',(.58,.32,.105),0,.98);rope=[cube('Rope segment',(0,0,-20),(.047,.047,.1),rope_mat) for _ in range(18)]
# Crystal and playful tiny slime, native 3D.
crystal=cube('Shared crystal',(4.0,.05,.15),(.25,.25,.28),cyan,rot=(.3,.25,.2))
key=light('Mountain sun','SUN',(-4,-6,8),2.35,(1,.83,.62),.12);key.rotation_euler=(.37,-.62,-.38);key.data.angle=.15
rim=light('Cold sky','AREA',(1,4,8),750,(.40,.67,1),7);aim(rim,(0,0,0));fill=light('Bounce','AREA',(-2,-5,4),380,(.76,.88,1),6);aim(fill,(0,0,1));impact_light=light('Impact light','POINT',(0,0,1),0,(.85,.95,1),.45)
# Add depth fog accents without a noisy full-volume render.
snowflakes=[cube('Snow mote',(R.uniform(-9,1),R.uniform(-2,6),R.uniform(-2,7)),(.033,.033,.033),snow[2]) for _ in range(38)];flake_base=[tuple(o.location) for o in snowflakes]
# camera moves in genuine 3D using orthographic projection and low-angle shifts.
camd=bpy.data.cameras.new('Cinematic camera');camera=bpy.data.objects.new('Cinematic camera',camd);scene.collection.objects.link(camera);camd.type='ORTHO';camd.lens=45;scene.camera=camera;camd.clip_end=100
# Flat 2D meshes on XZ planes: local vertices updated each frame.
def poly_obj(name,n,material):
 m=bpy.data.meshes.new(name+' mesh');m.from_pydata([(0,0,0)]*n,[],[list(range(n))]);m.materials.append(material);o=bpy.data.objects.new(name,m);scene.collection.objects.link(o);return o
def setpoly(o,pts,y):
 for v,(x,z) in zip(o.data.vertices,pts):v.co=(x,y,z)
 o.data.update()
def circlepts(x,z,rx,rz,n=28):return [(x+rx*cos(2*pi*i/n),z+rz*sin(2*pi*i/n)) for i in range(n)]
def rectpts(x,z,w,h):return [(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)]
def capsulepts(a,b,w,n=10):
 dx,dz=b[0]-a[0],b[1]-a[1];th=atan2(dz,dx);r=w/2
 return [(a[0]+r*cos(th+pi/2+pi*i/(n-1)),a[1]+r*sin(th+pi/2+pi*i/(n-1))) for i in range(n)]+[(b[0]+r*cos(th-pi/2+pi*i/(n-1)),b[1]+r*sin(th-pi/2+pi*i/(n-1))) for i in range(n)]
class FlatRig:
 def __init__(self):
  self.parts={};self.shape={};self.y=-.68
  for name in ['far_upper_arm','far_forearm','far_thigh','far_shin','near_thigh','near_shin','torso','near_upper_arm','near_forearm']:
   self.parts[name]=(poly_obj(name+' outline',20,outline),poly_obj(name+' flat fill',20,goldshade if name.startswith('far') else gold))
  for name,n,m in [('head_o',28,outline),('head',28,gold),('head_high',28,goldhi),('visor_o',4,outline),('visor',4,visor),('glint',4,visglint),('eye1',4,eye),('eye2',4,eye),('scarf_o',6,outline),('scarf',6,scarf),('scarf_tail_o',6,outline),('scarf_tail',6,scarflight),('sword_o',6,outline),('sword',6,swordcyan),('blade_facet',4,swordlight),('grip',4,hammerwood),('cross',4,hammermat),('mallet_o',4,outline),('mallet',4,hammermat),('mallet_facet',4,swordlight),('mouth',4,outline)]:self.shape[name]=poly_obj(name,n,m)
  self.last_tip=None
 def segment(self,k,a,b,width,layer):
  o,i=self.parts[k];setpoly(o,capsulepts(a,b,width+.045),self.y-layer);setpoly(i,capsulepts(a,b,width),self.y-layer-.008)
 def shape_set(self,k,pts,layer,vis=True):
  o=self.shape[k];o.hide_render=not vis
  if vis:setpoly(o,pts,self.y-layer)
 def pose(self,x,z,y,face,joints,scale_x,scale_z,scarf_vel,weapon,weapon_angle,impact_point=None,emotion='determined',hand_target=None,far_target=None,foot_targets=None):
  self.y=y;defp=lambda p:(x+face*p[0]*scale_x,z+p[1]*scale_z)
  J={k:defp(v) for k,v in joints.items()};sh=J['shoulder'];hip=J['hip'];head=J['head']
  def ik2(start,target,L=.39,side=1):
   dx,dz=target[0]-start[0],target[1]-start[1];d=max(.0001,math.hypot(dx,dz));d0=min(d,2*L-.003);ux,uz=dx/d,dz/d;end=(start[0]+ux*d0,start[1]+uz*d0);bend=math.sqrt(max(0,L*L-d0*d0/4));joint=(start[0]+ux*d0/2-side*uz*bend,start[1]+uz*d0/2+side*ux*bend);return joint,end
  if foot_targets:
   for side,target in foot_targets.items():J[side+'_knee'],J[side+'_foot']=ik2(hip,target,.405,face)
  if far_target is not None:J['far_elbow'],J['far_hand']=ik2(sh,far_target,.39,-face)

  # At the solid contact frame, inverse kinematic hand placement preserves weapon length.
  hand=J['near_hand'];el=J['near_elbow'];l=.95 if weapon=='sword' else 1.02
  if hand_target is not None:el,hand=ik2(sh,hand_target,.39,face)
  self.last_hand=hand;self.last_far=J['far_hand']
  c,s=cos(weapon_angle),sin(weapon_angle)
  if impact_point is not None:
   hand=(impact_point[0]-l*c,impact_point[1]-l*s);dx,dz=hand[0]-sh[0],hand[1]-sh[1];D=max(.001,sqrt(dx*dx+dz*dz));
   if D>.73:hand=(sh[0]+dx*.73/D,sh[1]+dz*.73/D);dx,dz=hand[0]-sh[0],hand[1]-sh[1];D=.73
   ux,uz=dx/D,dz/D;bend=sqrt(max(0,.38**2-(D/2)**2));el=(sh[0]+dx/2-uz*bend,sh[1]+dz/2+ux*bend)
  self.segment('far_upper_arm',sh,J['far_elbow'],.145,.012);self.segment('far_forearm',J['far_elbow'],J['far_hand'],.135,.014)
  for side,layer in [('far',.015),('near',.040)]:
   self.segment(side+'_thigh',hip,J[side+'_knee'],.19,layer);self.segment(side+'_shin',J[side+'_knee'],J[side+'_foot'],.17,layer+.002)
  self.segment('torso',hip,sh,.265,.062);self.segment('near_upper_arm',sh,el,.165,.08);self.segment('near_forearm',el,hand,.155,.082)
  hx,hz=head;r=.325;rx=r*scale_x;rz=r*scale_z;self.shape_set('head_o',circlepts(hx,hz,rx+.025,rz+.025),.085);self.shape_set('head',circlepts(hx,hz,rx,rz),.09);self.shape_set('head_high',circlepts(hx-.12*scale_x,hz+.12*scale_z,.085,.026),.096)
  self.shape_set('visor_o',rectpts(hx+face*.025,hz+.025,.517*scale_x,.225*scale_z),.097);self.shape_set('visor',rectpts(hx+face*.025,hz+.025,.48*scale_x,.19*scale_z),.102);self.shape_set('glint',rectpts(hx-.10,hz+.094,.16,.024),.108)
  eh=.105 if emotion=='surprise' else .077 if emotion=='determined' else .035;shift=face*.035
  self.shape_set('eye1',rectpts(hx-.105+shift,hz+.02,.066,eh),.114);self.shape_set('eye2',rectpts(hx+.10+shift,hz+.02,.066,eh),.114)
  self.shape_set('mouth',rectpts(hx+face*.035,hz-.14,.088,.045 if emotion=='surprise' else .02),.11)
  sx,sz=sh;sc=[(sx-.20,sz+.08),(sx+.20,sz+.08),(sx+.23,sz-.09),(sx+.04,sz-.15),(sx-.12,sz-.12),(sx-.22,sz-.05)];self.shape_set('scarf_o',sc,.100);self.shape_set('scarf',[(sx+(a-sx)*.88,sz+(b-sz)*.82) for a,b in sc],.106)
  tail=face*(-.48-.12*min(1,abs(scarf_vel)));wave=.11*sin(CURRENT_F*.27);pts=[(sx-face*.08,sz+.02),(sx+tail*.56,sz+.07+wave),(sx+tail,sz+.02+wave),(sx+tail*.84,sz-.09+wave),(sx+tail*.55,sz-.11+wave),(sx-face*.08,sz-.08)];self.shape_set('scarf_tail_o',[(sx+(a-sx)*1.04,sz+(b-sz)*1.15) for a,b in pts],.073);self.shape_set('scarf_tail',pts,.078)
  # Weapon remains flat in the hero plane; grip follows wrist, blade/hilt are separate shapes.
  nx,nz=-s,c;wp=lambda along,across:(hand[0]+c*along+nx*across,hand[1]+s*along+nz*across)
  blade=[wp(.08,-.11),wp(.77,-.11),wp(l,0),wp(.77,.11),wp(.08,.11),wp(-.015,0)]
  self.shape_set('sword_o',[wp(.04,-.14),wp(.80,-.14),wp(l+.025,0),wp(.80,.14),wp(.04,.14),wp(-.04,0)],.126,weapon=='sword');self.shape_set('sword',blade,.132,weapon=='sword');self.shape_set('blade_facet',[wp(.13,.025),wp(.76,.025),wp(l,0),wp(.73,.09)],.138,weapon=='sword')
  self.shape_set('grip',[wp(-.19,-.055),wp(.14,-.055),wp(.14,.055),wp(-.19,.055)],.14,weapon!='none');self.shape_set('cross',[wp(.12,-.19),wp(.18,-.19),wp(.18,.19),wp(.12,.19)],.145,weapon=='sword')
  if weapon=='hammer':
   self.shape_set('grip',[wp(-.16,-.055),wp(.82,-.055),wp(.82,.055),wp(-.16,.055)],.14)
  self.shape_set('mallet_o',[wp(.66,-.32),wp(1.04,-.32),wp(1.04,.32),wp(.66,.32)],.144,weapon=='hammer');self.shape_set('mallet',[wp(.69,-.29),wp(1.02,-.29),wp(1.02,.29),wp(.69,.29)],.149,weapon=='hammer');self.shape_set('mallet_facet',[wp(.71,-.24),wp(.78,-.24),wp(.78,.24),wp(.71,.24)],.153,weapon=='hammer');self.last_tip=wp(l,0);self.last_hand=hand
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
# Permanent Yellow Hero + distinct original Teal friend, both planar articulated meshes.
hero=FlatRig();saved=(gold,goldshade,goldhi,scarf,scarflight)
gold=mat('Teal body',(.04,.74,.72),emit=1);goldshade=mat('Teal shade',(.02,.38,.46),emit=1);goldhi=mat('Teal highlight',(.46,1,.93),emit=1);scarf=mat('Teal navy scarf',(.04,.15,.30),emit=1);scarflight=mat('Teal scarf edge',(.08,.45,.64),emit=1)
friend=FlatRig();gold,goldshade,goldhi,scarf,scarflight=saved
# Pose variants emphasize body language and support exact world-space hand/foot IK.
P.update({'reach':pose(hip=(.04,.69),shoulder=(.14,1.12),head=(.19,1.52),near_elbow=(.38,1.13),near_hand=(.65,1.02),far_elbow=(-.20,1.00),far_hand=(-.35,.87),near_knee=(.26,.36),near_foot=(.25,.07),far_knee=(-.21,.33),far_foot=(-.30,.07)),
 'pull':pose(hip=(-.10,.59),shoulder=(-.18,1.05),head=(-.24,1.45),near_elbow=(.20,1.0),near_hand=(.46,.92),far_elbow=(.12,1.12),far_hand=(.40,1.06),near_knee=(.28,.29),near_foot=(.48,.06),far_knee=(-.37,.33),far_foot=(-.46,.07)),
 'push':pose(hip=(-.12,.65),shoulder=(.20,1.06),head=(.29,1.45),near_elbow=(.39,1.03),near_hand=(.65,.99),far_elbow=(.36,.87),far_hand=(.62,.86),near_knee=(.24,.30),near_foot=(.35,.07),far_knee=(-.30,.33),far_foot=(-.47,.07)),
 'kneel':pose(hip=(.04,.33),shoulder=(.12,.68),head=(.18,1.08),near_elbow=(.30,.60),near_hand=(.46,.41),far_elbow=(-.08,.60),far_hand=(-.22,.4),near_knee=(.30,.15),near_foot=(.38,.06),far_knee=(-.30,.13),far_foot=(-.38,.06)),
 'fall':pose(hip=(0,.55),shoulder=(-.08,1.05),head=(-.13,1.45),near_elbow=(.35,1.37),near_hand=(.5,1.62),far_elbow=(-.34,1.36),far_hand=(-.51,1.6),near_knee=(.30,.43),near_foot=(.49,.25),far_knee=(-.31,.38),far_foot=(-.4,.23))})
# Root positions define physically coherent traversal, no scene resets. Format x,z,y.
HK=[(1,(-4.15,0,-.45)),(50,(-3.6,0,-.45)),(78,(-2.65,0,-.45)),(90,(-2.05,0,-.42)),(105,(-2.02,0,-.42)),(126,(-2.05,0,-.42)),(180,(-2.19,0,-.42)),(238,(-2.51,0,-.42)),(270,(-2.52,0,-.42)),(283,(-2.65,0,-.42)),(300,(-2.10,.65,-.40)),(320,(-1.55,-.55,-.43)),(342,(-1.20,-2.35,-.45)),(355,(-1.22,-2.35,-.45)),(381,(-.84,-2.35,-.45)),(399,(-.72,-2.35,-.45)),(403,(-.72,-2.35,-.45)),(418,(-1.05,-2.35,-.45)),(436,(-.68,-2.20,-.43)),(450,(-.16,-2.35,-.42)),(454,(-.16,-2.35,-.42)),(481,(-.05,-2.35,-.42)),(496,(-.42,-2.35,-.10)),(523,(.18,-2.35,.68)),(580,(.81,-2.35,.75)),(595,(.85,-2.35,.74)),(643,(.92,-2.35,1.02)),(675,(1.45,-1.15,1.05)),(692,(1.94,-1.15,1.05)),(710,(2.05,-.85,1.04)),(728,(2.41,-.22,1.00)),(745,(2.78,0,.9)),(765,(3.18,0,-.43)),(799,(3.10,0,-.42)),(822,(3.12,0,-.42)),(847,(3.14,0,-.42)),(900,(3.15,0,-.42))]
TK=[(1,(-2.40,0,.10)),(12,(-1.70,.40,.10)),(31,(-.82,.96,.08)),(57,(.10,.02,.05)),(61,(.10,.02,.05)),(72,(.10,-.32,.05)),(90,(.10,-1.40,.05)),(126,(.10,-1.42,.05)),(180,(-.25,-1.12,.05)),(238,(-.72,-.66,.05)),(270,(-.80,-.61,.05)),(274,(-.80,-.61,.05)),(287,(-.63,-1.48,.05)),(302,(-.48,-2.35,.05)),(334,(-1.65,-2.35,.25)),(365,(-1.73,-2.35,.27)),(399,(-1.85,-2.35,.30)),(435,(-1.78,-2.35,.30)),(481,(-1.20,-2.35,.40)),(496,(-.85,-2.35,.53)),(523,(-.32,-2.35,1.40)),(580,(.33,-2.35,1.45)),(595,(1.23,-2.10,1.22)),(615,(1.75,-1.15,1.10)),(626,(1.75,-.98,1.10)),(642,(2.63,.58,1.10)),(660,(2.64,0,1.10)),(676,(2.61,0,1.10)),(692,(2.58,0,1.10)),(710,(2.68,0,1.10)),(728,(2.95,0,1.10)),(745,(3.35,0,.90)),(765,(4.20,0,.10)),(790,(4.02,0,.10)),(799,(4.15,0,.10)),(822,(4.17,0,.10)),(847,(4.29,0,.10)),(900,(4.32,0,.10))]
HP=[(1,'runA'),(20,'runB'),(40,'ready'),(58,'surprise'),(80,'runA'),(90,'kneel'),(102,'reach'),(112,'windup'),(126,'pull'),(140,'pull'),(180,'pull'),(238,'pull'),(262,'pull'),(270,'recoil'),(280,'surprise'),(293,'crouch'),(300,'jump'),(320,'fall'),(342,'crouch'),(355,'ready'),(376,'block'),(395,'block'),(399,'recoil'),(403,'recoil'),(418,'slide'),(430,'windup'),(446,'windup'),(448,'strike'),(450,'strike'),(454,'strike'),(470,'ready'),(481,'reach'),(496,'runB'),(510,'ready'),(523,'push'),(580,'push'),(595,'ready'),(645,'crouch'),(655,'jump'),(675,'crouch'),(686,'reach'),(692,'reach'),(710,'reach'),(728,'crouch'),(745,'ready'),(756,'runA'),(765,'runB'),(790,'ready'),(799,'reach'),(822,'reach'),(837,'cheer'),(851,'ready'),(867,'kneel'),(877,'surprise'),(900,'surprise')]
TP=[(1,'crouch'),(12,'jump'),(31,'jump'),(57,'crouch'),(61,'crouch'),(72,'fall'),(90,'surprise'),(110,'reach'),(126,'reach'),(180,'reach'),(238,'reach'),(270,'fall'),(287,'fall'),(302,'crouch'),(320,'surprise'),(341,'ready'),(365,'runA'),(390,'crouch'),(415,'surprise'),(450,'surprise'),(481,'reach'),(496,'runA'),(510,'ready'),(523,'push'),(580,'push'),(590,'crouch'),(597,'jump'),(615,'crouch'),(628,'jump'),(642,'jump'),(660,'crouch'),(676,'kneel'),(692,'kneel'),(710,'pull'),(728,'pull'),(745,'ready'),(756,'runA'),(765,'runB'),(780,'kneel'),(790,'reach'),(799,'reach'),(822,'reach'),(837,'cheer'),(851,'ready'),(873,'surprise'),(900,'surprise')]
def joint_blend(keys,f):
 for (a,pa),(b,pb) in zip(keys,keys[1:]):
  if f<=b:
   u=ease((f-a)/(b-a));return {k:mixp(P[pa][k],P[pb][k],u) for k in BASE}
 return P[keys[-1][1]]
AKEY=[(1,.1),(350,.40),(381,1.40),(399,1.75),(403,1.75),(418,1.35),(446,2.45),(448,1.12),(450,.13),(454,.13),(481,-.42)]
# Real 3D stone guardian, its animated arms are connected to body and target.
class Mob:
 def __init__(self,name,type):
  self.name=name;self.type=type;self.parts={}
  if type=='slime':colors={'body':green,'face':green2,'eyeL':black,'eyeR':black,'mouth':black};sizes={'body':(1.00,.82,.86),'face':(.38,.045,.23),'eyeL':(.12,.08,.14),'eyeR':(.12,.08,.14),'mouth':(.25,.07,.055)}
  else:
   b=bone if type=='guard' else golem;t=bone2 if type=='guard' else golem2
   colors={'body':b,'head':b,'hips':t,'eyeL':black if type=='guard' else danger,'eyeR':black if type=='guard' else danger,'armL':b,'armR':b,'fistL':t,'fistR':t,'legL':t,'legR':t,'footL':b,'footR':b,'core':cyan if type=='golem' else bone2,'sword':iron,'shield':iron}
   sizes={'body':(.72,.52,.78),'head':(.52,.53,.54),'hips':(.60,.43,.32),'eyeL':(.13,.07,.12),'eyeR':(.13,.07,.12),'armL':(.26,.34,.65),'armR':(.26,.34,.65),'fistL':(.30,.34,.24),'fistR':(.30,.34,.24),'legL':(.24,.34,.67),'legR':(.24,.34,.67),'footL':(.34,.48,.20),'footR':(.34,.48,.20),'core':(.24,.075,.23),'sword':(.14,.14,.92),'shield':(.48,.20,.74)}
  self.sizes=sizes
  for k,v in sizes.items():self.parts[k]=cube(name+' '+k,(0,0,-20),v,colors[k])
 def hide(self,hidden):
  for o in self.parts.values():o.hide_render=hidden
 def put(self,k,pos,sc=1,rot=0,stretch=(1,1,1),show=True):
  o=self.parts[k];o.hide_render=not show;o.location=pos;o.scale=tuple(a*sc*b for a,b in zip(self.sizes[k],stretch));o.rotation_euler=(0,rot,0)
 def seg(self,k,a,b,scale=1,width=None):
  o=self.parts[k];o.hide_render=False;aa=Vector(a);bb=Vector(b);d=bb-aa;o.location=(aa+bb)*.5;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();sz=self.sizes[k];o.scale=(sz[0]*scale,sz[1]*scale,d.length)
 def draw(self,x,y,z,scale=1,attack=0,stun=0,hide=False,blink=False):
  self.hide(hide)
  if hide:return
  if self.type=='slime':
   sy=1-.12*cos(CURRENT_F*.22);sx=1+.12*cos(CURRENT_F*.22);b=.46*scale*sy
   self.put('body',(x,y,z+b),scale,stretch=(sx,1,sy));self.put('face',(x,y-.425*scale,z+b+.09*scale),scale);self.put('eyeL',(x-.18*scale,y-.45*scale,z+b+.09*scale),scale,stretch=(1,1,.24 if blink else 1));self.put('eyeR',(x+.18*scale,y-.45*scale,z+b+.09*scale),scale,stretch=(1,1,.24 if blink else 1));self.put('mouth',(x,y-.46*scale,z+b-.12*scale),scale);return
  s=scale;pos=lambda a,b,c:(x+a*s,y+b*s,z+c*s)
  lean=-.17*stun
  self.put('hips',pos(0,0,.79),s);self.put('body',pos(lean,0,1.27),s,rot=stun*.12);self.put('head',pos(lean,0,1.96),s,rot=stun*.14)
  self.put('eyeL',pos(lean-.135,-.282,1.99),s,stretch=(1,1,.25 if blink else 1));self.put('eyeR',pos(lean+.135,-.282,1.99),s,stretch=(1,1,.25 if blink else 1));self.put('core',pos(lean,-.29,1.35),s,show=self.type=='golem')
  # Pose actual arms. Negative x forward toward approaching hero.
  aL=pos(-.44,0,1.56);aR=pos(.44,0,1.56);l=pos(-.42-.56*attack,-.08,1.03+.27*attack);r=pos(.55-.14*attack,.10,1.02+.22*attack)
  self.seg('armL',aL,l,s);self.seg('armR',aR,r,s);self.put('fistL',l,s,rot=-attack*.8);self.put('fistR',r,s)
  gait=.12*sin(CURRENT_F*.23)*max(0,1-stun)
  for side,k in [(-1,'L'),(1,'R')]:
   self.seg('leg'+k,pos(side*.21,0,.75),pos(side*.24+side*gait,.04,.15),s);self.put('foot'+k,pos(side*.24+side*gait,-.06,.10),s)
  if self.type=='guard':
   self.seg('sword',l,(l[0]-.91*s*attack,l[1],l[2]+.91*s*(1-attack)),s);self.parts['shield'].hide_render=True
  else:
   self.parts['sword'].hide_render=True;self.put('shield',pos(-.66-.12*attack,-.10,1.38),s,rot=.16*attack,show=stun<.5)

boss=Mob('Ravine guardian','golem');tiny=Mob('Meadow slime','slime')
particles=[cube('Physical ice and stone debris',(0,0,-20),(.10,.10,.10),icebright if j%3==0 else R.choice(rock)) for j in range(34)]
trail=[poly_obj('Two-frame strike arc '+str(i),4,smearmat) for i in range(5)]
shadows=[ball('Physical contact shadow '+str(i),(0,0,.005),(.39,.14,.006),edge) for i in range(2)]
camera_log=[];contact_log=[];interaction_log=[];gait_log=[];IMPACTS={e['frame']:e for e in SPEC['impacts']}
def freeze(f):
 for k,e in IMPACTS.items():
  if 0<=f-k<4:return k,e
 return f,None

def seg3(o,a,b,w=.05):
 aa=Vector(a);bb=Vector(b);d=bb-aa;o.location=(aa+bb)*.5;o.rotation_euler=d.to_track_quat('Z','Y').to_euler();o.scale=(w,w,max(.003,d.length));o.hide_render=False

def worldpoint(pt,root,theta,layer=0):
 x,z,y=root;u=pt[0]-x;ct=cos(theta);st=sin(theta);return (x+ct*u-st*layer,y+st*u+ct*layer,pt[1])
def planted_feet(x,z,face,phase,stance):
 # Foot lock based on WORLD distance (not merely cycling an animation with drifting feet).
 stride=.70;dist=face*x;out={};meta=[]
 for j,k in enumerate(('near','far')):
  ph=((dist/stride)+j*.5)%1;start=dist-ph*stride;q=clamp((ph-.56)/.44);q=ease(q);tx=face*(start+stride*.25+q*stride);tz=z+.06+.18*sin(pi*q);out[k]=(tx,tz);meta.append((k,ph,tx,tz))
 return out,meta

def actor(rig,keys,pkeys,t,face,theta,target=None,weapon='none',angle=.1,impact=None,emotion='determined',grounded=False,far=False):
 x,z,y=sample(keys,t);prev=sample(keys,max(1,t-1));vel=(x-prev[0])*30;j=joint_blend(pkeys,t)
 # Choose depth so target lies in the native 2D character plane; 3D physical hand contact.
 local=None;far_local=None
 if target:
  tx,ty,tz=target;y=ty-(tx-x)*math.tan(theta);local=(x+cos(theta)*(tx-x)+sin(theta)*(ty-y),tz)
  if far:far_local=(local[0]-.10*face,local[1]+.09)
 imp_local=None
 if impact:
  tx,ty,tz=impact;y=ty-(tx-x)*math.tan(theta);imp_local=(x+cos(theta)*(tx-x)+sin(theta)*(ty-y),tz)
 feet=None
 # Apply grounded gait only during ordinary runs and the moving push; leg IK clamps reach.
 if grounded and abs(vel)>.10:
  feet,meta=planted_feet(x,z,face,vel,grounded);gait_log.append({'frame':t,'character':'yellow' if rig is hero else 'teal','foot_phase':[[k,round(ph,4),round(tx,4),round(tz,4)] for k,ph,tx,tz in meta]})
 sx=sz=1.
 for k in ([342,418,675,745] if rig is hero else [57,302,615,660]):
  w=1-abs(t-k)/4
  if w>0:sx=1+.18*w;sz=1-.15*w
 rig.pose(x,z,y,face,j,sx,sz,vel,weapon,angle,imp_local,emotion,hand_target=local,far_target=far_local,foot_targets=feet)
 root=(x,z,y);hand=worldpoint(rig.last_hand,root,theta);tip=worldpoint(rig.last_tip,root,theta)
 # Every flat drawing component, including visor and scarf, shares the SAME camera-facing plane.
 ct,st=cos(theta),sin(theta)
 for o in [o for pair in rig.parts.values() for o in pair]+list(rig.shape.values()):
  if o.hide_render:continue
  for v in o.data.vertices:
   vx,vy,vz=v.co;dx=vx-x;dy=vy-y;v.co=(x+ct*dx-st*dy,y+st*dx+ct*dy,vz)
  o.data.update()
 # Physically planted contact shadow on whichever actual ledge supports feet.
 sh=shadows[0 if rig is hero else 1];base=0 if x< -1.5 or x>2.5 else -2.34 if z<-1.2 else -1.15 if 580<t<746 else 0
 sh.hide_render=(x>-1.5 and x<2.5 and z>-.2 and not 50<=t<=90);sh.location=(x,y,base+.012);sh.scale=(.40+min(.15,abs(z-base)*.04),.16,.006)
 return root,hand,tip

def motion(f):
 global CURRENT_F
 tf,impact=freeze(f);CURRENT_F=tf;h0=sample(HK,tf);t0=sample(TK,tf)
 shot=next(q for q in SPEC['shots'] if q['frames'][0]<=f<=q['frames'][1]);a,b=shot['frames'];q=ease((f-a)/max(1,b-a));cx=lerp(*shot['center'],q);zlook=lerp(*shot['look_z'],q);theta=lerp(*shot['azimuth'],q);hcam=lerp(*shot['height'],q);ortho=lerp(*shot['ortho'],q)
 recent=next(((k,e) for k,e in IMPACTS.items() if 0<=f-k<30),None)
 if recent:
  k,e=recent;shake=.11*e['strength']*math.exp(-(f-k)/5)*sin((f-k)*2.2);cx+=shake;zlook+=shake*.33
 camera.location=(cx+12*sin(theta),-12*cos(theta),zlook+hcam);aim(camera,(cx,0,zlook));camd.ortho_scale=ortho
 # Intentional character gazes. They face toward the friend/obstacle, not always right.
 hf=1;tfacing=1
 if 90<=tf<=270:hf=1;tfacing=-1
 if 496<=tf<=522:hf=1;tfacing=1
 if 676<=tf<=745:tfacing=-1
 if 799<=tf<=847:tfacing=-1
 hx,hz,hy=h0;tx,tz,ty=t0;ht=None;tt=None;mode=None
 # Rope grasp and windup. Endpoints are explicitly actual world-space hand anchors.
 if 102<=tf<=269:
  ht=(hx+.38,hy,hz+(.75 if tf<126 else .82));mode='rope'
  if tf>=126:tt=(tx-.26,ty,tz+1.33)
 # Both actors push the actual left face of the same 3D box; two-depth points visible.
 crate_x=sample([(1,1.20),(523,1.20),(580,1.83),(900,1.83)],tf)
 if 523<=tf<=580:
  ht=(crate_x-.615,.75,-1.39);tt=(crate_x-.615,1.45,-1.50);mode='crate_push'
 # Mutual grasp, arm targets share one world point, articulated pull, no floating hand.
 if 692<=tf<=745:
  hj=joint_blend(HP,tf);tj=joint_blend(TP,tf);hs=(hx+hj['shoulder'][0],hy,hz+hj['shoulder'][1]);ts=(tx-tj['shoulder'][0],ty,tz+tj['shoulder'][1]);pt=((hs[0]+ts[0])/2,(hs[1]+ts[1])/2,(hs[2]+ts[2])/2)
  ht=tt=pt;mode='mutual_grasp'
 # True pickup then physical gem handoff.
 if 777<=tf<791:tt=(4.0,.10,.17+.13*ease(clamp((tf-777)/14)));mode='pickup'
 if 791<=tf<799:tt=(tx-.32,.10,.83+.16*ease(clamp((tf-791)/8)))
 if 799<=tf<=822:
  pt=((hx+tx)/2,-.05,1.08);ht=tt=pt;mode='gem_handoff'
 if 823<=tf<=865:ht=(hx+.32,-.18,1.18-.70*ease(clamp((tf-850)/15)))
 # Actual combat counter weapon contact; guard drives arm to the shared hit position.
 weapon='sword' if 356<=tf<=487 else 'none';angle=sample(AKEY,tf);wp=impact['point'] if impact and impact['attacker']=='hero' else None
 he='surprise' if 55<=tf<=95 or 260<=tf<=300 or 391<=tf<=425 or tf>=870 else 'joy' if tf>=765 else 'determined';te='surprise' if 60<=tf<=300 or 345<=tf<=460 or tf>=870 else 'joy' if tf>=746 else 'determined'
 hg=any(a<=tf<=b for a,b in [(1,50),(60,90),(460,523),(523,580),(755,780)]);tg=any(a<=tf<=b for a,b in [(340,390),(480,523),(523,580),(748,765)])
 hr,hh,tip=actor(hero,HK,HP,tf,hf,theta,ht,weapon,angle,wp,he,hg,mode in ('rope','crate_push'));tr,th,_=actor(friend,TK,TP,tf,tfacing,theta,tt,'none',.1,None,te,tg,mode=='crate_push')
 # Every deliberate interaction logs actual position of each hand, not just prose.
 if mode:
  er=[]
  if ht:er.append(math.dist(hh,ht))
  if tt:er.append(math.dist(th,tt))
  if er:interaction_log.append({'frame':f,'type':mode,'max_error_world':round(max(er),4),'hand_separation':round(math.dist(hh,th),4) if mode in ('mutual_grasp','gem_handoff') else None})
 if wp and f==impact['frame']:contact_log.append({'frame':f,'target':impact['target'],'blade_tip_error_world':round(math.dist(tip,wp),4)})
 for o in trail:o.hide_render=True
 if 448<=tf<450:
  for j,o in enumerate(trail):
   px,pz=hero.last_tip;setpoly(o,[(hx+.12,hz+1.2+j*.075),(px,pz+j*.1),(px+.07,pz+j*.1+.06),(hx+.20,hz+1.32+j*.075)],hr[2]-.20);o.hide_render=False
 # Slab tracks Teal's shifting feet until it breaks, then visibly falls down gorge.
 z=sample([(1,-.31),(57,-.31),(61,-.31),(72,-.63),(90,-1.70),(126,-2.55),(145,-5.7)],tf);slab.location.z=z;slabcap.location.z=z+.335;slab.rotation_euler.y=.15*clamp((tf-61)/60);slabcap.rotation_euler.y=slab.rotation_euler.y;slab.hide_render=slabcap.hide_render=tf>145
 # Rope geometry uses the exact hand endpoints. Arcs change with tension. Snap halves fall.
 for o in rope:o.hide_render=True
 if 102<=tf<=282:
  if tf<126:
   q=clamp((tf-102)/24);end=(lerp(hh[0],th[0],q),lerp(hh[1],th[1],q),lerp(hh[2],th[2],q)+.55*sin(pi*q));start=hh
  else:start,end=hh,th
  if 270<=f<=282:
   split=clamp((f-270)/12);mid=mixp(start,end,.5);aend=(mid[0]-.56*split,mid[1],mid[2]-.8*split);bstart=(mid[0]+.56*split,mid[1],mid[2]-.8*split)
   for k,o in enumerate(rope):
    if k<9:p=mixp(start,aend,k/9);q=mixp(start,aend,(k+1)/9)
    else:p=mixp(bstart,end,(k-9)/9);q=mixp(bstart,end,(k-8)/9)
    seg3(o,p,q,.045)
  else:
   slack=.16 if tf<126 else .07+.14*(1-ease(clamp((tf-126)/130)))
   def rp(u):return (lerp(start[0],end[0],u),lerp(start[1],end[1],u),lerp(start[2],end[2],u)-slack*4*u*(1-u))
   for k,o in enumerate(rope):seg3(o,rp(k/18),rp((k+1)/18),.047)
 # Actual crate translation from contact on both depth lanes.
 crate.location=(crate_x,1.10,-1.75)
 for k,o in enumerate(cratebands):
  o.location=(crate_x+(-.575 if k%2==0 else .575),1.10,-1.75+(.41 if k<2 else -.41));o.scale=(.10,1.34,.095)
 # Real articulated 3D guardian in same lower ravine. Both counter and collision visible.
 bx=sample([(1,3.45),(300,3.45),(330,2.15),(346,1.65),(370,1.15),(399,.72),(404,.72),(435,1.57),(450,1.15),(454,1.15),(483,2.0)],tf)
 ba=sample([(1,0),(343,0),(370,.18),(390,.5),(399,1),(403,1),(416,0),(445,.25),(450,0),(475,0)],tf)
 boss.draw(bx,.10,-2.35,1.01,ba,clamp((tf-450)/26),hide=tf<302 or tf>482)
 if 466<=tf<=482:
  k=clamp((tf-466)/16)
  for j,o in enumerate(boss.parts.values()):
   if not o.hide_render:o.location.x+=sin(j*2.4)*k*.7;o.location.y+=cos(j*2.4)*k*.45;o.location.z=max(-2.27,o.location.z-.8*k*k);o.rotation_euler.y+=k*(.4+j*.13)
 if 391<=tf<=410:
  q=ease(clamp((tf-391)/8)) if tf<=399 else 1-ease(clamp((tf-403)/7));a=(bx-.44,.1,-2.35+1.56);base=(bx-.58,.1,-2.35+1.15);end=mixp(base,IMPACTS[399]['point'],q);boss.seg('armL',a,end,1.01);boss.put('fistL',end,1.01,rot=-q*.6)
 # Gem changes real ownership on the moment both hands touch, not a teleport cut.
 if tf<791:crystal.location=(4.0,.05,.15)
 elif tf<=811:crystal.location=th
 elif tf<=865:crystal.location=hh
 elif tf<=878:crystal.location=(hr[0]+.35,-.14,max(.12,hh[2]-(tf-865)*.08))
 else:crystal.location=(sample([(878,4.72),(900,5.22)],tf),-.08,.30)
 mini_x=sample([(1,5.3),(850,5.3),(878,4.72),(900,5.22)],tf);tiny.draw(mini_x,.03,.07+.15*abs(sin((tf-850)*.23)),.38,hide=tf<850)
 # Contact sparks/ice chips travel in world space; no protected visual assets.
 for o in particles:o.hide_render=True
 if recent:
  k,e=recent;px,py,pz=e['point'];dt=(f-k)/30
  for i,o in enumerate(particles):
   if i>=(34 if k in (57,450) else 14):continue
   angle=i*2.399;v=.5+(i%6)*.25;o.location=(px+sin(angle)*v*dt,py+cos(angle)*v*dt*.65,pz+1.3*dt-2.6*dt*dt);sz=max(.01,(.064+.022*(i%4))*(1-dt));o.scale=(sz,sz,sz);o.rotation_euler=(dt*5+i,dt*3+i,dt*4);o.hide_render=False
 impact_light.data.energy=0
 if recent:
  k,e=recent;impact_light.location=e['point'];impact_light.data.energy=(280 if f==k else 65)*math.exp(-(f-k)/4.0)
 # Local light mood changes smoothly with actual downward geography, not abrupt background cut.
 w=ease(clamp((f-265)/60))*(1-ease(clamp((f-690)/65)));key.data.energy=2.35-1.1*w;rim.data.energy=700+200*w;rim.data.color=(.40-.18*w,.67-.18*w,1)
 for j,o in enumerate(snowflakes):
  xx,yy,zz=flake_base[j];o.location=(xx+.20*sin(f*.02+j),yy,((zz-f*.008+2)%9)-2);o.hide_render=f>754
 camera_log.append({'frame':f,'center':round(cx,4),'ortho':round(ortho,4),'azimuth':round(theta,4),'shot':shot['mode'],'hitstop':bool(impact),'flash':f in IMPACTS,'hero_xz':[round(hr[0],3),round(hr[1],3)],'teal_xz':[round(tr[0],3),round(tr[1],3)]})
CURRENT_F=1
# Export audio sheet before rendering. Actual impact timestamps derive from same frame as physics.
def audio_sheet():
 ev=[]
 def add(f,name,material,strength=.65,dur=None,actor='hero'):
  if 1<=f<=900:
   a={'time':round((f-1)/FPS,4),'name':name,'actor':actor,'material':material,'strength':strength,'pan':0}
   if dur:a['duration']=dur
   ev.append(a)
 for f in (5,14,22,31,40,50,60,69,78,86,487,496,505,514):add(f,'step','snow' if f<90 else 'stone',.45)
 add(12,'jump','snow',.55,actor='teal');add(57,'land','snow',.72,actor='teal');add(69,'stone_hit','stone',.52,actor='teal');add(82,'slide','ice',.62,.38,actor='teal')
 add(105,'cloth','wood',.32);add(112,'dodge','air',.50);add(126,'cloth','wood',.45,actor='teal')
 for f in (142,176,212,247):add(f,'drag','wood',.32,.24)
 add(270,'branch_snap','wood',.8);add(302,'land','stone',.74,actor='teal');add(298,'jump','snow',.61);add(342,'land','stone',.76)
 for f in (345,357,371,381,390):add(f,'step','stone',.6,actor='guardian')
 add(394,'dodge','air',.63,actor='guardian');add(399,'body_hit','body',.86,actor='guardian');add(414,'slide','stone',.63,.4);add(448,'sword_swing','metal',.7);add(450,'wall_hit','stone',.88);add(454,'stone_hit','stone',.55);add(470,'land','stone',.4)
 for f in (500,508,517,529,543,559,573):add(f,'step','stone',.42);add(523,'drag','wood',.60,1.85);add(580,'wood_hit','wood',.56)
 for f in (594,627,651):add(f,'jump','stone',.52,actor='teal')
 add(615,'land','wood',.65,actor='teal');add(660,'land','grass',.65,actor='teal');add(652,'jump','stone',.53);add(675,'land','wood',.60);add(692,'cloth','cloth',.38);add(717,'cloth','cloth',.40);add(745,'land','grass',.48)
 for f in (755,765,775,784):add(f,'step','grass',.41,actor='teal' if f%2 else 'hero')
 add(790,'pickup_gem','stone',.52,actor='teal');add(811,'cloth','cloth',.32);add(867,'land','grass',.26,actor='slime');add(878,'pickup_gem','stone',.4,actor='slime');add(893,'jump','grass',.32,actor='slime');ev.sort(key=lambda a:a['time']);return {'duration_seconds':30,'sound_cues':ev,'no_voice':True,'silence_drops_seconds':SPEC['audio']['silence_drops_seconds'],'impacts':[{'time':(f-1)/FPS,'target':e['target']} for f,e in IMPACTS.items()]}
sheet=audio_sheet();(OUT/'Audio-Sheet.json').write_text(json.dumps(sheet,indent=2))
if args.validate_only:
 for f in range(args.start,args.end+1):motion(f)

elif args.preview:
 for f in (12,70,140,235,280,350,399,450,550,640,710,813,878):
  scene.frame_set(f);motion(f);scene.render.filepath=str(OUT/f'preview_{f:04}.png');bpy.ops.render.render(write_still=True)
elif not args.assemble_only and not args.audio_only:
 for f in range(args.start,args.end+1):
  scene.frame_set(f);motion(f);scene.render.filepath=str(FOLDER/f'frame_{f:04}.png');bpy.ops.render.render(write_still=True)
  if f%30==0:print('ASP_FRAME',f,flush=True)
if not args.assemble_only and not args.audio_only:(OUT/'Motion-QA.json').write_text(json.dumps({'frames_rendered':len(camera_log),'planned_frames':FR,'camera':camera_log,'weapon_contacts':contact_log,'interaction_contacts':interaction_log,'locomotion_checks':gait_log,'impact_freeze_frames':sum(a['hitstop'] for a in camera_log),'flash_frames':sum(a['flash'] for a in camera_log),'render_engine':scene.render.engine,'resolution':[args.width,args.height]},indent=2))
if args.preview or args.frames_only or args.validate_only:sys.exit(0)
if not args.assemble_only and not args.audio_only and (args.start!=1 or args.end!=FR):raise ValueError('MP4 export needs full 900 frames; use --frames-only for chunk')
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
report=mix(sheet['sound_cues'],30,OUT/'foley.wav',OUT/'Foley-QA.json',music=OUT/'score.wav',strict=True)
assert all(l['mode']!='voice' for e in report['events'] for l in e['layers'])
x=readw(OUT/'foley.wav');rng=np.random.default_rng(72);amb=eq(rng.normal(0,1,len(x)),80,600);amb=fade(amb*amp(-36)/max(rms(amb),1e-8),.2,.2);x+=amb[:,None]*.8
for e in SPEC['impacts']:
 t=np.arange(round(.18*RATE))/RATE;k=round((e['frame']-1)/FPS*RATE);th=np.sin(2*pi*65*t)*np.exp(-t*24)*np.minimum(t/.008,1)*amp(-27);x[k:k+len(th)]+=th[:,None]
x*=min(1,amp(-4)/max(peak(x),1e-8));save_wave(OUT/'mix.wav',x)
if args.audio_only:print('ASP_AUDIO_OK',len(sheet['sound_cues']));sys.exit(0)
subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number','1','-i',str(FOLDER/'frame_%04d.png'),'-i',str(OUT/'mix.wav'),'-frames:v',str(FR),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','144k','-movflags','+faststart',str(OUT/'video.mp4')],check=True)
subprocess.run(['ffmpeg','-v','error','-i',str(OUT/'video.mp4'),'-f','null','-'],check=True)
ff=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUT/'video.mp4')],text=True));v=next(s for s in ff['streams'] if s['codec_type']=='video');assert int(v['nb_frames'])==900 and abs(float(ff['format']['duration'])-30)<.1
ff['audio_measure']=measure(OUT/'mix.wav');ff['no_voice']=True;ff['audio_cues']=len(sheet['sound_cues']);ff['human_review']='Frame and decode checks only; audience and listening not mechanically proven.';(OUT/'QA.json').write_text(json.dumps(ff,indent=2));print('ASP_HYBRID_DONE',OUT/'video.mp4',flush=True)
