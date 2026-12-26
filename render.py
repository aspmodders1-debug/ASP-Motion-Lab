"""ASP Motion Lab 2.5D combat, Blender headless. Native flat 2D hero + 3D world.
Usage: blender --background --factory-startup --python render.py -- --output output
Optional --preview --engine CYCLES --width 540 --height 960 --samples 8.
All assets created procedurally; recorded CC0 action Foley is reused from scripts/v7.
"""
import bpy, math, random, json, os, sys, argparse, subprocess, wave
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt,atan2
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,default=ROOT/'scene_spec.json');p.add_argument('--output',type=Path,default=Path('output'));p.add_argument('--engine',default='EEVEE',choices=['EEVEE','CYCLES']);p.add_argument('--width',type=int,default=540);p.add_argument('--height',type=int,default=960);p.add_argument('--samples',type=int,default=8);p.add_argument('--preview',action='store_true');p.add_argument('--denoise',action='store_true');p.add_argument('--assemble-only',action='store_true');p.add_argument('--audio-only',action='store_true');p.add_argument('--frames-only',action='store_true');p.add_argument('--start',type=int,default=1);p.add_argument('--end',type=int,default=450);p.add_argument('--v7-dir',type=Path,default=ROOT/'scripts'/'v7');args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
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
# A shared bevel mesh makes real 3D blocks with economical render cost.
bpy.ops.mesh.primitive_cube_add(size=1);tmp=bpy.context.object;be=tmp.modifiers.new('beveled block','BEVEL');be.width=.055;be.segments=1;bpy.ops.object.modifier_apply(modifier=be.name);template=tmp.data.copy();bpy.data.objects.remove(tmp,do_unlink=True);meshes={}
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
# True 3D stage: deep wall, floor blocks, elevated ledge, columns, inset runes.
cube('Black stage backing',(0,1.15,-.72),(19,5.5,1.2),edge)
for ix in range(-10,11):
 for iy in (-1,0,1,2):
  cube('Walkway stone',(ix+.03*(iy%2),iy*.95,-.25),(0.98,.93,.5),R.choice(stone))
 for j in range(2):cube('Exposed masonry',(ix,-2.0,-.72-j*.55),(.97,.38,.52),R.choice(stone))
# distant architectural walls and stepped columns
cube('Far cavern wall',(0,4.9,3.3),(21,.5,7),brickdark)
for iz in range(0,7):
 for ix in range(-10,11):
  if (ix in (-6,-5,0,1,6,7)) and iz in (1,2,3):continue
  cube('Raised masonry',(ix+(.43 if iz%2 else 0),4.55,iz*.86+.3),(.97,.50,.82),R.choice(stone))
for x in (-7.5,-2.1,3.4,8.3):
 cube('Receding pillar',(x,3.45,2.95),(.68,.95,5.9),stone[3]);cube('Pillar base',(x,3.38,.34),(1.05,1.1,.68),stone[4]);cube('Capital',(x,3.38,5.5),(1.04,1.15,.32),topmat)
 for z in (1.1,2.1,3.1,4.1):cube('Copper clamp',(x,2.97,z),(.77,.10,.14),copper)
for x in (-6.0,0.0,6.0):
 cube('Vault recess',(x,4.20,1.8),(1.75,.25,3.5),edge)
 for i in range(5):cube('Vault grille',(x-.69+i*.345,3.99,1.8),(.08,.15,3.25),iron)
 cube('Lintel',(x,3.87,3.65),(2.2,.65,.38),stone[2])
 for dx in (-1.03,1.03):cube('Arch jamb',(x+dx,3.87,1.75),(.28,.6,3.5),stone[1])
# Torch fixtures, local warm rim illumination, glow geometry.
flames=[]
for x in (-6.6,-1.8,3.7,7.9):
 cube('Torch mounting block',(x,2.72,2.22),(.22,.45,.28),iron);cube('Torch metal stem',(x,2.52,2.6),(.13,.13,.72),copper,rot=(.25,0,0));fl=ball('Ember flame',(x,2.43,2.99),(.13,.13,.25),amber);flames.append(fl);light('Torch local','POINT',(x,2.12,3.0),95,(1,.38,.10),.4)
# Actual raised ledge approached from foreground, then hero jumps up on it.
ledge_x=1.2
cube('Jump ledge',(ledge_x,.64,.48),(1.38,1.66,.96),stone[2]);cube('Ledge cap',(ledge_x,.64,.985),(1.45,1.74,.12),topmat)
for j in range(3):cube('Ledge block seam',(ledge_x-.45+j*.45,-.22,.40),(.41,.12,.68),stone[(j+1)%len(stone)])
# Front edge crystals, accents and rubble (outside character combat lane).
for x in (-7.8,-4.7,5.9,8.0):
 for j in range(3):cube('Crystal cluster',(x+.18*j,1.95,.20+.06*j),(.16,.18,.4+.10*j),cyan,rot=(.2*j,.17*(j-1),0))
