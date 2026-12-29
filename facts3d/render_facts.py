"""Original low-poly 3D Hindi explainer, Blender 4.3.2. Frame-independent rendering."""
import bpy, math, sys, argparse
from mathutils import Vector
from pathlib import Path
from math import sin, cos, pi
P = argparse.ArgumentParser()
P.add_argument("--start", type=int, default=1)
P.add_argument("--end", type=int, default=1620)
P.add_argument("--out", default="frames")
P.add_argument("--scale", type=int, default=100)
P.add_argument("--samples", type=int, default=32)
P.add_argument("--no-denoise", action="store_true")
P.add_argument("--still", type=int, nargs="*", default=[])
P.add_argument("--blend", default="")
args = P.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
FPS = 30
TOTAL = 1620
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = args.samples
scene.cycles.use_denoising = not args.no_denoise
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = args.scale
scene.render.fps = FPS
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.film_transparent = False
scene.frame_start, scene.frame_end = 1, TOTAL
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.world = bpy.data.worlds.new("Pale sky")
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.065,.19,.36,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value = .32

def mat(name, rgb, rough=.6, metallic=0, emission=0):
    m = bpy.data.materials.new(name); m.diffuse_color = (*rgb,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb,1)
    p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metallic
    if emission:
        p.inputs['Emission Color'].default_value=(*rgb,1)
        p.inputs['Emission Strength'].default_value=emission
    return m
white=mat('Ivory aircraft',(.74,.82,.87),.28,.13)
navy=mat('Deep blue',(.028,.085,.18),.36,.2)
blue=mat('Cerulean',(.045,.37,.74),.38,.12)
glass=mat('Cockpit',(.015,.07,.14),.16,.25)
metal=mat('Machined alloy',(.33,.43,.5),.31,.65)
black=mat('Graphite',(.028,.037,.05))
yellow=mat('Hero gold',(.98,.49,.012),.45)
teal=mat('Friend teal',(.008,.50,.38),.45)
dark=mat('Dark joint',(.035,.058,.078))
eye=mat('Eye porcelain',(.91,.95,.97))
floor=mat('Slate workshop',(.085,.12,.19),.82)
platform=mat('Assembly platform',(.19,.27,.36))
stripe=mat('Safety band',(.94,.48,.045))
runway=mat('Runway asphalt',(.055,.07,.085),.9)
cloud=mat('Soft cloud',(.83,.91,1),.95)
flow_c=mat('Airflow cyan',(.025,.65,1),.3,0,.65)
hot=mat('Engine exhaust', (1,.32,.04),.4,0,.7)
green=mat('Lift vector',(.07,.95,.48),.4,0,.6)
red=mat('Weight vector',(.96,.12,.07),.4,0,.5)
panel=mat('Workshop panels',(.045,.085,.15))
GROUPS={}
def reg(o,g):
    GROUPS.setdefault(g,[]).append(o); return o
def finish(o,name,m,g,parent=None):
    o.name=name
    if m: o.data.materials.append(m)
    if parent: o.parent=parent
    reg(o,g); return o
