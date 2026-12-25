"""Private, individually scripted ability/action trials for the ASP guest library.
No reference video or image pixels. Each ability changes a visible practice prop.
Tests geometry, staging, timing and recorded foley only, not subjective final quality.
"""
from pathlib import Path
import argparse, json, math, random, subprocess
from functools import lru_cache
from PIL import Image,ImageDraw
from gesture_helpers import * # math helpers and constant stage dimensions
from guest_joint_rig import draw_guest, DESIGNS,ABILITY_INFO
from combat_pose_rig import sample,draw_actor,blade
from v4_assets import tile,tint
W,H,FPS,DUR=540,960,30,4.8
FLOOR=690;HEIGHT=235;IMPACT=2.40
# individually authored scenarios. "contact" target where visible outcome occurs.
TRIALS={
 'yellow_hero':('Sword strike','sword','bronze gong','steel'),
 'sonic':('Spin dash','spin','wooden barrier','wood'),
 'spongebob':('Karate chop','hand','training paddle','wood'),
 'tom':('Mallet swing','mallet','wooden bell lever','wood'),
 'naruto':('Blue energy sphere','sphere','energy receiver','digital'),
 'goku':('Energy beam','beam','energy receiver','digital'),
 'pikachu':('Cheek lightning','electric','unlit lamp','electric'),
 'oggy':('Fly swatter','swatter','practice target','wood'),
 'shinchan':('Karate kick','foot','foam practice target','cloth'),
 'ben10':('Glowing watch','watch','scan gate','digital'),
 'doraemon':('Air cannon','air','light block stack','wood'),
 'motu':('Power punch','punch','practice spring target','wood'),
 'patlu':('Staff lever','staff','mechanical lever','wood'),
 'chhota_bheem':('Golden shockwave','shock','stone latch','wood')
}
def ease(a,b,t):return smooth(clip((t-a)/(b-a)))
def mix(a,b,u):return a+(b-a)*u
def line(d,pts,c,w):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=w,joint='curve')
def disc(d,p,r,c,edge=None,w=2):
 x,y=p;d.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=edge,width=w)
def norm(p,q):
 dx=q[0]-p[0];dy=q[1]-p[1];h=max(.001,math.hypot(dx,dy));return dx/h,dy/h
def positioned(p,ang,dist):return p[0]+dist*math.cos(ang),p[1]+dist*math.sin(ang)
def color_for(kind):
 return {'electric':'#fff080','sphere':'#87e3ec','beam':'#83dfff','watch':'#a4ed8a','air':'#c7eced','punch':'#f7b06d','shock':'#ffd25e','spin':'#87d6ef'}.get(kind,'#fbc77f')
