"""V7 actual scene player: data drives each actor, prop, camera and foley event.
No prose-to-fake-action fallback. Rejecting unsupported choreography is deliberate.
"""
import math,random,json,subprocess,argparse,sys
from pathlib import Path
from PIL import Image,ImageDraw
from plan_v7 import validate,POWERS
from camera import Box,apply
from PIL import ImageFilter
try:from world_v7 import world_frame
except ImportError:from worldkit import world_frame
try:from hero_v7 import draw_hero
except ImportError:from hero_v4 import draw_hero
from guest_joint_rig import draw_guest
from v6_character_catalog import draw_creature,draw_prop,PROPS as LEGACY_PROPS
from mob_v7 import draw_mob
W,H,F=640,1138,812
FPS=30
GUEST={'doraemon':164,'motu':188,'patlu':204,'sonic':175,'spongebob':175,'tom':182,'naruto':195,'goku':204,'pikachu':132,'oggy':179,'shinchan':145,'ben10':180,'chhota_bheem':164}
MOB={'fox':.85,'rabbit':.94,'slime':1.4,'golem':1.65,'bone_guard':1.35,'moss_spark':1.35,'bat':.82,'pig':.92,'wolf':.90,'spider':1.05}
MOBHEIGHT={'fox':70,'rabbit':75,'slime':75,'golem':248,'bone_guard':164,'moss_spark':184,'bat':72,'pig':52,'wolf':69,'spider':70}
PH={'gem':42,'coin':30,'samosa':30,'laddu':26,'cake':22,'chest':80,'crate':65,'rock':82,'switch':38,'lever':60,'gate':172,'beam':28,'platform':24,'ladder':258,'spikes':30,'lantern':59,'ball':38,'map':40,'cart':64,'door':175,'rope':90,'bridge':28,'barrier':94,'apple':25,'carrot':34,'mimic':85,'trophy':57,'bench':82}
PW={'gem':45,'coin':29,'samosa':37,'laddu':28,'cake':39,'chest':102,'crate':85,'rock':82,'switch':38,'lever':54,'gate':54,'beam':125,'platform':135,'ladder':52,'spikes':105,'lantern':43,'ball':42,'map':45,'cart':95,'door':95,'rope':28,'bridge':150,'barrier':58,'apple':30,'carrot':30,'mimic':104,'trophy':52,'bench':96}
def cl(x,a=0.,b=1.):return min(b,max(a,x))
def E(x):x=cl(x);return x*x*(3-2*x)
def L(a,b,u):return a+(b-a)*u
def V(a,b,u):return (L(a[0],b[0],u),L(a[1],b[1],u))
def dist(a,b):return math.dist(a,b)
def line(d,pts,c,w=2):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=max(1,round(w)),joint='curve')
def rect(d,x,y,w,h,c,o=None,z=2):d.rectangle((round(x),round(y),round(x+w),round(y+h)),fill=c,outline=o,width=max(1,round(z)))
def poly(d,pts,c,o=None,z=2):d.polygon([(round(x),round(y)) for x,y in pts],fill=c,outline=o,width=max(1,round(z)))
def ell(d,x,y,rx,ry,c,o=None,z=2):d.ellipse((round(x-rx),round(y-ry),round(x+rx),round(y+ry)),fill=c,outline=o,width=max(1,round(z)))
def obj_point(p,x=None,y=None):
 x,y=(p['pos'] if x is None else (x,y));h=PH[p['kind']]*p['scale']
 return x,y-h*.62