for i in range(35):
 x=R.uniform(-10,10);y=R.choice((-1.5,2.65));cube('Small rubble',(x,y,.09),(R.uniform(.08,.23),R.uniform(.08,.22),R.uniform(.06,.16)),R.choice(stone),rot=(0,0,R.random()*pi))
key=light('Large key','AREA',(1,-5,6.5),1050,(.64,.82,1),5);aim(key,(1,0,1));rim=light('Depth rim','AREA',(-1,1.7,5.5),820,(.18,.65,1),4);aim(rim,(0,0,1));fill=light('Warm fill','AREA',(-5,-1.8,4.9),540,(1,.59,.24),3.5);aim(fill,(-2,0,1.3));impact_light=light('Impact light','POINT',(0,-.2,1.2),0,(.18,.8,1),.6)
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
  self.shape_set('grip',[wp(-.19,-.055),wp(.14,-.055),wp(.14,.055),wp(-.19,.055)],.14);self.shape_set('cross',[wp(.12,-.19),wp(.18,-.19),wp(.18,.19),wp(.12,.19)],.145,weapon=='sword')
  if weapon=='hammer':
   self.shape_set('grip',[wp(-.16,-.055),wp(.82,-.055),wp(.82,.055),wp(-.16,.055)],.14)
  self.shape_set('mallet_o',[wp(.66,-.32),wp(1.04,-.32),wp(1.04,.32),wp(.66,.32)],.144,weapon=='hammer');self.shape_set('mallet',[wp(.69,-.29),wp(1.02,-.29),wp(1.02,.29),wp(.69,.29)],.149,weapon=='hammer');self.shape_set('mallet_facet',[wp(.71,-.24),wp(.78,-.24),wp(.78,.24),wp(.71,.24)],.153,weapon=='hammer');self.last_tip=wp(l,0)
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
ROOT_KEYS=[(1,(-4.65,.75,-.68)),(14,(-4.25,1.11,-.68)),(24,(-3.91,.27,-.68)),(27,(-3.88,.14,-.68)),(31,(-3.88,.14,-.68)),(42,(-3.37,0,-.68)),(56,(-2.82,0,-.68)),(70,(-2.28,0,-.68)),(82,(-1.78,.92,-.68)),(91,(-1.4,1.00,-.68)),(106,(-.98,0,-.68)),(122,(-.96,0,-.68)),(126,(-.96,0,-.68)),(136,(-.35,0,-.68)),(161,(.85,0,-.68)),(176,(1.41,0,-.68)),(181,(1.41,0,-.68)),(189,(1.34,0,-.68)),(207,(1.52,0,-.68)),(211,(1.52,0,-.68)),(224,(.30,0,-.68)),(230,(.52,0,-.68)),(239,(1.20,0,-.68)),(247,(1.35,0,-.68)),(252,(1.30,.03,-.68)),(265,(1.24,1.53,-.13)),(282,(1.20,1.045,-.13)),(305,(1.45,1.045,-.13)),(320,(2.20,2.14,-.40)),(335,(2.30,.73,-.68)),(339,(2.30,.73,-.68)),(354,(2.82,0,-.68)),(372,(3.15,0,-.68)),(401,(3.25,0,-.68)),(425,(3.16,0,-.68)),(450,(3.16,0,-.68))]
POSE_KEYS=[(1,'jump'),(13,'jump'),(23,'windup'),(27,'strike'),(31,'strike'),(38,'crouch'),(45,'ready'),(46,'runA'),(53,'runB'),(60,'runA'),(67,'runB'),(72,'crouch'),(77,'jump'),(96,'jump'),(105,'crouch'),(113,'ready'),(118,'windup'),(122,'strike'),(126,'strike'),(135,'runA'),(142,'runB'),(149,'runA'),(156,'runB'),(163,'runA'),(170,'ready'),(177,'windup'),(181,'strike'),(185,'strike'),(193,'block'),(203,'block'),(207,'recoil'),(211,'recoil'),(224,'slide'),(229,'slide'),(243,'slide'),(247,'crouch'),(251,'crouch'),(255,'jump'),(272,'jump'),(282,'crouch'),(291,'ready'),(305,'windup'),(311,'jump'),(325,'windup'),(331,'windup'),(335,'strike'),(339,'strike'),(351,'crouch'),(367,'ready'),(393,'cheer'),(407,'cheer'),(421,'surprise'),(450,'surprise')]
def joints(f):
 for (a,pa),(b,pb) in zip(POSE_KEYS,POSE_KEYS[1:]):
  if f<=b:
   u=ease((f-a)/(b-a));return {k:mixp(P[pa][k],P[pb][k],u) for k in BASE}
 return P[POSE_KEYS[-1][1]]
