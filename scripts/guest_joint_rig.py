"""Articulated vector guest rigs, no reference-sheet pixels or pose-image swaps.
Designed from character appearance references; each limb is redrawn every frame.
"""
import math
from PIL import Image,ImageDraw
from render import segment,smooth,lerp
TAU=math.tau
INK='#172b38'; WHITE='#f4f4ee'
# body, leg, sleeve, skin, shoes, head & proportions (world units at h=116)
DESIGNS={
 'sonic':('#236abd','#236abd','#236abd','#e8b17e','#dc3f39',33,20,26,26),
 'spongebob':('#e9cb43','#ad733d','#f7e260','#fbde52','#26303c',48,30,15,13),
 'tom':('#879bab','#879bab','#89a1b2','#e8eded','#e8eded',33,25,25,23),
 'naruto':('#e38938','#db7935','#e38938','#edbc91','#345773',31,26,30,23),
 'goku':('#ec8430','#e78b32','#ed862c','#edb385','#244a72',34,29,31,23),
 'pikachu':('#f0c84d','#e9b63a','#f6d353','#f8d75a','#e6af33',34,31,16,15),
 'oggy':('#61b9dc','#61b9dc','#6abbdc','#f2f6f5','#edf3f3',32,27,23,24),
 'shinchan':('#d54e3d','#e8c351','#d64a37','#eeb690','#f3f3ea',29,23,20,19),
 'ben10':('#e7ebe2','#607748','#e7ebe2','#e6b38c','#3e4a42',29,22,32,25),
}
# points are limb angles from downward vertical, degrees. Two arms and two legs.
# (torso lean, near upper arm, near forearm, far upper arm, far forearm, near thigh, near shin, far thigh, far shin, hip shift)
POSE={
 'IDLE':(0,8,10,-8,-8,7,-7,-7,7,0),
 'WALK':(7,40,20,-40,-20,-30,13,26,-16,0),
 'RUN':(21,65,85,-61,-35,-62,27,58,-40,0),
 'JUMP':(6,140,125,-140,-125,65,-25,-48,55,-8),
 'SLIDE':(40,62,96,-73,-50,77,82,48,-65,21),
 'CLIMB':(8,150,155,115,145,36,-38,-20,32,0),
 'ATTACK':(16,115,100,-42,-60,27,-20,-32,23,0),
 'TALK':(-4,119,142,-10,-8,5,-5,-5,5,0),
 'SAD':(-13,5,18,-12,-8,12,-12,-12,12,7),
 'SCARED':(-21,143,122,-138,-112,28,-24,-20,28,3),
 'HUG':(13,86,96,90,88,10,-10,-9,9,0),
}
def pose_at(p,t):
 z=list(POSE[p]); speed=7 if p=='WALK' else 13 if p=='RUN' else 9
 if p in ('RUN','WALK','CLIMB'):
  a=math.sin(t*speed);b=math.cos(t*speed)
  if p=='CLIMB':z[1:9]=[135+32*a,150+22*b,135-32*a,150-22*b,30+30*a,-25-25*a,30-30*a,-25+25*a];z[-1]=1.8*b
  else:
   m=62 if p=='RUN' else 34
   z[1:9]=[m*a, m*a+32 if p=='RUN' else m*a+12,-m*a,-m*a+32 if p=='RUN' else -m*a+12,-m*a,(-m*a+32*max(0,b)),m*a,(m*a+32*max(0,-b))];z[-1]=-abs(b)*(4 if p=='RUN' else 2)
 elif p=='JUMP':
  a=math.sin(t*9);z[0]+=5*a;z[1]+=9*a;z[3]-=8*a;z[5]+=7*a;z[7]-=9*a
 elif p=='SLIDE':
  a=math.sin(t*9);z[0]+=3*a;z[1]+=6*a;z[2]+=6*a;z[5]+=4*a;z[7]-=5*a
 elif p=='ATTACK':
  a=math.sin(t*12);z[1]+=18*a;z[2]+=18*a;z[0]+=5*a
 elif p=='TALK':z[1]+=12*math.sin(t*7);z[2]+=18*math.sin(t*7);z[0]+=2*math.sin(t*5)
 elif p in ('IDLE','SAD','SCARED','HUG'):z[-1]+=math.sin(t*3)*1.5;z[0]+=math.sin(t*4)*2
 return z

def blend(a,b,u,t):
 a,b=pose_at(a,t),pose_at(b,t);u=smooth(max(0,min(1,u)));return [lerp(x,y,u) for x,y in zip(a,b)]

def offset(p,L,ang):
 r=math.radians(ang);return p[0]+L*math.sin(r),p[1]+L*math.cos(r)