def draw_object(im,p,t,pos,state):
 if state in ('hidden','broken','defeated'):return None
 x,y=pos;s=p['scale'];k=p['kind'];d=ImageDraw.Draw(im);w=PW[k]*s;h=PH[k]*s
 xx=x-w/2;yy=y-h;o='#35434c'
 def R(x0,y0,ww,hh,c,edge=o,z=2):rect(d,x0,y0,ww,hh,c,edge,z)
 if k in ('gem','coin','apple','carrot','chest','lantern','bench') and k in ('apple','carrot'):
  draw_prop(d,x,y,t,k,s,state=='open',1)
 elif k=='gem':
  poly(d,[(x-w*.5,y-h*.48),(x-w*.24,y-h),(x+w*.24,y-h),(x+w*.5,y-h*.48),(x,y)],'#60ccdc','#2e6179',3);poly(d,[(x,y-h*.48),(x+w*.5,y-h*.48),(x,y)],'#3689a6');line(d,[(x-w*.24,y-h+3),(x+w*.23,y-h+3)],'#edffec',3)
 elif k=='coin':ell(d,x,y-h/2,w/2,h/2,'#e5b459','#93733e',3);ell(d,x,y-h/2,w*.32,h*.32,None,'#f5df8b',2);line(d,[(x,y-h*.75),(x,y-h*.25)],'#8b6835',2)
 elif k=='samosa':poly(d,[(x,y-h),(x-w*.5,y),(x+w*.5,y)],'#edb55b','#976c3e',2);line(d,[(x,y-h+5),(x-6*s,y-4*s),(x+w*.33,y-4*s)],'#f7d783',2)
 elif k=='laddu':ell(d,x,y-h/2,w/2,h/2,'#e9b53d','#936d37');ell(d,x-4*s,y-h*.72,3*s,3*s,'#f9d875')
 elif k=='cake':ell(d,x,y-h*.42,w/2,h*.42,'#ac673d','#664c3b');ell(d,x,y-h*.60,w/2,h*.34,'#d99d60','#8d6b40')
 elif k in ('chest','crate','mimic'):
  R(xx,yy+h*.14,w,h*.86,'#a68454','#634a39',3)
  R(xx+w*.12,yy+h*.14,w*.1,h*.84,'#d2b778','#675540')
  R(xx+w*.78,yy+h*.14,w*.1,h*.84,'#d2b778','#675540')
  R(x-w*.09,y-h*.36,w*.18,h*.18,'#dfbe76','#6e583d')
  op=state=='open' or k=='mimic' and state!='closed';lid=12*s
  if op:
   R(xx+3,yy+h*.04,w-6,h*.17,'#27343b')
   poly(d,[(xx,yy+h*.13),(xx+w,yy+h*.13),(xx+w-7*s,yy-h*.30),(xx+7*s,yy-h*.30)],'#b5955f','#66503d',3)
   if k=='mimic':
    for j in range(6):
     px=xx+w*.08+j*w*.145;poly(d,[(px,yy+h*.12),(px+w*.10,yy+h*.12),(px+w*.05,yy+h*.28)],'#fff1cf','#7e7259')
  else:R(xx-3,yy,w+6,lid,'#b59765','#6b563e',3)
 elif k=='rock':
  r=w*.5;pts=[(x+math.cos(j*math.tau/9)*r,y-r+math.sin(j*math.tau/9)*r) for j in range(9)]
  poly(d,pts,'#8f9c9e','#465962',3);poly(d,[(x-r*.55,y-h*.63),(x+r*.13,y-h*.87),(x+r*.6,y-h*.48),(x,y-h*.22)],'#b1beb8','#697c80')
 elif k=='switch':
  R(xx,y-h*.54,w,h*.54,'#596f6f');R(x-w*.30,y-h+(h*.22 if state=='on' else 0),w*.6,h*.33,'#8ccd80' if state=='on' else '#cc705b','#445f54')
 elif k=='lever':
  R(xx,y-h*.26,w,h*.26,'#8d795b')
  f=-1 if state=='on' else 1;line(d,[(x,y-h*.25),(x+f*w*.30,y-h*.90)],'#b5a287',7*s);ell(d,x+f*w*.30,y-h*.90,7*s,7*s,'#ddc18a','#68513b')
 elif k in ('gate','door','barrier'):
  if k=='gate':
   shift=h*.77 if state=='open' else 0
   for j in range(4):R(xx+j*w*.25,y-h-shift,w*.15,h,'#aeb9ba','#4a6068')
   R(xx-6,y-h-shift-5,w+12,12,'#71868d','#3c535d')
  elif k=='door':
   R(xx,yy,w,h,'#5e584e','#3f4e4e',3)
   if state=='open':poly(d,[(xx,yy),(xx+w*.58,yy+h*.15),(xx+w*.58,y-h*.02),(xx,y)],'#a17c50','#594834',2)
   else:R(xx+7,yy+6,w-14,h-10,'#ab8b5e','#6d5c44',2);ell(d,x+w*.31,y-h*.42,5,5,'#e7bd69','#725f3d')
  else:R(xx,yy,w,h,'#b58956','#604a3a',3);line(d,[(xx+4,yy+4),(xx+w-4,y-4)],'#e4c18a',4)
 elif k in ('beam','platform','bridge'):
  col='#a98b65' if k in ('beam','bridge') else '#748b8b'
  R(xx,yy,w,h,col,'#3f5457',3);R(xx,yy,w,5,'#d0c6a1')
  for j in range(5):line(d,[(xx+w*(j+1)/6,yy+6),(xx+w*(j+1)/6,y-3)],'#655c4d',2)
 elif k=='ladder':
  for f in (-1,1):R(x+f*w*.42-5*s,yy,10*s,h,'#b29366','#5c4839',2)
  for p_y in range(round(yy+4),round(y+1),max(12,round(23*s))):R(xx+3*s,p_y,w-6*s,6*s,'#c7aa78','#5e4c3e',1)
 elif k=='spikes':
  for j in range(5):poly(d,[(xx+j*w/5,y),(xx+(j+.5)*w/5,yy),(xx+(j+1)*w/5,y)],'#bcc8c3','#53676d',2)
 elif k=='lantern':
  R(xx,yy+h*.13,w,h*.76,'#6e8177','#324d56',3);R(xx+w*.2,yy+h*.28,w*.6,h*.46,'#ffd68e' if state=='on' else '#647678','#3c545b');line(d,[(x-w*.22,yy+h*.13),(x,yy-h*.08),(x+w*.22,yy+h*.13)],'#9b9472',3)
 elif k=='ball':ell(d,x,y-h*.5,w*.5,h*.5,'#cd7861','#6f4c4b',3);line(d,[(x-w*.4,y-h*.6),(x+w*.4,y-h*.39)],'#efae79',3)
 elif k=='map':
  R(xx,yy,w,h,'#e3c79b','#856d4d',2);line(d,[(xx+6,yy+10),(x,yy+18),(x+8,y-7),(xx+w-6,y-10)],'#977650',2);line(d,[(x+4,yy+5),(x+15,yy+13)],'#a75446',2)
 elif k=='cart':
  R(xx,yy,w,h*.62,'#a17a50','#544a43',3);forx=(xx+w*.2,xx+w*.8)
  for px in forx:ell(d,px,y-h*.18,13*s,13*s,'#52686b','#324750',3);ell(d,px,y-h*.18,5*s,5*s,'#d2c0a2')
 elif k=='rope':
  line(d,[(x,yy),(x-5*s,yy+h*.3),(x+5*s,yy+h*.65),(x,y)],'#c8aa78',7*s)
 elif k=='trophy':
  R(x-8*s,y-h*.33,16*s,h*.33,'#b38c49','#7d6537');R(x-w*.5,y-10*s,w,10*s,'#d4ad5c','#7d6537')
  poly(d,[(xx,yy),(xx+w,yy),(x+w*.26,yy+h*.58),(x-w*.26,yy+h*.58)],'#e4b95b','#8f7035',3)
 elif k=='bench':
  R(xx,yy,w,h*.2,'#a88d64');R(xx+w*.1,yy+h*.2,w*.1,h*.8,'#93774f');R(xx+w*.8,yy+h*.2,w*.1,h*.8,'#93774f')
 else:raise ValueError('No visual for '+k)
 return Box(max(0,xx-8),max(0,yy-12),min(W,x+w*.5+8),min(H,y+6))
