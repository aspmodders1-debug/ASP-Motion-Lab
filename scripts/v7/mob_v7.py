"""Original articulated voxel combatants. Separate shoulder/elbow/fist pose
tracks; telegraph -> hit -> recoil. Original shapes, no game sprite pixels."""
import math
from PIL import ImageDraw
from v6_character_catalog import draw_creature
from hero_v7 import ik
def cl(v,a=0,b=1):return max(a,min(b,v))
def line(d,pts,c,w):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=max(1,round(w)),joint='curve')
def rect(d,x,y,w,h,c,o='#3f5258',z=2):d.rectangle((round(x),round(y),round(x+w),round(y+h)),fill=c,outline=o,width=z)
def polygon(d,pts,c,o='#3f5258',z=2):d.polygon([(round(x),round(y)) for x,y in pts],fill=c,outline=o,width=z)
def limb(d,a,b,w,c):
 vx=b[0]-a[0];vy=b[1]-a[1];l=max(1,math.hypot(vx,vy));nx=-vy/l*w/2;ny=vx/l*w/2
 p=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)]
 polygon(d,p,c,z=2);line(d,[p[0],p[1]],'#c4d0c4',2)
def golem(im,x,y,t,face,verb,u,target=None,emotion='neutral'):
 d=ImageDraw.Draw(im);base='#a0b3a5';dark='#657d79';light='#c9d5bf';edge='#3d5053'
 h=224;bob=4*abs(math.sin(x*.12)) if verb in ('walk','run') else 0;y-=bob
 recoil=30*math.sin(math.pi*u) if verb=='recoil' else 0;x-=face*recoil
 def box(px,py,w,hh,c=base):
  rect(d,px,py,w,hh,c,edge,3);line(d,[(px+4,py+4),(px+w-4,py+4)],light,3);line(d,[(px+w-4,py+5),(px+w-4,py+hh-5)],dark,3)
 for f in (-1,1):
  fx=x+f*27+8*math.sin(x*.12+f*math.pi*.5)*(verb in ('run','walk'))
  box(fx-18,y-47,36,43,dark);box(fx-21,y-8,42,11,base)
 crouch=32*min(1,math.sin(math.pi*u)*1.7) if verb in ('pickup','give','press','open','catch') and target and target[1]>y-75 else 0
 torso_y=y+crouch
 head=(x,torso_y-205);box(x-45,torso_y-176,90,132-crouch);box(x-33,torso_y-239,66,66)
 for f in (-1,1):
  ex=x+f*16;ey=torso_y-219
  rect(d,ex-5,ey-4,10,9,'#cbdc9f',edge,1);rect(d,ex+face*1.5,ey-2,4,5,'#425b51',edge,1)
  if emotion in ('fear','surprise'):line(d,[(ex-7,ey-8),(ex+7,ey-9)],edge,2)
  elif verb=='attack':line(d,[(ex-7,ey-10),(ex+7,ey-5)],edge,3)
 rect(d,x-5,torso_y-210,10,16,dark,edge);rect(d,x-12,torso_y-185,24,5,dark,edge)
 if emotion in ('joy','sad','fear'):line(d,[(x-9,y-183+(4 if emotion=='sad' else 0)),(x,y-179 if emotion=='joy' else y-186),(x+9,y-183+(4 if emotion=='sad' else 0))],edge,2)
 for px,py in ((x-31,y-156),(x+14,y-90),(x-29,y-67)):rect(d,px,py,12,7,'#6b925d',edge,1)
 hands=[]
 for f in (-1,1):
  root=(x+f*48,torso_y-157);default=(x+f*62,y-54)
  if verb=='attack' and f==face:
   wind=(x+f*60,y-187);tip=target if target is not None else (x+f*121,y-143)
   if u<.28:q=u/.28;goal=(default[0]+(wind[0]-default[0])*q,default[1]+(wind[1]-default[1])*q)
   elif u<.61:q=(u-.28)/.33;goal=(wind[0]+(tip[0]-wind[0])*q,wind[1]+(tip[1]-wind[1])*q)
   else:q=(u-.61)/.39;goal=(tip[0]+(default[0]-tip[0])*q,tip[1]+(default[1]-tip[1])*q)
  elif verb in ('press','pickup','give','push','pull','drag','open','catch') and f==face and target:
   q=min(1,math.sin(math.pi*u)*1.8);goal=(default[0]+(target[0]-default[0])*q,default[1]+(target[1]-default[1])*q)
  elif verb=='block':goal=(x+f*49,y-175)
  elif verb=='recoil':goal=(x+f*78,y-130)
  elif verb in ('run','walk'):goal=(x+f*(62+13*math.sin(x*.1+f*math.pi)),y-54)
  else:goal=default
  joint,end=ik(root,goal,53,62,f)
  limb(d,root,joint,25,base);limb(d,joint,end,29,base);box(end[0]-14,end[1]-13,28,26,base);hands.append(end)
 return {'head':head,'hand':hands[1 if face==1 else 0],'far_hand':hands[0 if face==1 else 1],'bbox':(x-100,y-239,x+100,y+5)}
def draw_mob(im,kind,x,y,t,face,verb,u,target=None,emotion='neutral',scale=1):
 if kind=='golem':return golem(im,x,y,t,face,verb,u,target,emotion)
 d=ImageDraw.Draw(im);draw_creature(d,x,y,t,kind,scale,face=face,awake=True,moving=verb in ('walk','run','recoil','drag','jump','attack','push','pull'))
 hh={'fox':70,'rabbit':75,'slime':75,'bone_guard':164,'moss_spark':184,'bat':72,'pig':52,'wolf':69,'spider':70}.get(kind,110)
 return {'head':(x,y-hh*.75),'hand':(x+face*30,y-hh*.48),'far_hand':(x-face*25,y-hh*.48)}