ANGLE_KEYS=[(1,1.65),(23,2.2),(25,1.15),(27,-.60),(31,-.60),(39,-.8),(70,-.25),(84,1.6),(106,.8),(118,2.4),(120,1.2),(122,.08),(126,.08),(140,-.4),(177,2.3),(179,1.25),(181,.12),(185,.12),(193,1.45),(211,1.75),(239,-.2),(247,.1),(282,1.65),(305,2.35),(331,2.65),(333,1.2),(335,.10),(339,.10),(355,-.7),(373,.6),(393,1.28),(421,.65),(450,.1)]
# 3D mobs: independent block meshes, positioned/rotated each frame.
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
slime=Mob('Emerald slime','slime');guard=Mob('Bone guard','guard');boss=Mob('Basalt golem','golem');mini=Mob('Tiny slime','slime')
# Directional particles and weapon smear: real 3D cubes, no texture overlays.
particle=[]
for j in range(36):particle.append(cube('Impact debris',(0,0,-20),(.1,.1,.1),sparkmat if j<16 else stone[j%len(stone)]))
trail=[poly_obj('Swing smear '+str(i),4,smearmat) for i in range(5)]
# A soft ground-contact ellipse anchors the 2D hero underneath physical floor.
shadow=ball('Hero contact shadow',(0,-.65,.004),(.39,.15,.006),edge)
current_impact=None;camera_log=[];contact_log=[]
IMPACTS={e['frame']:e for e in SPEC['impacts']}
def freeze(f):
 for k,e in IMPACTS.items():
  if 0<=f-k<4:return k,e
 return f,None