def hit_particles(im,x,y,q,color='#ffe1a0',kind='sparks'):
 d=ImageDraw.Draw(im);q=cl(q)
 for j in range(15):
  a=j*2.4;rad=6+q*(42+(j%3)*9);xx=x+math.cos(a)*rad;yy=y+math.sin(a)*rad+9*q*q;r=max(1,4*(1-q));rect(d,xx-r,yy-r,r*2,r*2,color)
def weapon_effect(im,hand,target,power,progress,phase):
 d=ImageDraw.Draw(im);x,y=hand;tx,ty=target
 if power in ('air','beam','electric','orb','shock','watch'):
  q=cl((progress-.25)/.35);px,py=V(hand,target,q)
  if power=='electric':
   pts=[(L(x,px,i/5),L(y,py,i/5)+(0 if i in (0,5) else (1 if i%2 else -1)*10)) for i in range(6)];line(d,pts,'#ffe683',4);line(d,pts,'#fff7d2',2)
  elif power=='air':
   dx,dy=tx-x,ty-y;ln=max(1,math.hypot(dx,dy));ux,uy=dx/ln,dy/ln;nx,ny=-uy,ux;ex,ey=x+ux*45,y+uy*45
   poly(d,[(x+nx*12,y+ny*12),(ex+nx*15,ey+ny*15),(ex-nx*15,ey-ny*15),(x-nx*12,y-ny*12)],'#8da7b4','#303f4b',3);ell(d,ex,ey,8,13,'#3e5365','#b9d1d6',2)
   for i in range(4):cx,cy=V(hand,(px,py),max(.2,1-i*.17));ell(d,cx,cy,9+i*5,14+i*5,None,'#b8ebea',3)
  elif power=='beam':line(d,[hand,(px,py)],'#5ac7e6',22);line(d,[hand,(px,py)],'#cdfafe',9)
  elif power in ('orb','shock','watch'):ell(d,px,py,13+q*15,13+q*15,'#79dfe5' if power=='orb' else '#e9cb65','#f7e9aa',3)
 elif power in ('staff','mallet','swatter'):
  # actual weapon is always hold-anchored, not a projectile or detached prop.
  line(d,[hand,target],'#6b4e37',8);line(d,[hand,target],'#bd955f',4)
  if power=='mallet':rect(d,tx-19,ty-14,38,28,'#967044','#5d4633',3)
  elif power=='swatter':rect(d,tx-15,ty-18,30,36,'#e1c365','#8d7746',3)
 elif power in ('punch','kick','karate','spin'):
  if progress>.36 and progress<.76:
   q=cl((progress-.36)/.25);px,py=V(hand,target,q)
   ell(d,px,py,12+q*12,9+q*8,None,'#f3ca78',3)
 if .53<progress<.90:hit_particles(im,tx,ty,(progress-.53)/.37,'#ffe2a0')