def empty(name,g,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(name,None); scene.collection.objects.link(o); o.parent=parent; o.location=loc
    return reg(o,g)
def box(name,loc,dim,m,g,parent=None,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object
    o.location=loc; o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    finish(o,name,m,g,parent)
    if bev:
        b=o.modifiers.new('Small machined edges','BEVEL'); b.width=bev; b.segments=1
    return o
def ico(name,loc,r,m,g,parent=None,scale=(1,1,1),sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r); o=bpy.context.object
    o.location=loc; o.scale=scale
    return finish(o,name,m,g,parent)
def cyl(name,loc,r,depth,m,g,parent=None,axis='Z',verts=12,r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r,radius2=r2,depth=depth)
    o=bpy.context.object; o.location=loc
    if axis=='X': o.rotation_euler[1]=pi/2
    elif axis=='Y': o.rotation_euler[0]=pi/2
    return finish(o,name,m,g,parent)
def mesh(name,vs,fs,m,g,parent=None):
    d=bpy.data.meshes.new(name); d.from_pydata(vs,[],fs); d.update()
    o=bpy.data.objects.new(name,d); scene.collection.objects.link(o)
    return finish(o,name,m,g,parent)
def loft(name,rings,m,g,parent=None,n=16,half=False,cap=True):
    """Solid faceted fuselage or open sliced nacelle, longitudinal axis X."""
    angles=[-pi/2+pi*j/n for j in range(n+1)] if half else [2*pi*j/n for j in range(n)]
    # half occupies +Y (far side); camera on -Y sees the machinery.
    vs=[(x,r*cos(a),r*sin(a)) for x,r in rings for a in angles]
    k=len(angles); fs=[]
    for i in range(len(rings)-1):
        for j in range(k-1 if half else k):
            q=(j+1)%k; fs.append((i*k+j,i*k+q,(i+1)*k+q,(i+1)*k+j))
    if cap and not half:
        fs += [tuple(reversed(range(k))),tuple(range((len(rings)-1)*k,len(rings)*k))]
    return mesh(name,vs,fs,m,g,parent)
def wing(name,spans,m,g,parent=None):
    """Each span row = y, leading X, trailing X, z, max thickness.
    Real 3D airfoil cross section; blunt edges subtly chamfered."""
    shape=[(0,.00),(.07,.52),(.23,1),(.45,.82),(.72,.40),(1,0),(.72,-.22),(.40,-.43),(.12,-.36)]
    vs=[]
    for y,lead,trail,z,h in spans:
        vs.extend([(lead+(trail-lead)*u,y,z+h*v) for u,v in shape])
    k=len(shape); fs=[tuple(reversed(range(k)))]
    for i in range(len(spans)-1):
        for j in range(k):
            q=(j+1)%k; fs.append((i*k+j,i*k+q,(i+1)*k+q,(i+1)*k+j))
    fs.append(tuple(range((len(spans)-1)*k,len(spans)*k)))
    return mesh(name,vs,fs,m,g,parent)
def segment(o,a,b,r=None):
    a,b=Vector(a),Vector(b); d=b-a
    o.location=(a+b)*.5
    if d.length>.00001: o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y')
    o.scale.z=max(.0001,d.length)
def rod(name,a,b,r,m,g,p=None):
    o=cyl(name,(0,0,0),r,1,m,g,p,verts=10); segment(o,a,b); return o
def arrow(name,a,b,r,m,g,p=None):
    a,b=Vector(a),Vector(b); d=b-a
    tip=b-d.normalized()*r*4
    shaft=rod(name+' shaft',a,tip,r,m,g,p)
    head=cyl(name+' head',(0,0,0),r*2.7,1,m,g,p,r2=0,verts=12)
    segment(head,tip,b)
    return shaft,head
def tube(name,pts,r,m,g,p=None):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=12
    cu.bevel_depth=r; cu.bevel_resolution=2
    spl=cu.splines.new('POLY'); spl.points.add(len(pts)-1)
    for pt,x in zip(spl.points,pts): pt.co=(*x,1)
    o=bpy.data.objects.new(name,cu); scene.collection.objects.link(o); return finish(o,name,m,g,p)
def mix(a,b,t):
    return Vector(a).lerp(Vector(b),min(1,max(0,t)))
def clamp(x): return max(0,min(1,x))
def smooth(x):
    x=clamp(x); return x*x*(3-2*x)
def ramp(t,a,b): return smooth((t-a)/(b-a))
def ease(t,a,b): 
    q=clamp((t-a)/(b-a)); return 1-(1-q)**3
def visible(g,state):
    for o in GROUPS.get(g,[]): o.hide_render=not state; o.hide_viewport=not state

# Workshop: unmistakably volumetric set, no flat billboards.
box('Workshop floor',(0,0,-.19),(26,25,.3),floor,'studio')
box('Raised assembly deck',(0,0,.00),(13,9,.22),platform,'studio',bev=.08)
for y in (-4.4,4.4):
    for x in range(-6,7):
        box('Hazard stripe',(x,y,.121),(.48,.15,.015),stripe,'studio')
for y in (5.3,-5.3):
    # rear scaffolding only; avoid blocking the near side
    if y < 0: continue
    for x in (-6,-2,2,6):
        box('Support pillar',(x,y,1.6),(.22,.22,3.2),metal,'studio')
        box('Wall module',(x,y+.16,1.8),(3.5,.18,2.6),panel,'studio',bev=.06)
    box('Rear crossbeam',(0,y,3.4),(15,.3,.25),metal,'studio')
# runway / environment
box('Runway',(0,0,-.12),(100,12,.23),runway,'flight')
for x in range(-45,46,5): box('Runway dashes',(x,0,.012),(2.6,.12,.02),white,'flight')
for y in (-5.5,5.5): box('Runway edge',(0,y,.013),(100,.12,.02),white,'flight')
box('Grass terrain',(0,0,-.35),(150,120,.3),mat('Muted grass',(.13,.29,.19)),'flight')
for i in range(14):
    x=-27+(i%7)*9; y=12 if i<7 else -14
    ico('Low-poly hill',(x,y,.2),3.4,mat('Hill'+str(i),(.13+.012*(i%4),.29,.24)), 'flight',scale=(1.6,1.3,.7),sub=1)
cloudgroup='clouds'
for i,(x,y,z) in enumerate([(-8,2,2),(1,8,0),(8,-6,-1),(-5,-6,0),(12,8,4),(17,-1,0)]):
    for j in range(3):
        ico('Faceted cloud',(x+j*1.1,y+.3*sin(j),z+.25*cos(j)),1.35,cloud,cloudgroup,scale=(1.45,1,.6),sub=1)

# Aircraft, +X is nose. Components each have real independent parent.
plane=empty('Aircraft root','plane')
fuselage=empty('Fuselage component','plane',plane)
loft('Fuselage skin',[(-4,.06),(-3.4,.38),(-2.3,.68),(2.35,.68),(3.05,.52),(3.65,.08)],white,'plane',fuselage)
loft('Dark nose cap',[(3.05,.523),(3.35,.32),(3.65,.08)],navy,'plane',fuselage)
# Cockpit and window bands wrap the curved hull instead of floating decals.
for side in (-1,1):
    for i in range(7):
        o=box('Passenger window',(1.73-i*.47,side*.648,.16),(.23,.07,.21),glass,'plane',fuselage,bev=.035)
    o=box('Cockpit glazing',(2.73,side*.51,.28),(.51,.095,.29),glass,'plane',fuselage,bev=.04)
    o.rotation_euler[2]=side*-.16
wings=[]; engines=[]
for s in (-1,1):
    p=empty('Wing '+str(s),'plane',plane); wings.append(p)
    wing('Swept main wing',[(s*.47,1.09,-1.63,-.12,.22),(s*1.5,.75,-1.8,-.07,.17),(s*3.8,-.65,-2.24,.08,.10),(s*4.28,-.88,-2.34,.13,.065)],white,'plane',p)
    wing('Colored wingtip',[(s*3.8,-.65,-2.24,.09,.106),(s*4.28,-.88,-2.34,.14,.07)],blue,'plane',p)
    e=empty('Engine '+str(s),'plane',plane); engines.append(e)
    e.location=(.1,s*1.55,-.65)
    box('Engine mount',(-.18,0,.4),(.6,.24,.6),metal,'plane',e,bev=.06)
    loft('Jet nacelle',[(-.86,.32),(-.68,.43),(.55,.46),(.78,.36)],navy,'plane',e,cap=False)
    cyl('Fan dark cavity',(.48,0,0),.34,.07,dark,'plane',e,axis='X',verts=16)
    cyl('Fan spinner',(.59,0,0),.14,.3,metal,'plane',e,axis='X',r2=.04)
    for j in range(9):
        blade=box('Fan blade',(.55,0,0),(.09,.11,.25),metal,'plane',e,bev=.01)
        a=j*2*pi/9; blade.location=(.55,.22*sin(a),.22*cos(a)); blade.rotation_euler[0]=-a
tail=empty('Tail component','plane',plane)
for s in (-1,1):
    wing('Horizontal stabilizer',[(s*.28,-2.47,-3.76,.20,.1),(s*1.68,-3.05,-4.05,.35,.06)],blue,'plane',tail)
# Vertical fin extrusion via direct mesh.
vs=[(-2.35,-.09,.45),(-3.66,-.09,.35),(-4.02,-.09,1.65),(-3.25,-.09,1.87),
    (-2.35,.09,.45),(-3.66,.09,.35),(-4.02,.09,1.65),(-3.25,.09,1.87)]
mesh('Vertical stabilizer',vs,[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],blue,'plane',tail)
gear=empty('Landing gear','plane',plane)
for x,y in [(2.15,0),(-.65,-.67),(-.65,.67)]:
    rod('Landing strut',(x,y,-.42),(x,y,-.89),.068,metal,'plane',gear)
    for s in (-1,1): cyl('Rubber tire',(x,y+s*.105,-.91),.225,.16,black,'plane',gear,axis='Y')
# Character: all pieces are solid meshes, articulated from planted shoe positions.
class Actor:
    def __init__(self,name,color,g):
        self.g=g; self.root=empty(name,g)
        self.hip=ico(name+' pelvis',(0,0,0),.21,color,g,self.root,scale=(1,.72,.72))
        self.body=box(name+' torso',(0,0,0),(.44,.28,.44),color,g,self.root,bev=.075)
        self.head=ico(name+' faceted head',(0,0,0),.285,color,g,self.root,scale=(1,.91,1.03))
        self.face=empty(name+' face',g,self.root)
        for x in (-.098,.098):
            ico('Eye',(x,-.248,.045),.065,eye,g,self.face,scale=(1,.44,1.1))
            ico('Pupil',(x,-.278,.044),.034,dark,g,self.face,scale=(1,.45,1))
        box('Eyebrow_L',(-.098,-.253,.139),(.1,.026,.026),dark,g,self.face,bev=.008)
        box('Eyebrow_R',(.098,-.253,.139),(.1,.026,.026),dark,g,self.face,bev=.008)
        box('Mouth',(0,-.27,-.075),(.105,.023,.025),dark,g,self.face,bev=.01)
        self.legs=[]; self.arms=[]
        for s in (-1,1):
            self.legs.append([cyl('Thigh',(0,0,0),.085,1,color,g,self.root),
                cyl('Shin',(0,0,0),.069,1,color,g,self.root),
                ico('Knee',(0,0,0),.082,dark,g,self.root),
                box('Solid shoe',(0,0,0),(.205,.34,.13),dark,g,self.root,bev=.03)])
            self.arms.append([cyl('Upper arm',(0,0,0),.065,1,color,g,self.root),
                cyl('Forearm',(0,0,0),.056,1,color,g,self.root),
                ico('Elbow',(0,0,0),.061,dark,g,self.root),
                ico('Hand',(0,0,0),.093,color,g,self.root,scale=(.88,.9,1.1))])
    def pose(self,pos,yaw,t,mode='look',strength=0):
        self.root.location=pos; self.root.rotation_euler[2]=yaw
        w=clamp(strength); crouch=.075*w if mode=='push' else 0
        h=.68-crouch+.012*sin(t*4)
        self.hip.location=(0,0,h); self.body.location=(0,0,h+.27)
        lean=.05*w if mode=='push' else .015*sin(t*3)
        self.body.rotation_euler[0]=lean
        self.head.location=(0,-.025,h+.75); self.face.location=self.head.location
        self.face.rotation_euler[2]=.09*sin(t*2)
        for i,s in enumerate((-1,1)):
            hip=(s*.13,0,h); foot=(s*.16,-.03 if i==0 else .04,.065)
            ankle=(foot[0],foot[1]+.065,.15)
            knee=((hip[0]+ankle[0])*.5,-.115-.15*crouch,(h+.15)*.5)
            a,b,j,shoe=self.legs[i]; segment(a,hip,knee);segment(b,knee,ankle);j.location=knee;shoe.location=foot
            shoulder=(s*.25,0,h+.44)
            if mode=='push':
                hand=(s*.28,-.43*w-.16,h+.23+.08*w)
            elif mode=='control' and i==1:
                hand=(.29,-.36-.185*w,h+.20+.035*w)
            elif mode=='point' and i==1:
                hand=(.53,-.40,h+.57+.13*w)
            elif mode=='celebrate':
                hand=(s*.38,-.12,h+.77+.08*sin(5*t+i))
            elif mode=='react':
                hand=(s*.43,-.17,h+.50)
            else:
                hand=(s*.36,-.11,h+.03+.034*sin(t*3+i))
            elbow=(s*.34,-.13-.12*w,h+.25)
            a,b,j,palm=self.arms[i];segment(a,shoulder,elbow);segment(b,elbow,hand);j.location=elbow;palm.location=hand

hero=Actor('Yellow Hero',yellow,'actors')
friend=Actor('Teal Friend',teal,'actors')
# Controllers are solid physical props. Pressing the top button is readable in close-ups.
buttons=[]
for host in (hero,friend):
    p=host.root
    box('Control base',(.29,-.62,.045),(.29,.34,.09),dark,'controls',p,bev=.025)
    box('Control column',(.29,-.62,.385),(.15,.19,.67),metal,'controls',p,bev=.022)
    box('Control housing',(.29,-.62,.77),(.32,.28,.15),navy,'controls',p,bev=.025)
    buttons.append(cyl('Assembly button',(.29,-.545,.862),.082,.035,green,'controls',p,verts=12))


# Engine cutaway, enlarged physical model. Far-side skin is intentionally removed.
engine=empty('Cutaway model','engine')
loft('Open half nacelle',[(-2,.65),(-1.72,.98),(1.55,1.06),(2,.76)],navy,'engine',engine,n=18,half=True,cap=False)
# paired rings and shaft show depth
# model rests on stands; geometry built in local coordinates
for x,r in [(1.46,.82),(.25,.66),(-.65,.55),(-1.38,.52)]:
    rotor=empty('Rotor at '+str(x),'engine',engine,loc=(x,0,0))
    cyl('Rotor hub',(0,0,0),r*.22,.30,metal,'engine',rotor,axis='X')
    for j in range(10):
        a=j*2*pi/10
        blade=box('Solid angled fan blade',(0,r*.6*sin(a),r*.6*cos(a)),(.16,r*.20,r*.70),metal,'engine',rotor,bev=.026)
        blade.rotation_euler[0]=-a
    if x==1.46: main_rotor=rotor
    if x==.25: comp_rotor=rotor
    if x==-.65: turb_rotor=rotor
    if x==-1.38: rear_rotor=rotor
rod('Internal axis',(-1.86,0,0),(1.82,0,0),.13,metal,'engine',engine)
engine.location=(0,0,1.45)
for x in (-1.25,1.25): box('Cutaway pedestal',(x,.2,.34),(.42,.7,.44),metal,'engine',bev=.04)
# airflow 3D tubes and moving particles
flow_dots=[]
def path_flow(group,points,m,phase,rad=.036):
    tube('Volumetric flow strand',points,rad,m,group)
    end=Vector(points[-1]); prev=Vector(points[-3]); d=(end-prev).normalized()
    arrow('Flow tip',end-d*.21,end+d*.12,rad*1.1,m,group)
    for k in range(2):
        p=ico('Traveling flow pulse',points[0],rad*2.15,m,group,sub=1)
        flow_dots.append((p,points,phase+k*.5,group))
# Hot stage is a schematic combustion region, not a working engine simulation.
for j in range(8):
    a=-pi/2+pi*j/7
    ico('Combustion chamber glow',(-.24,.53*cos(a),.53*sin(a)),.18,hot,'engine',engine,scale=(1.7,.67,.67),sub=1)
for j,z in enumerate([1.03,1.47,1.91]):
    inlet=[(3.3-3.45*k/24,-.14-.13*cos(k/24*pi),z+.08*sin(k/24*pi)) for k in range(25)]
    exhaust=[(-.20-3.1*k/24,-.25,z+.04*sin(k/24*pi)) for k in range(25)]
    path_flow('engineflow',inlet,flow_c,j*.16,.022)
    path_flow('engineflow',exhaust,hot,j*.16,.025)
# Wing cutaway: model has genuine thickness and the airflow deflects downward.
wingdemo=empty('Model wing','wingdemo')
wing('Enlarged solid airfoil',[(-.82,1.8,-1.9,1.55,.43),(.82,1.8,-1.9,1.55,.43)],white,'wingdemo',wingdemo)
box('Cutaway stand',(0,.35,.65),(.4,.47,1.05),metal,'wingdemo',bev=.035)
for j in range(5):
    z=2.23+j*.29
    pts=[]
    for k in range(51):
        q=k/50; x=3.6-7.2*q
        zz=z+.45*math.exp(-((x-.65)/1.45)**2)-.48*smooth((q-.60)/.4)
        pts.append((x,-.86+(j%2)*.25,zz))
    path_flow('wingflow',pts,flow_c,j*.18,.032)
for j in range(3):
    pts=[]
    for k in range(51):
        q=k/50; x=3.6-7.2*q; z=1.2-j*.28-.14*math.exp(-((x-.1)/1.25)**2)-.42*smooth((q-.58)/.42)
        pts.append((x,-.91+(j%2)*.18,z))
    path_flow('wingflow',pts,flow_c,j*.29,.03)
arrow('Upward lift',(0,-1.02,1.85),(0,-1.02,3.95),.09,green,'lift')
arrow('Downward airflow',(-2.25,-1.05,1.52),(-3.1,-1.05,.5),.065,flow_c,'lift')
for s in (-1,1):
    for j in range(3):
        p=[(1.3-4.9*k/22,s*(2.0+.48*j),.45-.28*(k/22)**2) for k in range(23)]
        tube('In-flight volumetric wind trail',p,.024,flow_c,'flightflow',plane)
        end=Vector(p[-1]);arrow('In-flight airflow arrow',end+Vector((.28,0,.02)),end,.028,flow_c,'flightflow',plane)
# Lighting: directional shadows and contrast for shape readability.
def light(name,loc,power,size,color,target=(0,0,1)):
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Key',(4,-6,9),1700,5,(1,.91,.79))
light('Fill',(-6,-3,5),700,5,(.57,.78,1))
light('Rim',(-2,7,7),1550,4,(.63,.83,1))
d=bpy.data.lights.new('Sun','SUN');d.energy=.8;d.angle=.16
o=bpy.data.objects.new('Sun',d);scene.collection.objects.link(o);o.rotation_euler=(.5,-.5,-.5)
cam_data=bpy.data.cameras.new('Cinema camera');cam=bpy.data.objects.new('Cinema camera',cam_data);scene.collection.objects.link(cam);scene.camera=cam
cam_data.lens=34;cam_data.clip_end=220
def camera(pos,target,lens,t,impact=0):
    # Short decaying shake at impacts; no continuous camera nausea.
    shake=impact
    cam.location=Vector(pos)+Vector((sin(t*83),cos(t*71),sin(t*99)))*.12*shake
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.rotation_euler.rotate_axis('Z',.020*shake*sin(t*83))
    cam_data.lens=lens
def pulse(t,*times):
    return max([max(0,1-abs(t-x)/.22)**2 for x in times]+[0])
def path_sample(points,q):
    z=(len(points)-1)*(q%1);i=min(len(points)-2,int(z));return mix(points[i],points[i+1],z-i)
def frame(f):
    scene.frame_set(f); t=(f-1)/FPS
    mode='studio' if t<36 else 'flight'
    for g in GROUPS: visible(g,False)
    visible('studio',t<36);visible('flight',36<=t<47);visible('clouds',t>=47)
    visible('plane',t<15 or t>=36);visible('flightflow',41.2<=t<47)
    visible('actors',t<15 or 24<=t<36);visible('controls',3<=t<15)
    visible('engine',15<=t<24);visible('engineflow',16<=t<24)
    visible('wingdemo',24<=t<36);visible('wingflow',25<=t<36);visible('lift',29<=t<36)
    plane.location=(0,0,1.26);plane.rotation_euler=(0,0,0);gear.scale=(1,1,1);fuselage.location=(0,0,0)
    for i,s in enumerate((-1,1)):
        wings[i].location=(0,0,0);engines[i].location=(.1,s*1.55,-.65)
    tail.location=(0,0,0)
    hero.root.scale=(1,1,1);friend.root.scale=(1,1,1)
    hero.pose((1.75,-2.8,.115),-.2,t,'look')
    friend.pose((-1.65,-2.9,.115),.2,t,'look')
    if t<3:
        # Close hook: whole aircraft visible from a narrow, foreshortened angle.
        q=ramp(t,.5,2.65)
        camera(mix((.25,-8.9,3.55),(8.6,-12.7,6.3),q),mix((.42,-2.9,1.30),(0,-.2,1.35),q),29-q,t,pulse(t,.12))
        hero.pose((1.02,-3.63,.115),.25,t,'point',.8);friend.pose((-.27,-3.71,.115),-.1,t,'react')
    elif t<15:
        # Exploded assembly. Each part starts in a physical staging location.
        q=ease(t,3,5.3);fuselage.location=(0,0,(1-q)*1.35)
        for i,s in enumerate((-1,1)):
            q=ramp(t,5.2+i*.40,8.2+i*.40)
            wings[i].location=(0,s*2.4*(1-q),.95*(1-q))
            q=ramp(t,8.1+i*.38,11.0+i*.38)
            engines[i].location=(.1+1.35*(1-q),s*(1.55+1.35*(1-q)),-.65+.43*(1-q))
        q=ramp(t,11.1,14);tail.location=(-2.3*(1-q),0,1.15*(1-q))
        if t<5.2:
            camera(mix((6.8,-9.8,5.2),(6.1,-8.8,4.7),ramp(t,3,5.2)),(.4,0,1.4),29,t,pulse(t,5.2))
        elif t<8.8:
            camera(mix((7.0,-13.3,6.9),(6.1,-12.1,5.9),ramp(t,5.2,8.8)),(0,0,1.65),25,t,pulse(t,8.2,8.6))
        elif t<11.6:
            camera(mix((4.5,-6.8,3.1),(4.0,-6.1,3.0),ramp(t,8.8,11.6)),(.3,-1.0,.85),31,t,pulse(t,11,11.38))
        else:
            camera(mix((-6.8,-8.0,4.4),(-5.8,-7.1,4.2),ramp(t,11.6,15)),(-1.75,0,1.35),31,t,pulse(t,14))
        # Feet stay on deck; arms demonstrate/guide the pieces instead of sliding.
        # Pre-press then hold while assembly mechanisms slide components.
        def press(t,beats):
            return max([ramp(t,k-.32,k)* (1-ramp(t,k+.65,k+1.05)) for k in beats]+[0])
        hpress=press(t,[3.3,5.3,8.3]);fpress=press(t,[5.7,8.7,11.3])
        hero.pose((1.72,-3.2,.115),.16,t,'control',hpress)
        friend.pose((-2.77,-3.65,.115),-.18,t,'control',fpress)
        for b,w in zip(buttons,(hpress,fpress)): b.location.z=.862-.018*w
    elif t<24:
        q=ease(t,15,16.5);engine.scale=(1,1,1);engine.rotation_euler=(0,0,0)
        for j,rot in enumerate((main_rotor,comp_rotor,turb_rotor,rear_rotor)):
            rot.rotation_euler[0]=t*(7.3+j*3.0)
        if t<19.5:
            camera(mix((5.6,-7.9,4.2),(4.7,-7.0,3.65),q),(0,0,1.55),36,t,pulse(t,15.1,16.0))
        else:
            q2=ramp(t,19.5,24)
            camera(mix((-4.4,-7.9,3.7),(-3.5,-7.6,3.45),q2),(-.2,0,1.55),35,t,pulse(t,19.5))
    elif t<36:
        q=ramp(t,24,26)
        camera(mix((1.7,-10.6,3.4),(.9,-10.2,3.0),q),(0,-.2,1.95),30,t,pulse(t,24.1,29))
        hero.root.scale=(1.22,1.22,1.22);friend.root.scale=(1.22,1.22,1.22)
        hero.pose((1.4,-1.5,.115),.25,t,'point',.8)
        friend.pose((-1.4,-1.5,.115),-.25,t,'react' if t<29 else 'celebrate')
    elif t<47:
        # Camera tracks world-space airplane. Squared speed-up, then lift-off and climb.
        q=clamp((t-36)/11); x=-15+30*q*q
        rise=5.4*ramp(t,41,46.8)
        plane.location=(x,0,1.145+rise)
        plane.rotation_euler[1]=-.17*ramp(t,40.8,42.3)+.09*ramp(t,45,46.8)
        # Gear retracts only after airborne.
        gr=ramp(t,43.4,45.1);gear.scale=(1-gr*.97,1-gr*.97,1-gr*.97)
        pos=Vector((x+9.2,-13.2,5.4+rise))
        camera(pos,(x+.2,0,1.1+rise),28,t,pulse(t,41.2))
    else:
        q=ramp(t,47,54); plane.location=(0,0,5.0+.65*q)
        plane.rotation_euler[0]=.10*sin(q*pi);plane.rotation_euler[1]=-.09
        gear.scale=(.03,.03,.03)
        camera(mix((9.5,-13.7,9.1),(8.8,-12.5,8.8),q),(0,0,5.3),29,t,pulse(t,47.1))
    for o,pts,phase,g in flow_dots:
        o.location=path_sample(pts,t*.66+phase)
    bpy.context.view_layer.update()

out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
frames=args.still or list(range(max(1,args.start),min(args.end,TOTAL)+1))
if not frames or any(f<1 or f>TOTAL for f in frames): raise ValueError('Frame range outside 1..1620')
if args.blend:
    frame(frames[0]);bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.blend).absolute()))
for f in frames:
    frame(f);scene.render.filepath=str((out/f'{f:06d}.png').absolute())
    bpy.ops.render.render(write_still=True)