def motion(f):
 global CURRENT_F
 CURRENT_F=f;tf,impact=freeze(f);CURRENT_F=tf
 x,z,y=sample(ROOT_KEYS,tf);prev=sample(ROOT_KEYS,max(1,tf-1));vel=(x-prev[0])*FPS;weapon='hammer' if tf>=298 else 'sword';angle=sample(ANGLE_KEYS,tf)
 # Four-frame windup + two-frame fast weapon path around impact, fixed tip contact.
 active=next((e for e in IMPACTS.values() if e['attacker']=='hero' and abs(tf-e['frame'])<=2),None);target_xy=None
 if impact and impact['attacker']=='hero':target_xy=(impact['point'][0],impact['point'][2])
 # Squash on the authored takeoffs and landings. Face stays the same proportions aside from the intentional squash.
 sx=sz=1.
 for k in (42,106,224,282,354):
  q=1-abs(tf-k)/4
  if q>0:sx=1+.22*q;sz=1-.18*q
 for k in (77,255,311):
  q=1-abs(tf-k)/4
  if q>0:sx=1-.12*q;sz=1+.18*q
 emotion='surprise' if tf>=420 or 203<=tf<=228 else 'determined' if tf<367 else 'joy'
 rig.pose(x,z,y,1,joints(tf),sx,sz,vel,weapon,angle,target_xy,emotion)
 if impact and f==impact['frame'] and impact['attacker']=='hero':
  err=math.dist(rig.last_tip,(impact['point'][0],impact['point'][2]));contact_log.append({'frame':f,'target':impact['target'],'blade_tip_error_world':round(err,4)})
 shadow.location=(x,y,.012 if z<.85 or not 260<=tf<=307 else 1.053);shadow.scale=(.39+min(.17,z*.06),.16+min(.06,z*.02),.007)
 # Slime collides at frame 27 then hops off / dissolves into debris.
 sx0=sample([(1,-3.0),(21,-3.06),(27,-3.05),(40,-2.38)],tf);slime.draw(sx0,.12,max(0,.20*sin(pi*clamp((tf-7)/20))),1,hide=tf>39,blink=18<=tf<=20)
 # Bone guard sweeps at frame 85, then takes sword contact at 122.
 gx=sample([(1,.22),(78,.22),(96,.10),(122,.05),(136,.85)],tf);ga=sample([(1,0),(75,0),(87,1),(99,0),(112,.25),(122,0),(135,0)],tf)
 guard.draw(gx,.18,0,.90,ga,clamp((tf-122)/12),hide=tf>135)
 # Golem: physically articulated fists and shield, jump hammer counter shatters after hit.
 bx=sample([(1,3.66),(170,3.66),(185,3.62),(207,3.25),(224,3.6),(239,3.52),(335,3.62),(357,4.02)],tf)
 ba=sample([(1,0),(175,.3),(181,.4),(190,0),(201,.22),(207,1),(219,0),(230,.3),(239,1),(247,0),(325,.25),(335,0),(353,0)],tf)
 boss.draw(bx,.24,0,1.36,ba,clamp((tf-335)/20),hide=tf>354)
 if 231<=tf<=244:
  q=ease((tf-231)/8) if tf<=239 else 1-ease((tf-239)/5);scl=1.36
  for k in ('head','body','hips','eyeL','eyeR','core','shield'):boss.parts[k].location.z-=.24*q
  shoulder=(bx-.44*scl,.24,1.56*scl-.24*q);hand=(lerp(bx-.65*scl,2.55,q),.10,lerp(1.3,.19,q));boss.seg('armL',shoulder,hand,scl);boss.put('fistL',hand,scl,rot=-q*.65)

 mini.draw(sample([(1,5.2),(405,5.2),(420,4.60),(450,3.88)],tf),-.16,.16*max(0,sin((tf-405)*.26)),.42,hide=tf<405)
 # Actual two-frame smears near swings; positions follow weapon wrist/tip.
 for o in trail:o.hide_render=True
 if active and active['frame']-2<=tf<active['frame']:
  tx,tz=rig.last_tip;hx,hh=(x+.15,z+1.3)
  for i,o in enumerate(trail):
   a=i*.13;setpoly(o,[(hx,hh+a),(tx-.12*i,tz+.08*i),(tx+.10,tz+.08*i),(hx+.10,hh+a+.045)],y-.20-i*.001);o.hide_render=False
 # Debris trajectories originate at contact, actual simulated movement across depth.
 recent=None
 for k,e in IMPACTS.items():
  if 0<=f-k<26:recent=(k,e)
 for o in particle:o.hide_render=True
 if recent:
  k,e=recent;q=(f-k)/FPS;px,py,pz=e['point'];
  for j,o in enumerate(particle):
   if j>= (36 if e['target']=='golem_core' else 18):continue
   th=j*2.399+0.7;speed=(.65+(j%6)*.23)*e['strength'];xx=px+sin(th)*speed*q;yy=py+cos(th)*speed*q*.55;zz=max(.04,pz+(1.25+.20*(j%4))*q-2.7*q*q)
   o.location=(xx,yy,zz);sz=(.055+.022*(j%4))*(1-q/.95);o.scale=(max(.008,sz),max(.008,sz),max(.008,sz));o.rotation_euler=(q*4+j,q*3+j,q*2);o.hide_render=False
 # Scene light, one frame flash accent rather than uncomfortable full white screen.
 impact_light.data.energy=0
 if recent:
  k,e=recent;impact_light.location=e['point'];impact_light.data.energy=530*math.exp(-(f-k)/4.3) if f==k else 80*math.exp(-(f-k)/5.0);impact_light.data.color=(.97,.88,.65) if f==k else (.23,.83,1)
 for i,o in enumerate(flames):o.scale=(.12,.12,.23+.025*sin(f*.15+i));o.location.z=2.99+.018*sin(f*.17+i)
 shot=next(q for q in SPEC['shots'] if q['frames'][0]<=f<=q['frames'][1]);a,b=shot['frames'];q=ease((f-a)/max(1,b-a));cx=lerp(*shot['center'],q);zlook=lerp(*shot['look_z'],q);ortho=lerp(*shot['ortho'],q);shake=0
 if recent:
  k,e=recent;shake=.12*e['strength']*math.exp(-(f-k)/6)*sin((f-k)*2.7);cx+=shake;zlook+=shake*.4
 # subtle x-angle gives world depth while keeping the planar character face readable.
 camera.location=(cx-.40,-11.0,zlook+(2.4 if shot['mode']=='LOW_HERO' else 3.3));aim(camera,(cx,0,zlook));camd.ortho_scale=ortho
 m=shot['mood'];rim.data.color=(.20,.62,1) if m in ('teal','climax') else (.86,.19,.17) if m=='danger' else (.24,.56,.71);rim.data.energy=800 if m!='danger' else 660
 camera_log.append({'frame':f,'center':round(cx,4),'ortho':round(ortho,4),'shot':shot['mode'],'hitstop':bool(impact),'flash':f in IMPACTS})