def draw_guest(im,name,x,y,face,p0,p1,u,t,height=116):
 if name not in DESIGNS:raise ValueError(f'Articulated rig unavailable for {name}')
 body,leg,sleeve,skin,shoe,bw,bh,ln,arm=DESIGNS[name]
 # All elements are vector drawing; use supersampling for crisp outlined curves.
 S=3;C=180; canvas=Image.new('RGBA',(C*S,C*S));d=ImageDraw.Draw(canvas)
 def P(pt):return tuple(round(v*S) for v in pt)
 def ell(cx,cy,rx,ry,col,edge=INK,w=1.5):d.ellipse([P((cx-rx,cy-ry)),P((cx+rx,cy+ry))],fill=col,outline=edge,width=max(1,round(w*S)))
 def poly(pts,col,edge=INK,w=1.5):d.polygon([P(z) for z in pts],fill=col,outline=edge,width=max(1,round(w*S)))
 def line(pts,col,w=2):d.line([P(z) for z in pts],fill=col,width=max(1,round(w*S)),joint='curve')
 def seg(a,b,col,w):line([a,b],INK,w+2.8);ell(*b,(w+2.8)/2,(w+2.8)/2,INK,None);line([a,b],col,w);ell(*b,w/2,w/2,col,None)
 def roundbox(cx,cy,w,h,col,edge=INK,r=3):d.rounded_rectangle([P((cx-w/2,cy-h/2)),P((cx+w/2,cy+h/2))],radius=round(r*S),fill=col,outline=edge,width=round(1.5*S))
 ang,ua,fa,ub,fb,ta,sa,tb,sb,shift=blend(p0,p1,u,t)
 
 if name=='naruto' and (p0=='RUN' or p1=='RUN'):ua=-95+5*math.sin(t*11);fa=-100;ub=-85;fb=-90;ang=27
 if name=='shinchan' and (p0=='ATTACK' or p1=='ATTACK'):ta=80;sa=85;ang=-8
 root=(90,125-ln+shift);torso=offset(root,bh,-180+ang);hx,hy=offset(torso,15,-180+ang*.5)
 # ground: anchor lower foot except airborne/slide/climb. Maintain a continuous scale.
 hips=[(root[0]-bw*.22,root[1]),(root[0]+bw*.22,root[1])]; shoulders=[(torso[0]-bw*.34,torso[1]+5),(torso[0]+bw*.34,torso[1]+5)]
 legs=[]; arms=[]
 for h,a,b in [(hips[0],tb,sb),(hips[1],ta,sa)]:
  k=offset(h,ln*.52,a);f=offset(k,ln*.48,b);legs.append((h,k,f))
 for sh,a,b in [(shoulders[0],ub,fb),(shoulders[1],ua,fa)]:
  e=offset(sh,arm*.52,a);hand=offset(e,arm*.48,b);arms.append((sh,e,hand))
 # silhouette helpers, head eye and expression
 expression=p1 if u>.55 else p0
 def eyes(cx,cy,wide=1):
  rr=4*wide;ell(cx-rr,cy,rr,5,WHITE,INK,1);ell(cx+rr,cy,rr,5,WHITE,INK,1);ell(cx-rr+1.4,cy+(.8 if expression=='SAD' else 0),1.8,3,'#263744',None);ell(cx+rr+1.4,cy+(.8 if expression=='SAD' else 0),1.8,3,'#263744',None)
 def mouth(cx,cy):
  if expression=='SAD':line([(cx-4,cy+2),(cx,cy),(cx+4,cy+2)],INK,1.4)
  elif expression=='SCARED':ell(cx,cy,3.5,4,'#633f43',INK,1)
  elif expression=='TALK':ell(cx,cy,4,1.5+1.8*abs(math.sin(t*11)),'#663b37',INK,1)
  else:line([(cx-4,cy),(cx,cy+2),(cx+4,cy-1)],INK,1.4)
 def draw_leg(k):
  h,j,f=legs[k];w=7 if name in ('sonic','pikachu') else 9;line([h,j,f],INK,w+3);ell(*j,(w+3)/2,(w+3)/2,INK,None);line([h,j,f],leg,w);ell(*j,w/2,w/2,leg,None)
  if name in ('sonic','tom','oggy','shinchan'):roundbox(f[0],f[1]-3,9,6,WHITE,r=2)
  ell(f[0]+4,f[1]+1,10 if name=='sonic' else 7,4.5,shoe)
  if name=='sonic':line([(f[0]-1,f[1]-2),(f[0]+2,f[1]+4)],WHITE,3.5);line([(f[0]-4,f[1]+4),(f[0]+12,f[1]+4)],WHITE,1.8)
  if name=='ben10':line([(f[0]+1,f[1]-2),(f[0]+7,f[1]-1)],'#b4dd93',1.8)
 def draw_arm(k):
  s,e,h=arms[k];line([s,e,h],INK,9);ell(*e,4.5,4.5,INK,None);line([s,e],sleeve,6.5);ell(*e,3,3,skin,None);line([e,h],skin,6);ell(*h,5.7 if name in ('sonic','tom','oggy') else 4.5,5.5 if name in ('sonic','tom','oggy') else 4.5,WHITE if name in ('sonic','tom','oggy') else ('#d94c3d' if name=='spongebob' and expression=='ATTACK' else skin))
  if name=='ben10' and k==1:roundbox(h[0]-1,h[1]-3,8,6,'#263b34',r=2);ell(h[0]-1,h[1]-3,2,2,'#7ee96e')
 # tails behind body, with squash/secondary motion
 if name in ('tom','oggy'):
  p=(root[0]-9,root[1]-4);q=(p[0]-18,p[1]+6*math.sin(t*5));r=(q[0]-7,q[1]-22);line([p,q,r],INK,9);line([p,q,r],body,6);ell(*r,4,5,WHITE)
 if name=='pikachu':
  px,py=root[0]-12,root[1]-3;dy=3*math.sin(t*5);poly([(px,py),(px-11,py+2),(px-26,py-8),(px-18,py-15),(px-42,py-25+dy),(px-32,py-40+dy),(px-9,py-24),(px-21,py-12),(px-6,py-7)],'#f4ce4d')
 draw_leg(0);draw_arm(0)
 # torso, clothing details & head. Body axis rotates continuously with joint chain.
 if name=='spongebob':
  roundbox(torso[0],torso[1]+13,42,42,body,r=4);roundbox(root[0],root[1]-1,42,11,'#ad733d');roundbox(root[0],root[1]-8,42,7,WHITE);poly([(root[0]-3,root[1]-12),(root[0]+3,root[1]-12),(root[0]+1,root[1]-2),(root[0]-4,root[1]-4)],'#cf4b3c');
 elif name in ('sonic','tom','oggy','pikachu'):
  ell((root[0]+torso[0])/2,(root[1]+torso[1])/2,bw*.40,bh*.65,body)
  ell((root[0]+torso[0])/2+3,(root[1]+torso[1])/2+1,bw*.26,bh*.45, '#e9b17f' if name=='sonic' else '#dce8e8' if name in ('tom','oggy') else '#f9d96a',None)
 else:
  poly([(torso[0]-bw*.44,torso[1]),(torso[0]+bw*.44,torso[1]),(root[0]+bw*.35,root[1]),(root[0]-bw*.35,root[1])],body)
  if name=='ben10':line([(torso[0],torso[1]),(root[0],root[1])],INK,6)
  if name=='naruto':line([(torso[0]-bw*.43,torso[1]+3),(torso[0]+bw*.43,torso[1]+3)],'#313a45',9);line([torso,root],INK,1.6)
  if name=='goku':poly([(torso[0]-9,torso[1]),(torso[0]+9,torso[1]),(torso[0],torso[1]+11)],'#294e75');line([(root[0]-10,root[1]-3),(root[0]+10,root[1]-3)],'#2d5279',5)
 draw_leg(1)
 if name=='sonic':
  poly([(hx-7,hy-16),(hx-22,hy-18),(hx-17,hy-10),(hx-33,hy-3),(hx-20,hy),(hx-31,hy+11),(hx-12,hy+9),(hx-13,hy+17),(hx+9,hy+9)],'#2164ad');ell(hx,hy,18,17,'#2875c8');poly([(hx-13,hy-9),(hx-13,hy-22),(hx,hy-12)],'#2875c8');poly([(hx-10,hy-13),(hx-10,hy-19),(hx-4,hy-12)],'#e6b38c',None);ell(hx+5,hy+4,13,10,'#e8b17e');ell(hx+6,hy-4,8,11,WHITE);ell(hx+12,hy-4,6,10,WHITE);ell(hx+9,hy-4,2.5,5,'#399b6a');ell(hx+14,hy-3,2.3,5,'#399b6a');ell(hx+17,hy+2,4,2.7,INK);mouth(hx+7,hy+8)
 elif name=='pikachu':
  poly([(hx-15,hy-5),(hx-23,hy-34),(hx-17,hy-38),(hx-3,hy-14)],body);poly([(hx+6,hy-12),(hx+20,hy-37),(hx+24,hy-33),(hx+18,hy-5)],body);poly([(hx-23,hy-34),(hx-17,hy-38),(hx-14,hy-30),(hx-20,hy-26)],INK);poly([(hx+20,hy-37),(hx+24,hy-33),(hx+21,hy-24),(hx+16,hy-28)],INK);ell(hx,hy,20,16,body);ell(hx-7,hy-3,3.4,4,INK);ell(hx+8,hy-3,3.4,4,INK);ell(hx-13,hy+5,4.3,4.2,'#d85340');ell(hx+14,hy+5,4.3,4.2,'#d85340');mouth(hx,hy+7)
 elif name in ('tom','oggy'):
  for dx in (-12,12):poly([(hx+dx-7,hy-8),(hx+dx,hy-27),(hx+dx+7,hy-8)],body);poly([(hx+dx-3,hy-11),(hx+dx,hy-20),(hx+dx+3,hy-11)],'#ebafb2',None)
  ell(hx,hy,17,16,body);ell(hx+4,hy+6,13,9,'#e6edef');eyes(hx+4,hy-3);ell(hx+11,hy+5,5,3.7,'#db4c42' if name=='oggy' else INK);mouth(hx+2,hy+10)
  for j in (0,1):line([(hx-8,hy+5+j*3),(hx-21,hy+3+j*5)],INK,1)
 elif name=='spongebob':
  heady=torso[1]+4;roundbox(torso[0],heady,43,35,body,r=4);hx,hy=torso[0],heady
  for xx,yy,r in [(-17,-10,3),(17,10,4),(-16,9,2.5),(15,-13,2.5)]:ell(hx+xx,hy+yy,r,r,'#ad9c3d',None)
  eyes(hx+2,hy-4,1.35);ell(hx+9,hy+1,5,2.5,body);mouth(hx+4,hy+8);roundbox(hx+3,hy+10,7,4,WHITE,r=1)
 else:
  if name=='shinchan':ell(hx,hy,21,18,skin);poly([(hx-20,hy-8),(hx-17,hy-17),(hx+4,hy-19),(hx+17,hy-11),(hx+9,hy-9)],'#20242c');ell(hx+7,hy+1,4,4,INK);ell(hx-4,hy+1,4,4,INK);line([(hx-10,hy-6),(hx-1,hy-8)],INK,3);line([(hx+3,hy-8),(hx+13,hy-5)],INK,3);mouth(hx+5,hy+9)
  else:
   ell(hx,hy,16,18,skin);hair='#d9bf4d' if name=='naruto' else '#262a31' if name=='goku' else '#73503d';
   sp=[(hx-16,hy-7),(hx-21,hy-20),(hx-10,hy-18),(hx-14,hy-30),(hx-2,hy-23),(hx+1,hy-34),(hx+10,hy-23),(hx+20,hy-25),(hx+17,hy-12),(hx+8,hy-7),(hx+2,hy-12),(hx-6,hy-6)] if name in ('goku','naruto') else [(hx-16,hy-5),(hx-17,hy-16),(hx-9,hy-21),(hx+8,hy-19),(hx+19,hy-12),(hx+10,hy-8),(hx+5,hy-12),(hx-2,hy-5),(hx-7,hy-13)]
   poly(sp,hair);eyes(hx+2,hy-1);mouth(hx+3,hy+10)
   if name=='naruto':roundbox(hx,hy-10,31,7,'#365671',r=2);roundbox(hx+1,hy-10,15,5,'#c0c8cd',r=1);ell(hx+1,hy-10,2,1,'#52616b',None);line([(hx-12,hy+5),(hx-7,hy+6)],'#935d55',1);line([(hx+9,hy+5),(hx+14,hy+6)],'#935d55',1)
 draw_arm(1)
 if expression=='ATTACK':
  h=arms[1][2]
  if name in ('tom','oggy'):
   end=offset(h,24,fa+75);line([h,end],INK,5);line([h,end],'#ad815b',3);roundbox(*end,20 if name=='tom' else 14,12 if name=='tom' else 5,'#ae8658' if name=='tom' else '#e5c249',r=2)
  if name in ('goku','naruto','ben10'):ell(*h,5+2*math.sin(t*15),5+2*math.sin(t*15),'#92eaec' if name!='ben10' else '#89f084')
 # fixed world size: no resizing per pose's bbox. Anchor feet to the floor for foot travel.
 air0=float(p0 in ('JUMP','CLIMB'));air1=float(p1 in ('JUMP','CLIMB'));air=lerp(air0,air1,smooth(u));foot=lerp(max(f[1]+5 for _,_,f in legs),131,air)
 # scale based on design, keep matched height while maintaining proportions
 sc=height/112;tile=canvas.resize((round(C*sc),round(C*sc)),Image.Resampling.LANCZOS)
 if face<0:tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 im.paste(tile,(round(x-C*sc/2),round(y-foot*sc)),tile)