def actor_height(kind):return 176 if kind=='hero' else GUEST.get(kind,MOBHEIGHT.get(kind,150))
def target_actor(a):x,y=a['pos'];return x,y-actor_height(a['kind'])*.55
def state_for_pose(verb,emotion,progress):
 if verb in ('walk','run','slide','climb','fall','fly','drag','recoil','jump'):
  pose={'walk':'WALK','run':'RUN','slide':'SLIDE','climb':'CLIMB','fall':'FALL','fly':'JUMP','drag':'GRIP','recoil':'FALL','jump':'JUMP'}[verb]
  return pose,pose,progress if verb in ('climb','jump') else 0
 if verb=='attack':
  if progress<.35:return 'BRACE','CHARGE',E(progress/.35)
  if progress<.60:return 'CHARGE','ATTACK',E((progress-.35)/.25)
  return 'ATTACK','BRACE',E((progress-.60)/.4)
 if verb in ('pickup','drop','give','press','open','push','pull','catch','reveal'):return 'IDLE','GRIP',min(1,math.sin(progress*math.pi)*1.5)
 if verb=='talk':return 'TALK','TALK',0
 if verb=='cheer':return 'CHEER','CHEER',0
 if verb=='look':return 'POINT','POINT',0
 if verb=='think':return 'TALK','IDLE',E(progress)
 if verb=='block':return 'BRACE','BRACE',0
 if verb=='react':q={'fear':'SCARED','surprise':'SCARED','joy':'CHEER','sad':'SAD','embarrassed':'SAD','angry':'BRACE','determined':'BRACE','thinking':'TALK','talk':'TALK'}.get(emotion,'IDLE');return q,q,0
 return 'IDLE','IDLE',0