CURRENT_F=1
# Export audio sheet before rendering. Actual impact timestamps derive from same frame as physics.
def audio_sheet():
 ev=[]
 def add(f,name,mat,strength=.65,dur=None):
  if 1<=f<=450:
   a={'time':round((f-1)/FPS,4),'name':name,'actor':'hero','material':mat,'strength':strength,'pan':0}
   if dur:a['duration']=dur
   ev.append(a)
 for f in [43,49,57,64,70,105,137,144,151,158,166,225,282,352,365]:add(f,'step','stone',.48)
 for f in [1,74,250,306]:add(f,'jump','stone',.63)
 for f in [40,105,223,282,354]:add(f,'land','stone',.77)
 add(225,'slide','stone',.64,.72)
 for e in SPEC['impacts']:
  f=e['frame'];w=e['weapon'];tar=e['target'];strength=e['strength']
  add(f-3,'sword_swing' if w=='sword' else 'dodge','metal' if w=='sword' else 'stone',.60)
  add(f,'sword_clash' if tar=='golem_shield' else 'body_hit' if tar in ('hero','slime') else 'wall_hit' if w=='sword' else 'slam','body' if tar in ('hero','slime') else 'metal' if tar=='golem_shield' else 'stone',strength)
  add(f+3,'stone_hit' if tar in ('golem_core','ground') else 'cloth','stone',.26)
 add(298,'cloth','wood',.45);add(406,'jump','stone',.32);add(422,'land','stone',.3)
 ev.sort(key=lambda a:a['time']);return {'duration_seconds':15,'sound_cues':ev,'no_voice':True,'silence_drops_seconds':SPEC['audio']['silence_drops_seconds'],'impacts':[{'time':(f-1)/FPS,'target':e['target']} for f,e in IMPACTS.items()]}
sheet=audio_sheet();(OUT/'Audio-Sheet.json').write_text(json.dumps(sheet,indent=2))
if args.preview:
 for f in (14,27,99,122,181,207,239,282,335,425):
  scene.frame_set(f);motion(f);scene.render.filepath=str(OUT/f'preview_{f:04}.png');bpy.ops.render.render(write_still=True)
elif not args.assemble_only and not args.audio_only:
 for f in range(args.start,args.end+1):
  scene.frame_set(f);motion(f);scene.render.filepath=str(FOLDER/f'frame_{f:04}.png');bpy.ops.render.render(write_still=True)
  if f%30==0:print('ASP_FRAME',f,flush=True)
if not args.assemble_only and not args.audio_only:(OUT/'Motion-QA.json').write_text(json.dumps({'frames_rendered':len(camera_log),'planned_frames':FR,'camera':camera_log,'weapon_contacts':contact_log,'impact_freeze_frames':sum(a['hitstop'] for a in camera_log),'flash_frames':sum(a['flash'] for a in camera_log),'render_engine':scene.render.engine,'resolution':[args.width,args.height]},indent=2))
if args.preview or args.frames_only:sys.exit(0)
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
x=readw(OUT/'foley.wav');rng=np.random.default_rng(72);amb=eq(rng.normal(0,1,len(x)),80,600);amb=fade(amb*amp(-36)/max(rms(amb),1e-8),.2,.2);x+=amb[:,None]*.8
for e in SPEC['impacts']:
 t=np.arange(round(.18*RATE))/RATE;k=round((e['frame']-1)/FPS*RATE);th=np.sin(2*pi*65*t)*np.exp(-t*24)*np.minimum(t/.008,1)*amp(-27);x[k:k+len(th)]+=th[:,None]
x*=min(1,amp(-4)/max(peak(x),1e-8));save_wave(OUT/'mix.wav',x)
if args.audio_only:print('ASP_AUDIO_OK',len(sheet['sound_cues']));sys.exit(0)
subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number','1','-i',str(FOLDER/'frame_%04d.png'),'-i',str(OUT/'mix.wav'),'-frames:v',str(FR),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','144k','-movflags','+faststart',str(OUT/'video.mp4')],check=True)
subprocess.run(['ffmpeg','-v','error','-i',str(OUT/'video.mp4'),'-f','null','-'],check=True)
ff=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(OUT/'video.mp4')],text=True));v=next(s for s in ff['streams'] if s['codec_type']=='video');assert int(v['nb_frames'])==450 and abs(float(ff['format']['duration'])-15)<.1
ff['audio_measure']=measure(OUT/'mix.wav');ff['no_voice']=True;ff['audio_cues']=len(sheet['sound_cues']);ff['human_review']='Frame and decode checks only; audience and listening not mechanically proven.';(OUT/'QA.json').write_text(json.dumps(ff,indent=2));print('ASP_HYBRID_DONE',OUT/'video.mp4',flush=True)
