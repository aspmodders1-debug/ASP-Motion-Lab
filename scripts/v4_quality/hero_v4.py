"""Permanent hero, same silhouette/visor/scarf. New grounded strides and expressive face.
Code-native vector-like shapes. Set exact hand contact for visible object handling.
"""
import math
from PIL import Image,ImageDraw
from combat_pose_rig import sample,blade
HEIGHT=176
def clamp(v,a,b):return max(a,min(b,v))
def line(d,pts,c,w):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=w,joint='curve')
def ik(root,target,L1,L2,sign=1):
 dx=target[0]-root[0];dy=target[1]-root[1];D=max(.0001,math.hypot(dx,dy));dd=clamp(D,abs(L1-L2)+.01,L1+L2-.01);ux,uy=dx/D,dy/D
 z=(L1*L1-L2*L2+dd*dd)/(2*dd);h=math.sqrt(max(0,L1*L1-z*z));return (root[0]+ux*z-sign*uy*h,root[1]+uy*z+sign*ux*h),(root[0]+ux*dd,root[1]+uy*dd)
P={'IDLE':'guard','RUN':'runA','WALK':'runB','JUMP':'jump','ATTACK':'cut','SLIDE':'slide','CLIMB':'climbA','CHEER':'cheer','SCARED':'stagger','SAD':'lean','POINT':'point','TALK':'point','BRACE':'block','FALL':'fall','GRIP':'guard','CHARGE':'wind'}
def draw_hero(im,x,y,t,pose='IDLE',face=1,p1=None,u=0,weapon=False,target=None,hand_target=None):
 p1=p1 or pose;sc=HEIGHT/116;wx=x-130*sc;wy=y-205*sc;cv=Image.new('RGBA',(260,270));d=ImageDraw.Draw(cv);a,b=P[pose],P[p1]
 if pose==p1 and pose in ('RUN','WALK'):
  a,b='runA','runB';u=(math.sin(x*face/45*math.tau)+1)/2
 st=sample([(0,130,205,a,face,-.82,0),(1,130,205,b,face,-.82,0)],u)
 pts=list(st[4])
 # distance-based two-foot stance, fixed world grid during planted phase;
 # use stationary neutral coordinates when not moving.
 if pose==p1 and pose in ('RUN','WALK'):
  stride=56 if pose=='RUN' else 45;dist=x*face
  for j,(k,f) in enumerate(((7,8),(9,10))):
   ph=(dist/stride+.5*j)%1;start=dist-ph*stride;z=clamp((ph-.56)/.44,0,1);z=z*z*(3-2*z)
   target_x=face*(start+stride*.25+z*stride)
   target_y=y-2-11*math.sin(math.pi*z)
   local=((target_x-wx)/sc,(target_y-wy)/sc)
   pts[k],pts[f]=ik(pts[0],local,25,27,-face)
 if hand_target is not None:
  local=((hand_target[0]-wx)/sc,(hand_target[1]-wy)/sc)
  pts[5],pts[6]=ik(pts[1],local,29,28,face)
 hip,sh,hd,e1,h1,e2,h2,k1,f1,k2,f2=pts
 outline='#20303b';yellow='#f7b94f';shade='#d9903f'
 def limb(path,c,w):
  line(d,path,outline,w+4);line(d,path,c,w)
 limb([hip,k1,f1],shade,11);limb([sh,e1,h1],shade,10);limb([hip,sh],yellow,18);limb([hip,k2,f2],yellow,12);limb([sh,e2,h2],yellow,10)
 for px,py in (h1,h2):d.ellipse((px-5,py-5,px+5,py+5),fill=yellow,outline=outline,width=2)
 hx,hy=hd;d.ellipse((hx-20,hy-21,hx+20,hy+21),fill=yellow,outline=outline,width=3)
 d.arc((hx-16,hy-17,hx+16,hy+16),200,285,fill='#ffdc87',width=3)
 d.rounded_rectangle((hx-15,hy-9,hx+15,hy+7),radius=5,fill='#152b3c',outline='#233441',width=1)
 ex=3 if pose=='SCARED' else 2
 for dx in (-6,6):
  ey=1.4 if pose=='CHEER' else 4.5
  d.rectangle((hx+dx-ex,hy-4,hx+dx+ex,hy-4+ey*2),fill='#fff5d6')
 if pose=='SCARED':d.ellipse((hx+face*2-3,hy+10,hx+face*2+3,hy+16),fill='#613c35')
 elif pose in ('CHEER','TALK'):d.arc((hx-6,hy+7,hx+7,hy+16),10,170,fill='#754936',width=2)
 elif pose=='SAD':d.arc((hx-5,hy+11,hx+5,hy+19),190,350,fill='#754936',width=2)
 sx,sy=sh
 pts_s=[(sx-10,sy-5),(sx+9,sy-4),(sx-face*25,sy+4),(sx-face*(38+4*math.sin(t*7)),sy+13)]
 line(d,pts_s,outline,8);line(d,pts_s,'#dc6b3d',5)
 if target:ang=math.atan2((target[1]-wy)/sc-h2[1],((target[0]-wx)/sc-h2[0])*face)
 else:ang=1.12 if face==-1 else -.45
 tip=blade(d,h2,ang,face,'#77dbe7') if weapon else h2
 cv=cv.resize((round(cv.width*sc),round(cv.height*sc)),Image.Resampling.LANCZOS);im.alpha_composite(cv,(round(wx),round(wy)))
 world=lambda a:(wx+a[0]*sc,wy+a[1]*sc)
 return {'head':world(hd),'hand':world(h2),'far_hand':world(h1),'near_foot':world(f2),'far_foot':world(f1),'tip':world(tip)}