class Scene:
 def __init__(self,s,index=0,seed=31):
  self.s=s;self.index=index;self.seed=seed;self.base={a['id']:a for a in s['actors']};self.props={p['id']:p for p in s['objects']};self.actions=s['actions']
  self.track={k:[] for k in self.base};self.contacts=[];self.cues=[];self.contact_audit=[]
  for who,a in self.base.items():
   pos0=tuple(a['pos'])
   for e in [e for e in self.actions if e['actor']==who]:
    e={**e,'start_pos':pos0,'end_pos':tuple(e.get('to',pos0))}
    self.track[who].append(e);pos0=e['end_pos']
  self.events=sorted([e for es in self.track.values() for e in es],key=lambda e:e['at'])
  self.cues=self.generate_cues();self.director=None;self.camera_log=[];self.physics_log=[]
 def current_actor(self,who,t):
  a=self.base[who];pos=tuple(a['pos']);face=a['face'];last=None;emotion=a['emotion'];active=None
  for e in self.track[who]:
   if t<e['at']:break
   v=e['verb'];st=e['start_pos'];en=e['end_pos']
   if abs(en[0]-st[0])>1:face=1 if en[0]>st[0] else -1
   elif e.get('target'):
    tar=self.base[e['recipient']] if v=='give' else (self.props.get(e['target']) or self.base.get(e['target']));face=1 if tar['pos'][0]>=pos[0] else -1
   emotion=e['emotion'];last=e
   if t<=e['at']+e['dur']:
    u=cl((t-e['at'])/e['dur']);q=E(u)
    if 'to' in e:pos=V(st,en,q)
    if v=='jump':
     pre=min(.18,4/FPS/e['dur']);post=min(.12,3/FPS/e['dur']);q=cl((u-pre)/max(.01,1-pre-post));pos=V(st,en,E(q));pos=(pos[0],pos[1]-float(e.get('height',100))*4*q*(1-q))
    elif v=='fly':pos=(pos[0],pos[1]-25*math.sin(math.pi*u))
    elif v=='fall':pos=V(st,en,u*u)
    active=e;return {'id':who,'kind':a['kind'],'pos':pos,'face':face,'emotion':emotion,'event':e,'u':u}
   pos=en
  return {'id':who,'kind':a['kind'],'pos':pos,'face':face,'emotion':emotion,'event':None,'u':1.}
 def objects_at(self,t):
  objects={k:{**p,'pos':tuple(p['pos'])} for k,p in self.props.items()};states={k:self.base[k].get('state','visible') for k in self.base};hit={}
  for e in self.events:
   v=e['verb'];start=e['at'];impact=start+.58*e['dur'];tar=e.get('target');u=cl((t-start)/e['dur']);who=e['actor']
   if t<start:continue
   if v in ('push','pull','drag') and tar in objects:
    p=objects[tar];start_actor=e['start_pos'];end_actor=e['end_pos'];q=E(u);p['pos']=(p['pos'][0]+(end_actor[0]-start_actor[0])*q,p['pos'][1]+(end_actor[1]-start_actor[1])*q)
   if t>=impact:
    if tar in objects:
     p=objects[tar]
     if v in ('pickup','catch'):p['owner']=who
     if v=='drop':
      p.pop('owner',None);a=self.current_actor(who,impact);p['pos']=(cl(a['pos'][0]+a['face']*38,48,592),a['pos'][1])
     if v=='give':p['owner']=e['recipient']
     if v=='open':p['state']='open'
     if v=='press':p['state']='on'
     if v=='reveal':p['state']='visible'
    for result in e.get('effect',[]):
     rid=result['target'];s=result['state']
     if rid in objects:objects[rid]['state']=s
     elif rid in states:states[rid]=s;hit[rid]=(impact,e)
  return objects,states,hit
 def generate_cues(self):
  cues=[]
  def add(t,n,e,material=None,du=None,strength=None):
   if t>=self.s['seconds'] or t<0:return
   p=e['start_pos'];q={'time':round(t,3),'name':n,'actor':e['actor'],'material':material or e['material'],'strength':strength if strength is not None else e['strength'],'pan':round(cl((p[0]-W/2)/(W/2),-.6,.6),3)}
   if du is not None:q['duration']=du
   cues.append(q)
  for e in self.events:
   v=e['verb'];t=e['at'];du=e['dur'];h=t+.58*du
   if v in ('walk','run'):
    length=dist(e['start_pos'],e['end_pos']);stride=50 if v=='run' else 42
    for j in range(max(1,round(length/stride))):add(t+du*(j+.4)/max(1,round(length/stride)),'step',e,strength=.54 if v=='run' else .36)
   elif v=='jump':add(t+.08,'jump',e);add(t+du-.03,'land',e,strength=.72)
   elif v=='fly':add(t+.06,'cape',e,du=min(du,.8),strength=.42);add(t+du-.04,'land',e,strength=.38)
   elif v in ('fall','recoil'):add(t+du-.05,'land',e,strength=.60)
   elif v=='slide':add(t+.06,'slide',e,du=min(du,1.6),strength=.58)
   elif v in ('drag','push','pull'):add(t+.08,'drag',e,du=min(du,2.0),material=e['material'],strength=.57)
   elif v=='climb':
    for q in (.12,.40,.66,.88):add(t+du*q,'step',e,material='wood',strength=.38)
   elif v=='attack':
    p=e['power'];tar=e.get('target');kind=(self.props.get(tar) or self.base.get(tar) or {}).get('kind','')
    if p=='sword':add(t+du*.34,'sword_swing',e,strength=.68);add(h,'sword_clash' if e['material']=='metal' else 'wall_hit',e,strength=.80)
    elif p in ('punch','kick','karate','shock','spin'):add(t+du*.32,'dodge',e,strength=.45);add(h,'punch' if p in ('punch','karate','shock','spin') else 'kick',e,strength=.80)
    elif p=='air':add(t+du*.34,'air_burst',e,strength=.65);add(h,'stone_hit' if kind in ('rock','golem','barrier') else 'body_hit',e,strength=.62)
    elif p in ('electric','beam','orb','watch'):add(t+du*.30,'electric_spark',e,strength=.55);add(h,'wall_hit',e,strength=.65)
    else:add(t+du*.35,'dodge',e,strength=.4);add(h,'wood_hit' if e['material']=='wood' else 'wall_hit',e,strength=.66)
   elif v=='pickup':add(h,'pickup_gem' if self.props[e['target']]['kind']=='gem' else 'cloth',e,strength=.36)
   elif v=='drop':add(h,'land',e,strength=.35)
   elif v=='give':add(h,'cloth',e,strength=.32)
   elif v=='press':add(h,'switch_real',e,strength=.58)
   elif v=='open':add(h,'latch',e,strength=.5)
   elif v=='catch':add(h,'cloth',e,strength=.44)
   elif v=='block':add(h,'wall_hit',e,strength=.46)
   for result in e.get('effect',[]):
    if result['state']=='open' and self.props.get(result['target'],{}).get('kind')=='gate':add(h+.09,'gate',e,strength=.58)
   # V8: faces and body language only. No human vocal reaction track.
  return sorted(cues,key=lambda q:q['time'])
 def draw(self,t,audit=False):
  real_t=t; shot=self.director.shot(self.index,t) if self.director else None
  if shot:t,impact=self.director.freeze(self,t)
  else:impact=None
  im=world_frame(self.s['world'],real_t,self.seed);objects,states,hit=self.objects_at(t);anchors={};targets={};boxes={}
  if shot:im=self.director.stage_back(im,shot,real_t,objects)
  actor_states={who:self.current_actor(who,t) for who in self.base}
  # Prop positions/state are actually driven by event contact time.
  # Visible objects behind character; held objects layered on the physical hand afterward.
  for id,p in objects.items():
   if not p.get('owner'):
    box=draw_object(im,p,t,p['pos'],p['state'])
    if box:boxes[id]=box
  for id,a in sorted(actor_states.items(),key=lambda row:(0 if row[1]['kind'] in MOB else 1, row[0])):
   kind=a['kind'];state=states.get(id);x,y=a['pos'];face=a['face'];e=a['event'];u=a['u'];verb=e['verb'] if e else 'idle';emotion=a['emotion']
   if state in ('hidden','defeated','broken'):
    if id in hit:
     when,ev=hit[id];q=(t-when)/.55
     if 0<=q<=1:hit_particles(im,x,y-actor_height(kind)*.48,q,'#b5cdc9')
    continue
   if state=='stunned' and id in hit:
    when,ev=hit[id];q=cl((t-when)/.7);att=self.current_actor(ev['actor'],when);sign=1 if x>att['pos'][0] else -1;x=cl(x+sign*55*E(q),48,592);y-=24*math.sin(math.pi*q);verb='recoil';emotion='fear';u=q
   phase=u
   if shot and verb=='attack' and e:
    # 4 actual frames of anticipation, fast two-frame swing before contact,
    # then follow-through; retain charge pose while the actor aims.
    fi=(t-e['at'])*FPS;contact=e['dur']*.58*FPS
    if fi<4:phase=.35*cl(fi/4)
    elif fi<contact-2:phase=.35+.04*cl((fi-4)/max(1,contact-6))
    elif fi<contact:phase=.39+.19*cl((fi-contact+2)/2)
    else:phase=.60+.40*cl((fi-contact)/max(1,e['dur']*FPS-contact))
   p0,p1,v=state_for_pose(verb,emotion,phase);hand_target=None;target=None
   if e and e.get('target'):
    tid=e['target'];p=objects.get(tid);act=actor_states.get(tid)
    if p:
     target=obj_point(p,*p['pos'])
     if verb in ('push','pull','drag'):
      target=(target[0]+(-1 if target[0]>x else 1)*PW[p['kind']]*p['scale']*.34,target[1])
    elif act:
     target=target_actor(act)
     if verb=='attack' and e.get('power') in ('punch','kick','karate','sword','staff','mallet','swatter','shock'):
      side=-1 if act['pos'][0]>x else 1;target=(target[0]+side*actor_height(act['kind'])*.18,target[1])
    # physical contact target, with enough anticipation and a return stroke.
    if target and verb in ('pickup','press','open','catch','push','pull','drag','reveal','drop','give'):
     if verb in ('drop','give'):
      target=(x+face*57,y-85) if verb=='drop' else anchors.get(e['recipient'],{}).get('hand',(actor_states[e['recipient']]['pos'][0]-face*35,actor_states[e['recipient']]['pos'][1]-85))
     hand_target=target if .32<u<.80 else None
    if target and verb=='attack' and e.get('power')=='kick':p0=p1='KICK';v=0
    if target and verb=='attack' and e.get('power')=='spin':p0=p1='SPIN' if kind!='hero' else 'JUMP';v=0
    if target and verb=='attack' and e.get('power') in ('punch','kick','karate','shock'):
     if .44<u<.68:hand_target=target if e['power']!='kick' else None
   # Grounded projected shadow, including airborne actors; scaled/faded with altitude.
   ground=max(y,F);alt=max(0,ground-y);ell(ImageDraw.Draw(im),x,ground-1,actor_height(kind)*.2*(1+min(.3,alt/650)),max(2,4-alt/100),'#283843')
   actor_layer=Image.new('RGBA',im.size,(0,0,0,0)) if shot and verb=='jump' else im
   if kind in MOB:
    anchors[id]=draw_mob(actor_layer,kind,x,y,t,face,verb,u,target,emotion,MOB[kind])
   else:
    # Agent's V7 face/gaze/action-phase layer (safely compatible with previous rig).
    gaze=face if target is None else (1 if target[0]>x else -1)
    kwargs={'emotion':emotion,'gaze':gaze,'intensity':e.get('strength',.5) if e else .4,'action_phase':phase if verb=='attack' else None}
    if kind=='hero':
     kickfeet=[(x-face*27,y-2),target] if verb=='attack' and e.get('power')=='kick' and target and .44<u<.68 else None
     if hand_target is not None and hand_target[1]>y-52 and verb in ('pickup','give','press','catch','open','drop','push','pull','drag'):
      p0,p1,v='CROUCH','CROUCH',0
     kw={'p1':p1,'u':v,'weapon':bool(e and verb=='attack' and e.get('power')=='sword'),'target':target if verb=='attack' else None,'hand_target':hand_target,'foot_targets':kickfeet}
     try:an=draw_hero(actor_layer,x,y,t,p0,face,**kw,**kwargs)
     except TypeError:an=draw_hero(actor_layer,x,y,t,p0,face,**kw)
    else:
     foot_targets=[(x-face*25,y-2),target] if verb=='attack' and e.get('power')=='kick' and target and .44<u<.68 else None;far=None
     if hand_target is not None and hand_target[1]>y-60 and verb in ('pickup','give','press','catch','open','drop','push','pull','drag'):
      p0,p1,v='CROUCH','CROUCH',0
     if verb=='climb' and e:
      ld=objects[e['target']];lx,ly=ld['pos'];pitch=23*ld['scale'];top=ly-PH['ladder']*ld['scale'];r=lambda yy:top+round((yy-top)/pitch)*pitch
      hand_target=(lx+20*ld['scale']*face,r(y-actor_height(kind)*.80));far=(lx-20*ld['scale']*face,r(y-actor_height(kind)*.72));foot_targets=[(lx-14*face,r(y-21)),(lx+14*face,r(y-7))]
     try:an=draw_guest(actor_layer,kind,x,y,face,p0,p1,v,t,height=actor_height(kind),ability=False,hand_target=hand_target,far_hand_target=far,foot_targets=foot_targets,**kwargs)
     except TypeError:an=draw_guest(actor_layer,kind,x,y,face,p0,p1,v,t,height=actor_height(kind),ability=False,hand_target=hand_target,far_hand_target=far,foot_targets=foot_targets)
    anchors[id]=an
   if actor_layer is not im:
    sx,sy=self.director.jump_scale(u,e['dur']);self.director.composite_actor(im,actor_layer,x,y,sx,sy)
    if abs(sx-1)>.02 or abs(sy-1)>.02:self.physics_log.append({'type':'jump_scale','frame':round(real_t*FPS),'actor':id,'scale':[round(sx,3),round(sy,3)]})
    if u>.88:hit_particles(im,x,y-2,cl((u-.88)/.12),'#b8a898')
   if shot and kind=='golem' and state=='stunned' and id not in hit:
    d=ImageDraw.Draw(im);hx,hy=anchors[id]['head'];
    for k in range(3):
     q=(real_t*1.2+k/3)%1;px=hx+12+k*8+q*8;py=hy-26-q*25;d.line([(px,py),(px+9,py),(px,py+7),(px+9,py+7)],fill='#c4d5df',width=2)
   if hand_target is not None and .52<=u<=.64 and verb in ('pickup','press','open','catch','give') and id in anchors:
    if audit:self.contact_audit.append({'scene':self.index,'time':round(t,3),'actor':id,'verb':verb,'target':e.get('target'),'error_px':round(dist(anchors[id]['hand'],hand_target),2)})
   a_h=anchors[id]['head'];a_hand=anchors[id]['hand'];h=actor_height(kind);half=h*.38 if kind in GUEST else h*.42 if kind=='hero' else max(45,h*.48)
   x0=max(0,min(x-half,a_hand[0]-14,a_h[0]-32));x1=min(W,max(x+half,a_hand[0]+14,a_h[0]+32))
   y0=max(0,min(y-h-10,a_h[1]-40,a_hand[1]-15));y1=min(H,max(y+10,a_hand[1]+18))
   if 'bbox'in anchors[id]:
    bb=anchors[id]['bbox'];x0=max(0,min(x0,bb[0]));x1=min(W,max(x1,bb[2]));y0=max(0,min(y0,bb[1]));y1=min(H,max(y1,bb[3]))
   boxes[id]=Box(x0,y0,x1,y1)
   if target and verb=='attack':
    origin=anchors[id].get('near_foot',a_hand) if e['power']=='kick' else a_h if e['power']=='electric' and kind=='pikachu' else a_hand
    weapon_effect(im,origin,target,e['power'],u,u);targets[id]=target
    if shot:self.director.attack_juice(im,origin,target,e,u,real_t,self.physics_log)
  for id,p in objects.items():
   owner=p.get('owner')
   if owner and owner in anchors and p['state'] not in ('broken','hidden'):
    hx,hy=anchors[owner]['hand'];box=draw_object(im,p,t,(hx,hy+PH[p['kind']]*p['scale']*.42),p['state'])
    if box:boxes[id]=box
  for id,p in objects.items():
   if p['state']=='broken':
    when=next((e['at']+.58*e['dur'] for e in self.events if any(r['target']==id and r['state']=='broken' for r in e.get('effect',[]))),-1);q=(t-when)/.6
    if 0<=q<=1:hit_particles(im,*obj_point(p,*p['pos']),q,'#b6c4b8')
  # Intentional detail framing can exclude non-focus subjects; live required objects must fit.
  required=[boxes[id] for id in (shot['camera']['subject_ids'] if shot else self.s['focus']) if id in boxes]
  if not required:required=list(boxes.values())
  if not required:raise ValueError('Nothing visible in scene')
  # Focus around eyes, moving limbs and visible targets (not huge empty floor).
  x0=min(b.x0 for b in required);x1=max(b.x1 for b in required);y0=min(b.y0 for b in required);y1=max(b.y1 for b in required)
  preferred=355 if len(required)<=2 else 450
  ww=max(preferred,x1-x0+26,(y1-y0+26)*9/16);hint=((x0+x1)/2,y1-ww/(9/16)*.245)
  if shot:return self.director.frame(im,required,shot,self.index,real_t,impact,self.camera_log)
  return apply(im,required,preferred_width=preferred,margin=13,center_hint=hint)
