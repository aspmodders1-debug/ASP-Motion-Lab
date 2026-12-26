"""Permanent hero, same silhouette/visor/scarf. New grounded strides and expressive face.
Code-native vector-like shapes. Set exact hand contact for visible object handling.
"""
import math
from PIL import Image,ImageDraw
from combat_pose_rig import sample,blade
from acting_common import facial,gaze_local,blink,face_profile,ease
HEIGHT=176
def clamp(v,a,b):return max(a,min(b,v))
def line(d,pts,c,w):d.line([(round(x),round(y)) for x,y in pts],fill=c,width=w,joint='curve')
def ik(root,target,L1,L2,sign=1):
 dx=target[0]-root[0];dy=target[1]-root[1];D=max(.0001,math.hypot(dx,dy));dd=clamp(D,abs(L1-L2)+.01,L1+L2-.01);ux,uy=dx/D,dy/D
 z=(L1*L1-L2*L2+dd*dd)/(2*dd);h=math.sqrt(max(0,L1*L1-z*z));return (root[0]+ux*z-sign*uy*h,root[1]+uy*z+sign*ux*h),(root[0]+ux*dd,root[1]+uy*dd)
P={'IDLE':'guard','RUN':'runA','WALK':'runB','JUMP':'jump','ATTACK':'cut','SLIDE':'slide','CLIMB':'climbA','CHEER':'cheer','SCARED':'stagger','SAD':'lean','POINT':'point','TALK':'point','BRACE':'block','FALL':'fall','GRIP':'guard','CROUCH':'crouch','KICK':'kick','CHARGE':'wind'}
def draw_hero(im,x,y,t,pose='IDLE',face=1,p1=None,u=0,weapon=False,target=None,hand_target=None,emotion=None,gaze=None,intensity=1.,action_phase=None,far_hand_target=None,foot_targets=None,height=HEIGHT):
 p1=p1 or pose;sc=height/116;wx=x-130*sc;wy=y-205*sc;cv=Image.new('RGBA',(260,270));d=ImageDraw.Draw(cv);a,b=P[pose],P[p1]
 if pose==p1 and pose in ('RUN','WALK'):
  a,b='runA','runB';u=(math.sin(x*face/45*math.tau)+1)/2
 # A single attack is authored in anticipation, impact and recovery phases.
 if action_phase is not None and 'ATTACK' in (pose,p1):
  q=clamp(action_phase,0,1)
  if q<.28:a,b,u='guard','wind',ease(q/.28)
  elif q<.60:a,b,u='wind','cut',ease((q-.28)/.32)
  else:a,b,u='cut','guard',ease((q-.60)/.40)
 st=sample([(0,130,205,a,face,-.82,0),(1,130,205,b,face,-.82,0)],u)
 pts=list(st[4]);expr=facial(pose if u<.5 else p1,emotion);intensity=clamp(intensity,0,1);gx,gy=gaze_local(gaze,face)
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
 # Stationary gestures are separate from locomotion. Override the hands only
 # when choreography has not already specified exact contacts.
 if pose==p1 and pose in ('IDLE','TALK') and emotion is not None:
  hx,hy=pts[2];sx,sy=pts[1]
  targets={
   'THINKING':((hx+face*9,hy+23),(sx-face*6,sy+34)),
   'EMBARRASSED':((hx+face*23,hy+6),(sx-face*13,sy+35)),
   'SURPRISED':((sx+face*38,sy-16),(sx-face*36,sy-11)),
   'CHEER':((sx+face*29,sy-31),(sx-face*29,sy-31)),
   'SCARED':((sx+face*31,sy-17),(sx-face*26,sy-13)),
   'SAD':((sx+face*12,sy+42),(sx-face*13,sy+43)),
   'ANGRY':((sx+face*31,sy+8),(sx-face*23,sy+15)),
   'DETERMINED':((sx+face*27,sy+11),(sx-face*20,sy+19)),
   'TALK':((sx+face*(30+2*math.sin(t*4)),sy-4+5*math.sin(t*3.7)),(sx-face*12,sy+33))
  }
  if expr in targets:
   for k,l,target_,explicit in ((5,6,targets[expr][0],hand_target),(3,4,targets[expr][1],far_hand_target)):
    if explicit is None:
     dst=(pts[l][0]+(target_[0]-pts[l][0])*intensity,pts[l][1]+(target_[1]-pts[l][1])*intensity)
     pts[k],pts[l]=ik(pts[1],dst,29,28,face)
 if foot_targets is not None:
  if len(foot_targets)!=2:raise ValueError('foot_targets order is (far, near)')
  for (k,l),target_ in zip(((7,8),(9,10)),foot_targets):
   if target_ is not None:
    pts[k],pts[l]=ik(pts[0],((target_[0]-wx)/sc,(target_[1]-wy)/sc),25,27,-face)
 if far_hand_target is not None:
  local=((far_hand_target[0]-wx)/sc,(far_hand_target[1]-wy)/sc)
  pts[3],pts[4]=ik(pts[1],local,29,28,-face)
 if hand_target is not None:
  local=((hand_target[0]-wx)/sc,(hand_target[1]-wy)/sc)
  pts[5],pts[6]=ik(pts[1],local,29,28,face)
 hip,sh,hd,e1,h1,e2,h2,k1,f1,k2,f2=pts
 outline='#20303b';yellow='#f7b94f';shade='#d9903f'
 def limb(path,c,w):
  line(d,path,outline,w+4);line(d,path,c,w)
  for a,b in zip(path,path[1:]):
   dx,dy=b[0]-a[0],b[1]-a[1];ll=max(.01,math.hypot(dx,dy));nx,ny=-dy/ll,dx/ll
   hl='#ffdb82' if c==yellow else '#e9aa56'
   line(d,[(a[0]+dx*.22-nx*w*.23,a[1]+dy*.22-ny*w*.23),(a[0]+dx*.77-nx*w*.23,a[1]+dy*.77-ny*w*.23)],hl,max(1,round(w*.10)))
 limb([hip,k1,f1],shade,11);limb([sh,e1,h1],shade,10);limb([hip,sh],yellow,18);limb([hip,k2,f2],yellow,12);limb([sh,e2,h2],yellow,10)
 for px,py in (h1,h2):d.ellipse((px-5,py-5,px+5,py+5),fill=yellow,outline=outline,width=2)
 sx,sy=sh
 pts_s=[(sx-10,sy-5),(sx+9,sy-4),(sx-face*25,sy+4),(sx-face*(38+4*math.sin(t*7)),sy+13)]
 line(d,pts_s,outline,8);line(d,pts_s,'#dc6b3d',5);line(d,[(pts_s[1][0],pts_s[1][1]-1),(pts_s[2][0],pts_s[2][1]-1),(pts_s[3][0],pts_s[3][1]-1)],'#f08e55',2)
 hx,hy=hd;d.ellipse((hx-20,hy-21,hx+20,hy+21),fill=yellow,outline=outline,width=3)
 d.arc((hx-16,hy-17,hx+16,hy+16),200,285,fill='#ffdc87',width=3)
 d.rounded_rectangle((hx-15,hy-9,hx+15,hy+7),radius=5,fill='#152b3c',outline='#233441',width=1)
 # The permanent black visor, square white eyes and scarf remain the same;
 # eye rectangle dimensions and angular lids carry emotion without a new face.
 h,ps,bs,br=face_profile(expr,intensity);closed=blink(t,expr,.2);shiftx=gx*face*1.4;shifty=gy*1.4
 for idx,dx in enumerate((-6.0,6.0)):
  cx=hx+dx+shiftx;cy=hy-.75+shifty;ew=2.15*(1.22 if expr in ('SCARED','SURPRISED') else 1.0)
  eh=4.3*h*(1-closed)
  if expr=='CHEER' and intensity>.6:
   d.line([(cx-ew,cy+1),(cx,cy-1.3),(cx+ew,cy+1)],fill='#fff5d6',width=2)
  elif eh<.9:d.line([(cx-ew,cy),(cx+ew,cy)],fill='#fff5d6',width=1)
  elif expr in ('ANGRY','DETERMINED','SAD'):
   slope=bs*1.65*(1 if idx==0 else -1)
   d.polygon([(cx-ew,cy-eh+slope),(cx+ew,cy-eh-slope),(cx+ew,cy+eh*.72),(cx-ew,cy+eh*.72)],fill='#fff5d6')
  else:d.rectangle((cx-ew,cy-eh,cx+ew,cy+eh*.72),fill='#fff5d6')
 if expr=='SCARED':
  d.ellipse((hx-4,hy+10,hx+4,hy+17),fill='#613c35');d.line([(hx-2.8,hy+11.4),(hx+2.8,hy+11.4)],fill='#fff5d6',width=1)
 elif expr=='SURPRISED':d.ellipse((hx-2.6,hy+9,hx+2.6,hy+16.7),fill='#613c35')
 elif expr=='CHEER':
  d.polygon([(hx-7,hy+10),(hx+7,hy+10),(hx+4,hy+17),(hx-3,hy+17)],fill='#613c35');d.line([(hx-5,hy+11),(hx+5,hy+11)],fill='#fff4e0',width=2)
 elif expr=='TALK':
  wide=4.3;opening=1.6+1.8*abs(math.sin(t*4.2));d.ellipse((hx-wide,hy+11-opening,hx+wide,hy+11+opening),fill='#754936')
 elif expr=='SAD':d.arc((hx-5,hy+12,hx+5,hy+19),190,350,fill='#754936',width=2)
 elif expr in ('ANGRY','DETERMINED'):d.line([(hx-4,hy+14),(hx+4,hy+11)],fill='#754936',width=2)
 elif expr=='THINKING':d.ellipse((hx+face*3-1,hy+12,hx+face*3+2,hy+14),fill='#754936')
 elif expr=='EMBARRASSED':
  d.arc((hx-5,hy+9,hx+5,hy+16),10,170,fill='#754936',width=2)
  for side in (-1,1):
   for j in (0,1):d.line([(hx+side*(9+j*2),hy+10),(hx+side*(8+j*2),hy+13)],fill='#ce8057',width=1)
 if target:ang=math.atan2((target[1]-wy)/sc-h2[1],((target[0]-wx)/sc-h2[0])*face)
 else:ang=1.12 if face==-1 else -.45
 tip=blade(d,h2,ang,face,'#77dbe7') if weapon else h2
 bb=cv.getchannel('A').getbbox();bbox=tuple(round((wx if i%2==0 else wy)+z*sc) for i,z in enumerate(bb))
 cv=cv.resize((round(cv.width*sc),round(cv.height*sc)),Image.Resampling.LANCZOS);im.alpha_composite(cv,(round(wx),round(wy)))
 world=lambda a:(wx+a[0]*sc,wy+a[1]*sc)
 return {'head':world(hd),'hand':world(h2),'far_hand':world(h1),'near_foot':world(f2),'far_foot':world(f1),'tip':world(tip),'bbox':bbox}