@lru_cache(maxsize=1)
def background():
 im=Image.new('RGB',(W,H),'#253845');d=ImageDraw.Draw(im);r=random.Random(155)
 for yy in range(0,FLOOR,36):
  for xx in range(-40,W,60):im.paste(tile(tint((49,67,81),r.uniform(.77,1.12)),r.randrange(19),'stone',60).resize((60,36)),(xx+(30 if yy//36%2 else 0),yy))
 for x in (20,520):
  d.rectangle((x-17,115,x+17,FLOOR),fill='#4b6270',outline='#253844',width=3)
 for x in (105,275,440):
  d.rounded_rectangle((x-34,230,x+34,430),radius=22,fill='#243d4a',outline='#7c93a0',width=4)
  d.line((x-22,410,x+22,410),fill='#a69377',width=4)
 for yy in range(FLOOR,H,42):
  for xx in range(0,W,42):im.paste(tile(tint((67,83,76),r.uniform(.8,1.1)),r.randrange(17),'stone',42),(xx,yy))
 d.rectangle((0,FLOOR,W,FLOOR+7),fill='#9dad8f');d.rectangle((0,FLOOR+7,W,FLOOR+12),fill='#395248')
 # high contrast platform, with darker lower detail to keep focus on the characters
 for yy in range(FLOOR+25,H):
  fade=.32*clip((yy-FLOOR)/200);im.paste(Image.blend(im.crop((0,yy,W,yy+1)),Image.new('RGB',(W,1),'#1a2b34'),fade),(0,yy))
 return im
def weapon_vector(kind,t):
 # angled anticipation -> contact -> follow-through. Angles relative to forward axis.
 a=-1.10 if kind in ('mallet','swatter','staff') else -1.04
 if t<1.95:return -1.0
 if t<IMPACT:return mix(a,0,ease(1.95,IMPACT,t))
 if t<2.72:return mix(0,.52,ease(IMPACT,2.72,t))
 return mix(.52,-.65,ease(2.72,3.2,t))
LENGTH={'sword':94,'mallet':77,'swatter':82,'staff':85}
# group-based actual poses, not frames of a pasted picture
def actor_pose(name,t):
 kind=TRIALS[name][1]
 if kind=='spin':
  # anticipation, roll, contact, recoil, recovery.
  if t<.95:return 110+72*ease(0,.95,t),'RUN','RUN',0
  if t<1.52:return 182,'BRACE','CHARGE',ease(.95,1.52,t)
  if t<2.4:return mix(182,307,ease(1.52,2.4,t)),'SPIN','SPIN',0
  if t<2.9:return mix(307,389,ease(2.4,2.9,t)),'SPIN','BRACE',ease(2.4,2.9,t)
  return 389,'IDLE','CHEER',ease(3.05,3.55,t)
 if t<1.05:return 112+72*ease(0,1.05,t),'WALK','RUN',ease(.1,.68,t)
 if t<1.55:return 184,'RUN','BRACE',ease(1.05,1.55,t)
 if t<1.95:return 184,'BRACE','CHARGE',ease(1.55,1.95,t)
 if t<=IMPACT:return 184+53*ease(1.95,IMPACT,t),'CHARGE','ATTACK',ease(1.95,IMPACT,t)
 if t<2.67:return 237,'ATTACK','ATTACK',0
 if t<3.08:return 237-20*ease(2.67,3.08,t),'ATTACK','IDLE',ease(2.67,3.08,t)
 return 217,'IDLE','CHEER',ease(3.08,3.65,t)
def actor_y(name,t):
 if name=='sonic' and 1.52<t<2.9:return FLOOR-45*math.sin(math.pi*ease(1.52,2.90,t))
 return FLOOR
def hero_state(t):
 x,p,q,u=actor_pose('yellow_hero',t)
 names={'WALK':'runA','RUN':'runB','BRACE':'block','CHARGE':'wind','ATTACK':'cut','IDLE':'guard','TALK':'guard','CHEER':'guard'}
 a,b=names[p],names[q];st=sample([(0,x,FLOOR,a,1,-.8,0),(1,x,FLOOR,b,1,-.8,0)],u)
 if q=='CHEER':
  ps=list(st[4]);sh=ps[1];targets=[(sh[0]-22,sh[1]-13),(sh[0]-31,sh[1]-35),(sh[0]+22,sh[1]-13),(sh[0]+31,sh[1]-35)]
  for idx,tgt in zip((3,4,5,6),targets):ps[idx]=(mix(ps[idx][0],tgt[0],u),mix(ps[idx][1],tgt[1],u))
  st=(*st[:4],ps,st[5])
 return st
def trial_steps(name,t,phase_only=False):
 # Use distance, not wall clock, for a stable stance foot; actor is stationary
 # after entry / anticipation, so applying gait outside this interval is wrong.
 if not 0<=t<1.05 or name=='pikachu':return None
 x,*_=actor_pose(name,t);dist=x-112
 if name=='sonic':dist=x-110
 d=DESIGNS.get(name)
 stride=45. if d is None else max(26,min(58,HEIGHT*d.leglen/(d.torso+d.leglen+d.headh+12)*.86))
 stance=.56;targets=[];phases=[]
 root0=110 if name=='sonic' else 112;extent=72
 for j in range(2):
  ph=(dist/stride+j*.5)%1;start=dist-ph*stride;phases.append(ph)
  a=root0+clip(start+stance*.5*stride,0,extent)+(j*2-1)*3
  b=root0+clip(start+stride+stance*.5*stride,0,extent)+(j*2-1)*3
  if ph<stance:tx,ty=a,FLOOR-8
  else:
   q=(ph-stance)/(1-stance);tx,ty=mix(a,b,smooth(q)),FLOOR-8-11*math.sin(math.pi*q)
  targets.append((tx,ty))
 return phases if phase_only else targets
def get_anchors(name,t,im=None):
 if im is None:im=Image.new('RGBA',(1,1))
 x,p,q,u=actor_pose(name,t)
 if name=='yellow_hero':
  # Original rig scaled in a separate world-coordinate layer, preserving its face.
  small=Image.new('RGBA',(250,240));d=ImageDraw.Draw(small);st=hero_state(t);parts=[(a-st[0]+100,b-FLOOR+180) for a,b in st[4]]
  feet=trial_steps(name,t)
  if feet:
   hip=parts[0]
   for j,target in enumerate(feet):
    dst=((target[0]-x)/1.75+100,(target[1]-FLOOR)/1.75+180)
    dx,dy=dst[0]-hip[0],dst[1]-hip[1];D=max(.001,math.hypot(dx,dy));d0=min(51.99,D);L1,L2=25,27;ux,uy=dx/D,dy/D;m=(L1*L1-L2*L2+d0*d0)/(2*d0);bnd=math.sqrt(max(0,L1*L1-m*m))
    parts[7+2*j]=(hip[0]+ux*m+uy*bnd,hip[1]+uy*m-ux*bnd);parts[8+2*j]=(hip[0]+ux*d0,hip[1]+uy*d0)
  st=(100,180,1,st[3],parts,st[5]);draw_actor(d,st,True,0,weapon=False)
  sc=1.75;img=small.resize((round(small.width*sc),round(small.height*sc)),Image.Resampling.LANCZOS);origin=(round(x-100*sc),round(FLOOR-180*sc));im.paste(img,origin,img)
  world=lambda a:(a[0]*sc+origin[0],a[1]*sc+origin[1])
  return {'hand':world(parts[6]),'far_hand':world(parts[4]),'head':world(parts[2]),'near_foot':world(parts[10]),'far_foot':world(parts[8]),'hip':world(parts[0])}
 # The contact trials avoid arbitrary whole-sprite motion: the actor approaches with
 # independent cyclic limbs, then uses a fixed planted stance for the ability.
 target=None
 if name=='ben10' and 1.62<t<2.75:
  preview=draw_guest(Image.new('RGBA',(1,1)),name,x,actor_y(name,t),1,p,q,u,t,height=HEIGHT)
  hx,hy=preview['hand'];target=(hx-12,hy+2)
 return draw_guest(im,name,x,actor_y(name,t),1,p,q,u,t,height=HEIGHT,ability=(name=='sonic' and 1.52<t<2.9),far_hand_target=target,foot_targets=trial_steps(name,t))
def center_of_target(name):
 kind=TRIALS[name][1];a=get_anchors(name,IMPACT)
 if kind in LENGTH:return positioned(a['hand'],0,LENGTH[kind])
 if kind=='hand':return (a['hand'][0]+7,a['hand'][1])
 if kind=='foot':return (a['near_foot'][0]+7,a['near_foot'][1])
 if kind=='spin':return (384,FLOOR-85)
 if kind in ('punch','shock'):return (a['hand'][0]+28,a['hand'][1]-2)
 if kind=='electric':return (430,FLOOR-142)
 if kind=='watch':return (430,FLOOR-125)
 if kind=='air':return (435,FLOOR-115)
 if kind=='sphere':return (a['hand'][0]+42,a['hand'][1])
 return (452,FLOOR-145)
def target_prop(d,name,pt,t):
 kind=TRIALS[name][1];x,y=pt;q=ease(IMPACT,2.76,t);state=t>=IMPACT
 # Physical result visible; each trial tests a concrete target rather than free floating FX.
 if kind=='electric':
  d.rectangle((x-15,y+25,x+15,FLOOR),fill='#465960',outline='#20333d',width=3)
  d.rounded_rectangle((x-20,y-21,x+20,y+21),radius=8,fill='#ffe9a2' if state else '#43565f',outline='#273741',width=4)
  if state:
   for i in range(8):
    a=i*math.tau/8;line(d,[positioned(pt,a,26),positioned(pt,a,37)],'#fff3b0',3)
 elif kind=='watch':
  h=182-145*q;d.rectangle((x-27,FLOOR-200,x+27,FLOOR),outline='#7c8e8c',width=6)
  for yy in range(0,int(h),24):d.rectangle((x-21,FLOOR-195+yy,x+21,FLOOR-185+yy),fill='#8e9d95',outline='#35484e',width=2)
  disc(d,(x,y),10,'#97e9a1' if state else '#b16d65','#283a40')
 elif kind in ('beam','sphere'):
  d.rectangle((x-14,y+20,x+14,FLOOR),fill='#536b6c',outline='#273b41',width=3)
  disc(d,pt,25,'#80e4e7' if state else '#657c8d','#b3dddd',4);disc(d,pt,13,'#d8ffff' if state else '#314d60')
  if state:
   for j in range(6):line(d,[positioned(pt,j*math.tau/6,28),positioned(pt,j*math.tau/6,35+4*math.sin(t*10+j))],'#a0eff2',2)
 elif kind=='air':
  # Stack rests on a visible fixed table; gust slides it along the surface.
  d.line((x-22,y+13,x+12,y+13),fill='#7b826c',width=9);d.line((x-16,y+13,x-16,FLOOR),fill='#687b76',width=7)
  for i in range(3):
   xx=x-8+q*(30+i*12);yy=y-i*22+q*(i*16+24);d.rectangle((xx-10,yy-10,xx+10,yy+10),fill='#bc9971',outline='#5d5048',width=3)
 elif kind=='spin':
  if not state:
   for yy in range(FLOOR-145,FLOOR,37):d.rectangle((x,yy,x+41,yy+36),fill='#a37d56',outline='#624829',width=3)
  else:
   for i in range(8):
    r=random.Random(i+37);xx=x+q*r.uniform(-50,70);yy=FLOOR-100+q*r.uniform(30,95);d.rectangle((xx-5,yy-5,xx+8,yy+9),fill='#ad835b',outline='#6e5040')
 elif kind=='sword':
  d.line((x+35,y-20,x+35,FLOOR),fill='#b5af91',width=5)
  xx=x+26+15*q;yy=y+3+5*math.sin(t*24)*q
  disc(d,(xx,yy),25,'#bda16a','#574936',3);disc(d,(xx,yy),7,'#f1d9a1','#67573e')
 elif kind=='staff':
  d.rectangle((x+10,y+20,x+29,FLOOR),fill='#73776c',outline='#394a48',width=3)
  end=(x+12+q*32,y+30*q);line(d,[(x+19,y+32),end],'#ceab76',8);disc(d,end,10,'#92e1be' if state else '#e0a760','#35474c')
 else:
  # Practice pad recoils visibly, attached to its spring/pedestal. No real victims.
  d.line((x+16,y+26,x+16,FLOOR),fill='#7f8e83',width=9)
  xx=x+17+q*38*math.exp(-max(0,t-2.76)*2.0);yy=y+4*q*math.sin(15*t)
  d.rounded_rectangle((xx-18,yy-27,xx+18,yy+27),radius=7,fill='#cb9e68' if not state else '#a2cc91',outline='#51483c',width=4)
  d.line((xx-11,yy-13,xx+10,yy-13),fill='#b38051',width=3)
def weapon(d,kind,h,t):
 ang=weapon_vector(kind,t);end=positioned(h,ang,LENGTH[kind]);ux,uy=norm(h,end);nx,ny=-uy,ux
 if kind=='sword':
  start=positioned(h,ang,18);line(d,[h,start],'#725343',9);line(d,[(start[0]-nx*13,start[1]-ny*13),(start[0]+nx*13,start[1]+ny*13)],'#c5ac80',5)
  d.polygon([start,(end[0]-ux*11+nx*6,end[1]-uy*11+ny*6),end,(end[0]-ux*11-nx*6,end[1]-uy*11-ny*6)],fill='#76d8e2',outline='#254650',width=2);line(d,[start,end],'#d8fbec',2)
 else:
  line(d,[h,end],'#372c2a',12 if kind=='mallet' else 8);line(d,[h,end],'#bf8d57',8 if kind=='mallet' else 5)
  if kind=='mallet':
   r=29;q0=positioned(end,ang,-30);d.polygon([(q0[0]+nx*r,q0[1]+ny*r),(q0[0]-nx*r,q0[1]-ny*r),(end[0]-nx*r,end[1]-ny*r),(end[0]+nx*r,end[1]+ny*r)],fill='#bb8951',outline='#654728',width=3);line(d,[(q0[0]+nx*(r-4),q0[1]+ny*(r-4)),(end[0]+nx*(r-4),end[1]+ny*(r-4))],'#e2ba7f',4)
  elif kind=='swatter':
   face=positioned(end,ang,-16)
   d.rounded_rectangle((face[0]-16,face[1]-26,face[0]+16,face[1]+26),radius=6,fill='#f7d86e',outline='#65523c',width=3)
   for i in (-9,0,9):
    for j in (-15,-5,5,15):disc(d,(face[0]+i,face[1]+j),2.7,'#b58a52')
 return end
def effect(d,name,h,head,pt,t):
 kind=TRIALS[name][1]
 if kind in LENGTH:
  return weapon(d,kind,h,t) if 1.46<t<3.30 else h
 if kind not in ('beam','sphere','electric','watch','air','punch','shock'):return h
 if t<1.63 or t>2.89:return h
 c=color_for(kind);target=pt;u=ease(2.11,IMPACT,t)
 src=(head[0]+19,head[1]+12) if kind=='electric' else h
 if kind=='watch':
  src=(h[0]-6,h[1]-5)
  for r in (9,17,26):d.ellipse((src[0]-r,src[1]-r,src[0]+r,src[1]+r),outline=c,width=3)
  if t>=2.11:line(d,[src,(mix(src[0],pt[0],u),mix(src[1],pt[1],u))],c,4)
  return (mix(src[0],pt[0],u),mix(src[1],pt[1],u))
 if kind=='sphere':
  loc=(mix(src[0],pt[0],u),mix(src[1],pt[1],u));rad=24+3*math.sin(t*17);disc(d,loc,rad,'#78ddeb','#e7ffff',3)
  for i in range(3):
   a=t*12+i*math.tau/3;pts=[positioned(loc,a+j*.22,rad*(1-j/13)) for j in range(12)];line(d,pts,'#e9ffff',3)
  return loc
 if kind=='beam':
  if t<2.11:disc(d,src,14+5*math.sin(t*13),'#a8e8f1','#e6ffff',3);return src
  end=(mix(src[0],pt[0],u),mix(src[1],pt[1],u));ux,uy=norm(src,end);nx,ny=-uy,ux
  d.polygon([(src[0]+nx*10,src[1]+ny*10),(end[0]+nx*16,end[1]+ny*16),(end[0]-nx*16,end[1]-ny*16),(src[0]-nx*10,src[1]-ny*10)],fill='#74cee9',outline='#b0faff',width=3);line(d,[src,end],'#e7ffff',7);return end
 if kind=='electric':
  if t<2.11:disc(d,src,7+2*math.sin(t*12),c,'#d99f47',2);return src
  end=(mix(src[0],pt[0],u),mix(src[1],pt[1],u));r=random.Random(round(t*15))
  pts=[src]+[(mix(src[0],end[0],j/5),mix(src[1],end[1],j/5)+r.randint(-11,11)) for j in range(1,5)]+[end]
  line(d,pts,'#d9a54b',7);line(d,pts,c,3);return end
 if kind=='air':
  # Actual visible cannon outlet attached to the hand, with air rings travelling.
  d.rounded_rectangle((src[0],src[1]-13,src[0]+40,src[1]+13),radius=6,fill='#a6c4ca',outline='#243e45',width=3);disc(d,(src[0]+36,src[1]),11,'#456b76','#c7e6ea',3)
  head0=(src[0]+36,src[1]);end=(mix(head0[0],pt[0],u),mix(head0[1],pt[1],u))
  if t>=2.11:
   for j in range(3):
    q=clip(u-j*.18);xx=mix(head0[0],pt[0],q);yy=mix(head0[1],pt[1],q);d.ellipse((xx-7,yy-20,xx+7,yy+20),outline=c,width=3)
  return end
 # power punch / golden shockwave—physical punch plus outward wave to a practice prop.
 end=(mix(src[0],pt[0],u),mix(src[1],pt[1],u))
 for j in range(3):
  q=clip(u-j*.18);xx=mix(src[0],pt[0],q);yy=mix(src[1],pt[1],q);rx=13+(7 if kind=='shock' else 0);ry=24+(14 if kind=='shock' else 0);d.arc((xx-rx,yy-ry,xx+rx,yy+ry),-90,90,fill=c,width=5)
 return end
def render_trial(name,t,target=None):
 im=background().convert('RGBA');d=ImageDraw.Draw(im);target=target or center_of_target(name)
 target_prop(d,name,target,t)
 x,p,q,u=actor_pose(name,t);d.ellipse((x-38,FLOOR-6,x+38,FLOOR+5),fill='#304247')
 a=get_anchors(name,t,im);d=ImageDraw.Draw(im);tip=effect(d,name,a['hand'],a['head'],target,t)
 kind=TRIALS[name][1]
 if kind=='hand' and 2.13<t<2.8:
  hx,hy=a['hand'];d.rounded_rectangle((hx-7,hy-11,hx+13,hy+7),radius=3,fill='#df4f41',outline='#502f38',width=2)
  line(d,[(hx+4,hy-7),(hx+11,hy-7)],'#f59a7e',2)
 if kind=='foot':tip=a['near_foot']
 if kind=='spin':tip=(x+77,actor_y(name,t)-44)
 if IMPACT<=t<IMPACT+.22:
  u=ease(IMPACT,IMPACT+.22,t)
  for j in range(7):
   size=3-2*u;pp=positioned(target,j*math.tau/7,12+u*36)
   d.rectangle((pp[0]-size,pp[1]-size,pp[0]+size,pp[1]+size),fill=color_for(kind))
 return im.convert('RGB'),tip
def cue_plan():
 cues=[]
 def add(t,n,g=-2):cues.append(dict(time=round(t,3),name=n,gain=g,pan=0))
 for i,(name,(label,kind,desc,material)) in enumerate(TRIALS.items()):
  b=i*DUR
  # Quiet, filmed movement cues and specific event recordings. Avoid using
  # cloth as a fake punch or real environmental sound for fictional energy.
  prev=None
  for j in range(round(1.05*FPS)):
   t=j/FPS;ph=trial_steps(name,t,phase_only=True)
   if ph is not None and prev is not None:
    if any(p<.22 and old>.78 for p,old in zip(ph,prev)):add(b+t,'step_stone',-6)
   prev=ph
  # Small Pikachu paws lack an isolated matching source, so leave them quiet
  # rather than add a random adult heavy boot sound.
  if kind=='spin':add(b+1.60,'cinematic_whoosh',-8);add(b+IMPACT,'branch_snap',-3)
  elif kind=='electric':add(b+2.1,'electric_spark',-3);add(b+IMPACT,'switch_real',-4)
  elif kind in ('beam','sphere','watch'):add(b+2.10,'power_on',-5)
  elif kind=='sword':add(b+2.06,'sword_swing',-6);add(b+IMPACT,'sword_clash',-5)
  elif kind in ('mallet','swatter','staff','hand','air','punch','shock'): 
   # Wood movements mapped only to visually moving practice paddle/bar.
   add(b+IMPACT,'wood_shift',-7)
  # No arbitrary sound for foam impact without exact source.
  if kind=='foot':add(b+2.78,'step_stone',-6)
  if kind=='watch':add(b+2.45,'gate',-8)
 return {'duration_seconds':len(TRIALS)*DUR,'fps':FPS,'width':W,'height':H,'sound_cues':cues,'ambience':[{'start':0,'end':len(TRIALS)*DUR,'name':'room','level_db':-43}]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--faces',action='store_true');p.add_argument('--plan',action='store_true');p.add_argument('--report',type=Path);a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
 if a.plan:a.output.write_text(json.dumps(cue_plan(),indent=2));return
 # A per-actor/ability contact audit, separate from subjective clarity.
 errors={}
 for name in TRIALS:
  pt=center_of_target(name);_,tip=render_trial(name,IMPACT,pt);errors[name]={'ability':TRIALS[name][0],'target':pt,'effect_or_contact_anchor':tip,'distance_world_px':round(math.dist(pt,tip),3)}
 if a.report:a.report.write_text(json.dumps(errors,indent=2))
 if a.faces:
  names=list(TRIALS);sw,sh=178,204;sheet=Image.new('RGB',(sw*5,sh*3),'#24333c')
  for j,name in enumerate(names):
   im,_=render_trial(name,3.85);anchors=get_anchors(name,3.85);hx,hy=anchors['head'];cx=round(hx);cy=round(hy);tile=im.crop((cx-87,cy-82,cx+87,cy+84)).resize((sw,sh-24));d=ImageDraw.Draw(sheet);x=(j%5)*sw;y=(j//5)*sh;sheet.paste(tile,(x,y));d.text((x+5,y+sh-20),name,fill='#e7e6d8')
  sheet.save(a.output,quality=93);return
 if a.preview:
  times=[.45,1.7,2.21,2.4,2.65,3.55];w,h=154,274
  rows=list(TRIALS);sheet=Image.new('RGB',(len(times)*w,len(rows)*h),'#1b2933')
  for i,name in enumerate(rows):
   for j,t in enumerate(times):
    im,_=render_trial(name,t);im=im.resize((w,h));d=ImageDraw.Draw(im);d.rectangle((0,0,w,22),fill='#1c2a35');d.text((3,3),f'{name} {t:.2f}',fill='#e4e8e6')
    sheet.paste(im,(j*w,i*h))
  sheet.save(a.output,quality=90);return
 out=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)],stdin=subprocess.PIPE)
 for name in TRIALS:
  target=center_of_target(name)
  for i in range(round(FPS*DUR)):
   im,_=render_trial(name,i/FPS,target);out.stdin.write(im.tobytes())
 out.stdin.close();assert out.wait()==0
if __name__=='__main__': main()