def build(plan,seed=31):
 return [Scene(s,i,seed) for i,s in enumerate(plan['scenes'])]
def main():
 p=argparse.ArgumentParser();p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--manifest',type=Path);p.add_argument('--preview',action='store_true');p.add_argument('--test-only',action='store_true');p.add_argument('--seed',type=int,default=31);a=p.parse_args()
 plan=validate(json.loads(a.plan.read_text()));scenes=build(plan,a.seed);time=0;allcues=[];reports=[];total_frames=0
 for sc in scenes:
  total_frames+=round(sc.s['seconds']*FPS)
  allcues += [{**q,'time':round(time+q['time'],3)} for q in sc.cues];reports.append({'start':time,'end':time+sc.s['seconds'],'world':sc.s['world'],'beat':sc.s['beat'],'change':sc.s['change'],'planned_actions':len(sc.events),'sound_cues':len(sc.cues)});time+=sc.s['seconds']
 if a.manifest:
  a.manifest.parent.mkdir(parents=True,exist_ok=True);a.manifest.write_text(json.dumps({'title':plan['title'],'story':plan['story'],'lesson':plan['lesson'],'duration_seconds':total_frames/FPS,'frames':total_frames,'fps':FPS,'width':720,'height':1280,'music':plan['music'],'scenes':reports,'sound_cues':allcues,'quality_limit':'Technical render, causality and contacts, not actual human audience retention or perceived listening.'},ensure_ascii=False,indent=2))
 if a.preview or a.test_only:
  cols=4;rows=math.ceil(len(scenes)*3/cols);sheet=Image.new('RGB',(180*cols,320*rows));d=ImageDraw.Draw(sheet)
  for j,sc in enumerate(scenes):
   for k,f in enumerate((.18,.58,.91)):
    i=j*3+k;im=sc.draw(sc.s['seconds']*f,audit=True).convert('RGB').resize((180,320));sheet.paste(im,(i%cols*180,i//cols*320));d.rectangle((i%cols*180,i//cols*320,i%cols*180+180,i//cols*320+17),fill='#1f3440');d.text((i%cols*180+3,i//cols*320+2),f'{j+1} {sc.s["seconds"]*f:.1f}s {sc.s["world"]}',fill='white')
  a.output.parent.mkdir(parents=True,exist_ok=True);sheet.save(a.output,quality=94);print('Preview scenes:',len(scenes));return
 # preflight actual reach at three contact frames; invalid custom staging is rejected
 # instead of pretending a prop jumped into the actor's hand.
 for sc in scenes:
  for e in sc.events:
   if e['verb'] in ('pickup','press','open','give','catch'):
    for u in (.54,.58,.62):sc.draw(e['at']+e['dur']*u,audit=True)
  bad=[q for q in sc.contact_audit if q['error_px']>8]
  if bad:raise ValueError(f"Scene {sc.index+1}: {bad[0]['actor']} cannot reach {bad[0]['target']} for {bad[0]['verb']}; move closer or reposition the object (error {bad[0]['error_px']}px)")
 a.output.parent.mkdir(parents=True,exist_ok=True)
 ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(a.output)],stdin=subprocess.PIPE)
 for sc in scenes:
  for i in range(round(sc.s['seconds']*FPS)):ff.stdin.write(sc.draw(i/FPS,audit=True).convert('RGB').tobytes())
 ff.stdin.close();assert ff.wait()==0
 audit=[q for s in scenes for q in s.contact_audit];maxerr=max((q['error_px'] for q in audit),default=0)
 if maxerr>8:raise ValueError(f'Actual hand contact failed ({maxerr:.1f}px); restage the shot before delivery')
 if a.manifest:
  m=json.loads(a.manifest.read_text());m['contact_checks']={'samples':len(audit),'max_pixel_error':maxerr,'contacts':audit[:100]};a.manifest.write_text(json.dumps(m,ensure_ascii=False,indent=2))
 print('Rendered',total_frames,'frames;',len(allcues),'action-derived foley cues;',len(audit),'hand contact samples max err',maxerr)
if __name__=='__main__':main()
