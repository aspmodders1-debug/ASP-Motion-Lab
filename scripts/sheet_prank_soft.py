"""Original horror-comedy silent 36-second vertical narrative. Code-native characters and world.
Yellow Hero, Oggy and Shinchan. No source-reference footage or music used.
"""
import math,random,json,argparse,subprocess
from pathlib import Path
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter
from render import segment,smooth,lerp
from v4_assets import tile,tint
from combat_pose_rig import sample,draw_actor
from guest_joint_rig import draw_guest
W,H,FPS,DUR=720,1280,30,36
WW,HH,FLOOR=1720,1440,1000
def clip(x,a=0,b=1):return max(a,min(b,x))
def ease(t,a,b):return smooth(clip((t-a)/(b-a)))
def lerpp(a,b,q):return tuple(lerp(x,y,q) for x,y in zip(a,b))
def k(t,x,y,p='guard',f=1):return(t,x,y,p,f,-.8,0)
def g(t,x,y,p='IDLE',f=1):return(t,x,y,p,f)
def tr(data,t):
 a,b,u=segment(data,t);q=smooth(u);return lerp(a[1],b[1],q),lerp(a[2],b[2],q),a[3],b[3],u,a[4] if u<.65 else b[4]
# Story: a white "ghost" chases them, is snagged by a low beam, Oggy uses
# his signature swatter to lift its sheet, revealing mischievous Shinchan.
# Oggy tries to return the prank, cannot see through the backwards sheet
# and tumbles into a chest. The friends rescue him and share a laugh.
HERO=[k(0,340,943,'jump',1),k(.55,392,870,'jump',1),k(1.23,448,1000,'crouch'),k(1.7,505,1000,'runA'),k(2.6,613,1000,'runB'),k(3.8,734,1000,'runA'),k(4.6,820,1000,'slide'),k(5.7,935,1000,'slide'),k(6.2,1010,1000,'crouch'),k(6.9,1075,1000,'guard',-1),k(7.5,1077,1000,'point',-1),k(8.5,1068,1000,'lean',-1),k(9.2,1068,1000,'point',-1),k(10.6,1058,1000,'guard',-1),k(12.8,1120,1000,'guard',-1),k(14.2,1130,1000,'cheer',-1),k(15.2,1080,1000,'guard',1),k(16.5,1220,1000,'runA'),k(17.3,1245,1000,'guard',-1),k(18.7,1245,1000,'stagger',-1),k(20.0,1300,1000,'runA'),k(21.1,1340,1000,'jump'),k(22.1,1400,1000,'crouch'),k(23.0,1380,1000,'guard',1),k(24.4,1410,1000,'guard',1),k(24.8,1430,935,'jump',1),k(25.4,1460,958,'guard',1),k(26.7,1464,958,'guard',1),k(27.2,1464,958,'guard',1),k(27.5,1452,958,'guard',1),k(28.3,1360,1000,'lean'),k(29.1,1342,1000,'cheer'),k(30.4,1345,1000,'guard'),k(31.1,1385,1000,'lean',1),k(32.15,1385,1000,'point',1),k(32.85,1363,938,'jump',1),k(33.65,1350,1000,'crouch',1),k(34.6,1350,1000,'cheer',1),k(36,1392,1000,'runA',1)]
OGGY=[g(0,440,1000,'SCARED'),g(.65,480,937,'JUMP'),g(1.2,550,1000,'RUN'),g(2.5,680,1000,'RUN'),g(3.6,790,1000,'RUN'),g(4.25,825,1000,'SLIDE'),g(5.55,985,1000,'SLIDE'),g(6.1,1032,1000,'BRACE'),g(6.9,1150,1000,'SCARED',-1),g(7.8,1150,1000,'TALK',-1),g(9.0,1145,1000,'BRACE',-1),g(10.1,1000,1000,'WALK',-1),g(11.25,937,1000,'ATTACK',-1),g(12.6,1035,1000,'ATTACK',-1),g(13.6,1020,1000,'IDLE',-1),g(14.8,1040,1000,'CHEER',-1),g(16,1155,1000,'POINT',-1),g(17.0,1190,1000,'GRIP',-1),g(18.0,1190,1000,'IDLE',1),g(19.1,1240,1000,'RUN'),g(20.5,1365,1000,'RUN'),g(21.75,1450,1000,'RUN'),g(22.4,1485,1000,'FALL'),g(23.1,1520,1000,'FALL'),g(24.4,1520,1000,'IDLE'),g(27.2,1520,1000,'IDLE'),g(28.15,1490,1000,'FALL',-1),g(29.0,1510,1000,'SAD',-1),g(30.2,1505,1000,'CHEER',-1),g(30.9,1505,1000,'POINT',1),g(31.9,1505,1000,'BRACE',1),g(32.8,1483,910,'JUMP',1),g(33.65,1484,1000,'BRACE',1),g(34.6,1484,1000,'CHEER',1),g(36,1540,1000,'RUN',1)]
SHIN=[g(0,205,1000,'RUN'),g(1.4,345,1000,'RUN'),g(2.5,475,1000,'RUN'),g(3.5,608,1000,'RUN'),g(4.6,739,1000,'RUN'),g(5.75,850,1000,'RUN'),g(6.55,890,1000,'SCARED'),g(7.6,893,1000,'SCARED'),g(9.0,893,1000,'BRACE'),g(11.6,893,1000,'IDLE'),g(13.0,893,1000,'CHEER'),g(14.8,920,1000,'CHEER'),g(16.6,1070,1000,'RUN'),g(17.8,1114,1000,'SCARED'),g(19.2,1150,1000,'JUMP'),g(20.1,1200,1000,'RUN'),g(21.2,1290,1000,'RUN'),g(22.7,1330,1000,'SCARED'),g(24.3,1330,1000,'TALK'),g(25.3,1415,1000,'WALK'),g(27.4,1388,1000,'GRIP'),g(28.4,1405,1000,'BRACE'),g(29.1,1424,1000,'CHEER'),g(30.7,1424,1000,'POINT'),g(31.8,1424,1000,'SCARED'),g(32.85,1418,944,'JUMP'),g(33.7,1418,1000,'IDLE'),g(34.5,1418,1000,'CHEER'),g(36,1463,1000,'RUN')]
# camera shots focus on cause/effect; no explanatory text.
SHOTS=[
 (0,1.4,335,902,1.88,444,907,1.94,'hook'),
 (1.4,3.8,472,910,1.93,690,910,2.0,'chase'),
 (3.8,6.1,775,912,1.98,927,912,2.06,'slide'),
 (6.1,7.6,955,884,2.12,1010,902,2.15,'snag'),
 (7.6,8.30,896,965,3.65,896,968,3.65,'shoe clue close up'),(8.30,9.4,1015,907,2.12,1015,925,2.12,'hero notices shoes'),
 (9.4,11.0,1030,915,2.15,963,915,2.2,'swatter ready'),
 (11.0,13.6,950,900,2.4,990,910,2.3,'reveal'),
 (13.6,16.0,1020,915,2.10,1080,915,2.2,'laugh'),
 (16.0,18.3,1170,905,2.62,1190,910,2.52,'reverse prank'),
 (18.3,21.3,1200,915,2.3,1350,915,2.22,'blind run'),
 (21.3,24.2,1420,891,2.26,1460,902,2.35,'chest crash'),
 (24.2,27.8,1437,905,2.20,1450,905,2.27,'pull out'),
 (27.8,30.7,1455,910,2.35,1468,910,2.36,'relief'),
 (30.7,31.75,1475,902,2.20,1586,953,3.05,'sheet moves by itself'),
 (31.75,33.25,1495,902,2.18,1495,902,2.18,'second scare'),
 (33.25,36,1495,885,2.13,1510,892,2.14,'tiny bat reveal and relief')]
def shot(t):
 return next((a for a in SHOTS if a[0]<=t<a[1]),SHOTS[-1])
def line(d,points,c,w=2):d.line([(round(x),round(y)) for x,y in points],fill=c,width=w,joint='curve')
@lru_cache(maxsize=2)
def bg():
 im=Image.new('RGB',(WW,HH),'#172b39');d=ImageDraw.Draw(im);r=random.Random(2098)
 for y in range(0,HH,34):
  for x in range(-60,WW,64):
   c=tint((47,59,75),r.uniform(.84,1.15));im.paste(tile(c,r.randrange(21),'stone',64).resize((64,34)),(x+32*(y//34%2),y))
 d=ImageDraw.Draw(im)
 for x in range(180,WW,310):
  d.polygon([(x-71,FLOOR-45),(x-71,553),(x-38,495),(x+38,495),(x+71,553),(x+71,FLOOR-45)],fill='#152c3b',outline='#788690',width=7)
  for xx in range(x-50,x+50,25):line(d,[(xx,553),(xx,FLOOR-48)],'#354f5c',4)
  d.rectangle((x-82,FLOOR-70,x+82,FLOOR-43),fill='#526975',outline='#35454d',width=3)
  # cobwebs are original thin pixel lines; subdued texture
  for j in range(4):
   line(d,[(x-70,550),(x-70+j*18,550+j*18)],'#71828b',1)
  for q in (.35,.65,1):
   line(d,[(x-70,550+72*q),(x-70+72*q,550)],'#82919c',1)
 for x in (120,550,1040,1365,1620):
  d.rectangle((x-9,735,x+9,765),fill='#9a8061',outline='#393940',width=3)
  d.rectangle((x-6,728,x+6,748),fill='#f2c580')
 for yy in range(FLOOR,HH,42):
  for xx in range(-40,WW,42):im.paste(tile(tint((61,77,72),r.uniform(.82,1.14)),r.randrange(20),'stone',42),(xx,yy))
 d=ImageDraw.Draw(im);d.rectangle((0,FLOOR,WW,FLOOR+7),fill='#9cac8c');d.rectangle((0,FLOOR+8,WW,FLOOR+13),fill='#41584f')
 for i in range(100):
  xx=r.randrange(WW);yy=FLOOR+r.randrange(19,145);d.rectangle((xx,yy,xx+r.randint(4,15),yy+3),fill='#788b79')
 # taper contrast below the active stage.
 for yy in range(FLOOR+15,HH):
  f=.36*clip((yy-FLOOR)/280)
  row=im.crop((0,yy,WW,yy+1));im.paste(Image.blend(row,Image.new('RGB',(WW,1),'#162a33'),f),(0,yy))
 return im
@lru_cache(maxsize=48)
def glow(col,rad,alpha):
 s=rad*4;im=Image.new('RGBA',(s,s));d=ImageDraw.Draw(im);d.ellipse((rad,rad,3*rad,3*rad),fill=(*col,alpha));return im.filter(ImageFilter.GaussianBlur(rad*.65))
def lamp_glow(im,x,y,r,alpha):
 im.alpha_composite(glow((245,198,116),r,round(alpha/8)*8),(int(x-2*r),int(y-2*r)))
def beam(im):
 d=ImageDraw.Draw(im)
 # Beam spans the two slide poses. The standing ghost sheet catches on its
 # visible splinter, while the low hero and Oggy pass safely.
 d.rectangle((826,799,1010,836),fill='#918365',outline='#463e3e',width=4)
 d.line((835,805,1000,805),fill='#c1af83',width=4)
 for xx in range(838,1004,38):d.line((xx,799,xx,835),fill='#75684f',width=2)
 # hooked splinter facing the approaching ghost; serves as visual snag.
 d.polygon([(839,829),(824,853),(850,837)],fill='#c1a77b',outline='#54483d',width=2)
 for xx in (826,1010):
  for yy in range(610,799,32):im.paste(tile((79,84,86),yy%17,'stone',32),(xx-16,yy))
def sheet_poly(x,y,s,t,snag=False):
 # y is floor reference; top drapes over the disguised person, bottom hangs
 # with shoes visible. Every fold is deterministic and moves with cloth.
 wave=math.sin(t*9)*4*s
 return [(x-47*s,y-117*s),(x-43*s,y-158*s),(x-23*s,y-177*s),(x+19*s,y-177*s),(x+43*s,y-159*s),(x+50*s,y-119*s),
 (x+56*s,y-30*s+wave),(x+26*s,y-17*s-wave),(x+2*s,y-28*s+wave),(x-20*s,y-17*s-wave),(x-42*s,y-29*s+wave),(x-61*s,y-17*s)]
def ghost(im,x,y,t,scale=1.0,eye=True,wearer='shinchan'):
 d=ImageDraw.Draw(im);s=scale
 d.ellipse((x-31*s,y-2,x+31*s,y+4),fill='#28323e')
 # Visible red/yellow hem and shoes are the clue, not a supernatural apparition.
 for j,dx in enumerate((-21,18)):
  yy=y-3-5*abs(math.sin(t*11+j*math.pi/2))*s
  d.rounded_rectangle((x+dx*s-10*s,yy-13*s,x+dx*s+12*s,yy),radius=3*s,fill='#f0b94e' if wearer=='shinchan' else '#75b7d2',outline='#5d4439',width=max(1,round(2*s)))
  d.ellipse((x+dx*s-13*s,yy-4*s,x+dx*s+15*s,yy+4*s),fill='#fff0dd',outline='#493c3d',width=max(1,round(2*s)))
 p=sheet_poly(x,y-2.8*abs(math.sin(t*9))*s if eye else y,s,t);d.polygon(p,fill='#e4e4d7',outline='#394451',width=max(2,round(3*s)))
 d.polygon([(x-43*s,y-159*s),(x-18*s,y-170*s),(x-30*s,y-35*s),(x-51*s,y-25*s)],fill='#bdc8c9')
 d.polygon([(x+18*s,y-165*s),(x+40*s,y-151*s),(x+45*s,y-32*s),(x+28*s,y-24*s)],fill='#c5cdd1')
 line(d,[(x-14*s,y-159*s),(x-18*s,y-105*s),(x-10*s,y-40*s)],'#f3f1e8',max(2,round(3*s)))
 if eye:
  for dx in (-19,19):d.ellipse((x+dx*s-9*s,y-139*s,x+dx*s+9*s,y-115*s),fill='#233744')
  d.ellipse((x-6*s,y-103*s,x+6*s,y-93*s),fill='#2f3a43')
def free_sheet(im,pin,free,t,fold=False):
 d=ImageDraw.Draw(im);x,y=pin;xx,yy=free
 vx,vy=xx-x,yy-y;L=max(1,math.hypot(vx,vy));ux,uy=vx/L,vy/L;nx,ny=-uy,ux
 w=38*(.58 if fold else 1.0);wig=5*math.sin(t*12)
 pts=[(x-nx*10,y-ny*10),(x+nx*10,y+ny*10),(x+vx*.45+nx*w,y+vy*.45+ny*w),(xx+nx*(w+wig),yy+ny*(w+wig)),(xx-nx*w,yy-ny*w),(x+vx*.45-nx*w,y+vy*.45-ny*w)]
 d.polygon(pts,fill='#e4e4d7',outline='#344552',width=3);line(d,[(x+vx*.2,y+vy*.2),(xx,yy)],'#f7f4e7',3)
def swatter(d,hand,tip):
 ux=(tip[0]-hand[0]);uy=(tip[1]-hand[1]);ll=max(1,math.hypot(ux,uy));ux/=ll;uy/=ll;nx,ny=-uy,ux
 line(d,[hand,tip],'#67463c',8);line(d,[hand,tip],'#b99061',4)
 cx=tip[0]-ux*13;cy=tip[1]-uy*13
 p=[(cx+ux*a+nx*b,cy+uy*a+ny*b) for a,b in [(-19,-15),(19,-15),(19,15),(-19,15)]]
 d.polygon(p,fill='#f6d56a',outline='#6a543b',width=3)
 for a in (-10,0,10):
  for b in (-8,0,8):
   xx=cx+ux*a+nx*b;yy=cy+uy*a+ny*b;d.ellipse((xx-2,yy-2,xx+2,yy+2),fill='#a2894b')
def chest(d,x,y,open_amt=1.,shake=0.):
 x=x+shake
 d.rectangle((x-62,y-110,x+62,y),fill='#875d42',outline='#362f34',width=4)
 d.rectangle((x-56,y-104,x+56,y-8),fill='#9d724f',outline='#5b473c',width=3)
 for xx in (x-29,x+29):d.rectangle((xx-5,y-109,xx+5,y-8),fill='#b4a078',outline='#624c36',width=2)
 d.rounded_rectangle((x-10,y-69,x+10,y-47),radius=4,fill='#d6b677',outline='#5b4d3c',width=3)
 # open lid hinged to back, dark inside.
 if open_amt>.03:
  d.rectangle((x-57,y-115,x+57,y-103),fill='#1c2934',outline='#604b3c',width=3)
  p=[(x-62,y-111),(x+62,y-111),(x+57,y-111-54*open_amt),(x-57,y-111-54*open_amt)]
  d.polygon(p,fill='#9e7752',outline='#594333',width=4);line(d,[p[2],p[3]],'#d0af78',4)
 else:d.rounded_rectangle((x-62,y-132,x+62,y-104),radius=6,fill='#ab8159',outline='#524037',width=4)
def chest_front(d,x,y):
 d.rectangle((x-62,y-110,x+62,y),fill='#875d42',outline='#362f34',width=4)
 d.rectangle((x-56,y-104,x+56,y-8),fill='#9d724f',outline='#5b473c',width=3)
 for xx in (x-29,x+29):d.rectangle((xx-5,y-109,xx+5,y-8),fill='#b4a078',outline='#624c36',width=2)
 d.rounded_rectangle((x-10,y-69,x+10,y-47),radius=4,fill='#d6b677',outline='#5b4d3c',width=3)
def tumble(im,x,y,t,angle,pose='FALL',blend=0):
 # Each frame is independently articulated, then rotated around the real hip
 # pivot; no still photo spins or limbs detached from their parent.
 layer=Image.new('RGBA',(330,330))
 a=draw_guest(layer,'oggy',165,245,-1,pose,'IDLE',blend,t,height=145)
 hip=a['hip'];rot=layer.rotate(-angle,Image.Resampling.BICUBIC,center=hip);im.alpha_composite(rot,(round(x-hip[0]),round(y-hip[1])))
 rad=math.radians(angle);c=math.cos(rad);s=math.sin(rad)
 def world(v):
  dx,dy=v[0]-hip[0],v[1]-hip[1];return (x+dx*c-dy*s,y+dx*s+dy*c)
 return {k:world(v) for k,v in a.items()}
def sparks(d,x,y,u,c='#f9cf83'):
 for j in range(7):
  a=j*math.tau/7;xx=x+(10+24*u)*math.cos(a);yy=y+(12+27*u)*math.sin(a)
  z=max(1,3-2*u);d.rectangle((xx-z,yy-z,xx+z,yy+z),fill=c)
@lru_cache(maxsize=16)
def distances(track):
 out=[0.]
 for a,b in zip(track,track[1:]):out.append(out[-1]+abs(b[1]-a[1]))
 return out
def feet(track_data,t,offset=6,stride=45,phase_only=False):
 a,b,u=segment(track_data,t)
 speed=abs(b[1]-a[1])/max(.01,b[0]-a[0])
 if abs(a[2]-FLOOR)>.1 or abs(b[2]-FLOOR)>.1 or speed<35 or not any(str(p).upper() in ('WALK','RUN','RUNA','RUNB') for p in (a[3],b[3])):return None
 trc=tuple(track_data);ds=distances(trc);i=trc.index(a);dist=ds[i]+abs(b[1]-a[1])*smooth(u)
 def xat(v):
  v=clip(v,0,ds[-1])
  for j in range(len(ds)-1):
   if ds[j+1]>=v and ds[j+1]>ds[j]:return lerp(trc[j][1],trc[j+1][1],(v-ds[j])/(ds[j+1]-ds[j]))
  return trc[-1][1]
 out=[];phs=[]
 for j in range(2):
  ph=(dist/stride+j*.5)%1;start=dist-ph*stride;phs.append(ph)
  x0=xat(start+stride*.28)+(j*2-1)*4;x1=xat(start+stride*1.28)+(j*2-1)*4
  if ph<.56:out.append((x0,FLOOR-offset))
  else:
   q=(ph-.56)/.44;out.append((lerp(x0,x1,smooth(q)),FLOOR-offset-12*math.sin(math.pi*q)))
 return phs if phase_only else out
def phase_cues():
 rows=[]
 for tag,data,gain,stride in [('hero',HERO,-2,44),('oggy',OGGY,-4,43),('shinchan',SHIN,-7,32)]:
  old=None
  for i in range(FPS*DUR):
   t=i/FPS;ph=feet(data,t,stride=stride,phase_only=True)
   # do not add adult shoes while a sheet totally obscures the actor, or in chest.
   visible_actor=(tag!='shinchan' or t>=11.6) and (tag!='oggy' or t<18 or t>=28.25)
   s=shot(t);q=ease(t,s[0],s[1]);cx=lerp(s[2],s[5],q);z=lerp(s[4],s[7],q);x=tr(data,t)[0]
   if ph and old and visible_actor and abs(x-cx)<W/z*.48:
    if any(a<.2 and b>.8 for a,b in zip(ph,old)):rows.append((round(t,3),'step_stone',gain,clip((x-cx)/(W/z*.5),-.68,.68)))
   old=ph
 out=[]
 for row in sorted(rows):
  if out and row[0]-out[-1][0]<.13:
   if row[2]>out[-1][2]:out[-1]=row
  else:out.append(row)
 return out
def hero_state(t):
 # Distance-dependent alternating gait; use fixed world stance rather than
 # stretching the limb. Keep authored cinematic poses during jump / crouch.
 st=sample(HERO,t);targets=feet(HERO,t,offset=0,stride=44)
 if not targets:return st
 x,y,f,theta,ps,angle=st;ps=list(ps);hip,sh=ps[:2];phs=feet(HERO,t,stride=44,phase_only=True)
 for j,foot in enumerate(targets):
  dx,dy=foot[0]-hip[0],foot[1]-hip[1];D=max(.001,math.hypot(dx,dy));L1,L2=25,27;dd=min(D,L1+L2-.001);ux,uy=dx/D,dy/D;m=(L1*L1-L2*L2+dd*dd)/(2*dd);bend=math.sqrt(max(0,L1*L1-m*m))
  ps[7+j*2]=(hip[0]+ux*m+f*uy*bend,hip[1]+uy*m-f*ux*bend);ps[8+j*2]=(hip[0]+ux*dd,hip[1]+uy*dd)
  sw=math.sin(phs[j]*math.tau);ex=sh[0]+f*18*sw;ey=sh[1]+19;ps[3+j*2]=(ex,ey);ps[4+j*2]=(ex+f*18*sw,ey+14)
 return x,y,f,theta,ps,angle
def hero_grip(st,target):
 ps=list(st[4]);sh=ps[1];dx,dy=target[0]-sh[0],target[1]-sh[1];D=max(.001,math.hypot(dx,dy));l1,l2=29,28;dd=min(D,l1+l2-.001);ux,uy=dx/D,dy/D;m=(l1*l1-l2*l2+dd*dd)/(2*dd);b=math.sqrt(max(0,l1*l1-m*m));ps[5]=(sh[0]+ux*m-uy*b,sh[1]+uy*m+ux*b);ps[6]=(sh[0]+ux*dd,sh[1]+uy*dd);return (*st[:4],ps,st[5])
class Prank:
 def render(self,i):
  t=i/FPS;s=shot(t);q=ease(t,s[0],s[1]);cx=lerp(s[2],s[5],q);cy=lerp(s[3],s[6],q);z=lerp(s[4],s[7],q)
  im=bg().convert('RGBA')
  for x in (120,550,1040,1365,1620):
   if abs(x-cx)<460:lamp_glow(im,x,737,85,70+8*math.sin(t*4+x))
  beam(im);d=ImageDraw.Draw(im)
  # chest stays closed until comic impact; opening angle follows visible collision.
  open_amt=ease(t,22.25,22.82)*(1-ease(t,28.5,29.1))
  shake=5*math.sin(t*35)*(1-ease(t,22.7,23.2)) if 22.4<t<23.2 else 0
  chest(d,1520,FLOOR,open_amt,shake)
  d.rectangle((1400,FLOOR-42,1481,FLOOR),fill='#876848',outline='#483f39',width=3);d.line((1404,FLOOR-38,1476,FLOOR-38),fill='#b9a376',width=3)
  hx=hero_state(t);ox,oy,op,oq,ou,of=tr(OGGY,t);sx,sy,sp,sq,su,sf=tr(SHIN,t)
  # Shadow cast onto floor for visible grounding (not floating paper sprites).
  for xx in (hx[0],ox,sx):
   d.ellipse((xx-25,FLOOR-3,xx+25,FLOOR+4),fill='#253843')
  # the ghost under the sheet is hidden Shinchan.
  if t<11.6:
   ghost(im,sx,sy,t,1.04)
   if 5.9<t<11.6:
    # visibly trapped sheet corner on the wooden hook. Small tug oscillation.
    line(d,[(836,834),(sx-42,sy-170)],'#e8e7d9',6)
  else:
   # Reveal actual Shinchan; he is smiling, not threatening.
   sa=draw_guest(im,'shinchan',sx,sy,sf,sp,sq,su,t,height=117,hand_target=(hx[0]-7,FLOOR-39) if 25.4<t<27.2 else None,foot_targets=feet(SHIN,t,stride=32))
  # Oggy uses his swatter to unhook the corner; the sheet follows its tip.
  sheet_anchor=(836,834)
  if 10.6<t<12.65:
   # world hand target close to cloth; use fixed arm lengths in rig.
   ht=(ox-18,oy-69)
   oa=draw_guest(im,'oggy',ox,oy,of,op,oq,ou,t,height=145,hand_target=ht)
   dh=oa['hand'];target=lerpp((936,902),sheet_anchor,ease(t,10.6,11.55))
   if t>11.6:target=lerpp(sheet_anchor,(ox-50,oy-113),ease(t,11.6,12.65))
   d=ImageDraw.Draw(im);swatter(d,dh,target)
   if t>=11.6:
    free_sheet(im,target,(lerp(sx,ox+23,ease(t,11.6,12.65)),lerp(sy-29,oy-53,ease(t,11.6,12.65))),t)
  elif 18.0<=t<21.97:
   # hilarious reverse prank: sheet covers Oggy's head, red nose and white gloves
   # peek out briefly, backward-facing black eye holes are absent so he can't see.
   ghost(im,ox,oy,t,1.08,eye=False,wearer='oggy')
   d=ImageDraw.Draw(im)
   d.ellipse((ox-15,oy-91,ox-1,oy-77),fill='#dd5148',outline='#4b373a',width=2)
  elif 21.97<=t<22.75:
   # Oggy trips over the front edge. The sheet slides forward as the
   # articulated cartoon body rotates into the chest.
   e=ease(t,21.97,22.75);xx=lerp(1461,1520,e);yy=lerp(FLOOR-44,FLOOR-105,e)-52*math.sin(math.pi*e)
   oa=tumble(im,xx,yy,t,lerp(0,180,e))
   free_sheet(im,(lerp(1465,1560,e),lerp(FLOOR-130,FLOOR-15,e)),(lerp(1490,1600,e),FLOOR-8),t,True)
   if e>.4:chest_front(ImageDraw.Draw(im),1520,FLOOR)
  elif 22.75<=t<27.2:
   # same upside-down Oggy rig hidden by chest front, feet kick over lip.
   # His physical foot anchors are reused for the rescue grasp.
   oa=tumble(im,1520,FLOOR-105,t,180+4*math.sin(t*8)*(1-ease(t,23,26)))
   chest_front(ImageDraw.Draw(im),1520,FLOOR)
  elif 27.2<=t<28.25:
   e=ease(t,27.2,28.25);xx=lerp(1520,1468,e);yy=lerp(FLOOR-105,FLOOR-48,e)-66*math.sin(math.pi*e)
   oa=tumble(im,xx,yy,t,lerp(180,0,e),'FALL',e)
   if e<.22:chest_front(ImageDraw.Draw(im),1520,FLOOR)
  else:
   oa=draw_guest(im,'oggy',ox,oy,of,op,oq,ou,t,height=145,foot_targets=feet(OGGY,t,stride=43))
   if 12.65<=t<17.95:
    # Cloth is now in Oggy's hand, not floating. He lifts it over his own head.
    free_sheet(im,oa['hand'],(lerp(ox-38,ox+18,ease(t,16.5,17.95)),lerp(oy-22,oy-168,ease(t,16.5,17.95))),t,True)
  # Hero spots the visible shoes. Later hero reaches toward Oggy's protruding foot.
  d=ImageDraw.Draw(im)
  if 25.35<t<27.47:
   hx=hero_grip(hx,oa['far_foot'])
  draw_actor(d,hx,True,hx[-1],weapon=False)
  # Snag marks, near-crash and chest crash are visual changes with matching cues.
  if 6.14<t<6.55:sparks(d,836,834,ease(t,6.14,6.55),'#e5c4a3')
  if 22.45<t<23.05:
   sparks(d,1512,FLOOR-74,ease(t,22.45,23.05),'#edc68e')
  # Final sheet lies on the floor, proving it was just a harmless prank.
  if t>=22.75:
   # A small creature has crawled under the forgotten costume. First the
   # fabric moves, then the visible creature emerges; a second, real scare.
   bump=36*ease(t,30.75,31.45)*(1-ease(t,32.65,33.08))
   if 30.75<t<32.65:
    d=ImageDraw.Draw(im)
    x=1610+5*math.sin(t*12)
    d.polygon([(1570,FLOOR-4),(1587,FLOOR-12),(1597,FLOOR-16-bump),
      (x,FLOOR-24-bump),(1627,FLOOR-16-bump),(1645,FLOOR-4)],
      fill='#e4e4d7',outline='#394451',width=3)
    line(d,[(1587,FLOOR-12),(x,FLOOR-24-bump),(1630,FLOOR-12)],'#faf3df',2)
   else:free_sheet(im,(1580,FLOOR-10),(1640,FLOOR-4),t,True)
   if 32.38<=t<35.6:
    # Small original bat, distinct ear silhouette and actual flapping wings.
    b=ease(t,32.38,33.18);q=ease(t,33.18,35.6)
    bx=1610-54*b-72*q;by=FLOOR-25-150*b-80*q
    wing=9+14*math.sin(t*22);d=ImageDraw.Draw(im)
    for f in (-1,1):
     pts=[(bx+f*8,by),(bx+f*30,by-wing),(bx+f*38,by+2),
      (bx+f*25,by+wing*.35),(bx+f*17,by+11)]
     d.polygon(pts,fill='#4d526b',outline='#222b39',width=2)
    d.ellipse((bx-13,by-12,bx+13,by+18),fill='#737b89',outline='#262e3c',width=2)
    for f in (-1,1):
     d.polygon([(bx+f*3,by-10),(bx+f*9,by-23),(bx+f*13,by-7)],fill='#737b89',outline='#262e3c')
     d.ellipse((bx+f*5-2,by-3,bx+f*5+2,by+1),fill='#f8d781')

  # slight cinematic darkness in chase, faces remain readable; no strobe.
  if t<11.6:
   im.alpha_composite(Image.new('RGBA',im.size,(11,15,34,25)))
  cw,ch=round(W/z),round(H/z);left=round(clip(cx-cw/2,0,WW-cw));top=round(clip(cy-ch*.52,0,HH-ch))
  return im.crop((left,top,left+cw,top+ch)).convert('RGB').resize((W,H),Image.Resampling.NEAREST)
 def plan(self):
  # Cue types match material/onscreen action: actual shoes, cloth, wood,
  # quick movement. No arbitrary electronic sounds or synthetic vocalizations.
  events=[(.15,'cinematic_whoosh',-10),(1.23,'landing',-1),(1.7,'step_stone',0),(2.15,'step_stone',-1),(2.6,'step_stone',-1),(3.05,'step_stone',-1),(3.56,'step_stone',-1),(4.22,'cloth',0),(4.66,'cinematic_whoosh',-7),(5.45,'cloth',1),(6.0,'step_stone',-1),(6.2,'branch_snap',-3),(6.30,'cloth',1),(7.25,'cloth',-3),(8.6,'cloth',-4),(10.15,'step_stone',-2),(10.55,'step_stone',-2),(11.52,'cloth',3),(11.65,'cinematic_whoosh',-10),(12.06,'cloth',1),(13.0,'step_stone',-3),(16.36,'step_stone',-1),(16.78,'step_stone',-2),(17.7,'cloth',2),(18.10,'cloth',0),(19.15,'step_stone',0),(19.55,'step_stone',0),(19.92,'step_stone',-1),(20.35,'step_stone',0),(20.72,'step_stone',-1),(21.15,'step_stone',0),(21.8,'step_stone',0),(22.63,'landing',2),(22.75,'wood_shift',1),(22.82,'cloth',2),(22.18,'cloth',1),(24.6,'step_stone',-1),(24.8,'landing',-2),(25.1,'step_stone',-2),(25.5,'cloth',1),(26.6,'cloth',0),(27.3,'wood_shift',0),(28.25,'landing',0),(28.4,'cloth',1),(30.85,'step_stone',-1),(31.3,'step_stone',-1),(31.75,'step_stone',-1),(32.2,'step_stone',-1),(32.65,'step_stone',-2)]
  events += [(31.05,'cloth',-6),(32.43,'cloth',-4),(33.65,'landing',-6)]
  events=[(*c,0) for c in events if c[1]!='step_stone']+phase_cues();events.sort(key=lambda x:x[0])
  return {'title':'The Ghost With Yellow Shoes','genre':'horror comedy','duration_seconds':DUR,'fps':FPS,'width':W,'height':H,'sound_cues':[dict(time=t,name=n,gain=g,pan=pan) for t,n,g,pan in events],
    'ambience':[{'start':0,'end':11.6,'name':'room','level_db':-40},{'start':11.6,'end':36,'name':'room','level_db':-43}],
    'music_envelope':[{'time':t,'gain_db':v} for t,v in [(0,-43),(1,-39),(3.7,-41),(6.1,-46),(8.8,-47),(11.4,-49),(12.7,-42),(15.8,-39),(17.8,-44),(19.0,-40),(22.4,-48),(23.2,-44),(27.2,-45),(28.35,-41),(30,-41),(31.8,-48),(32.5,-50),(33.7,-44),(34.5,-41),(35.7,-47),(36,-50)]],
    'target_lufs':-24,'gentle_master_gain':False,
    'shots':[dict(start=s[0],end=s[1],scene=s[-1]) for s in SHOTS]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--plan',action='store_true');a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True);f=Prank()
 if a.plan:a.output.write_text(json.dumps(f.plan(),indent=2));return
 if a.preview:
  ts=[.2,1.2,4.8,6.4,7.9,11.7,12.8,16.5,18.1,21.9,22.7,25.2,27.3,28.5,30.2,31.3,32.2,32.8,33.5,34.6,35.7]
  sheet=Image.new('RGB',(180*7,320*3))
  for j,t in enumerate(ts):
   fr=f.render(round(t*FPS)).resize((180,320));d=ImageDraw.Draw(fr);d.rectangle((0,0,45,15),fill='#20313c');d.text((3,1),str(t),fill='#fff3dc');sheet.paste(fr,(j%7*180,j//7*320))
  sheet.save(a.output,quality=92);return
 r=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)],stdin=subprocess.PIPE)
 for i in range(DUR*FPS):r.stdin.write(f.render(i).tobytes())
 r.stdin.close();assert r.wait()==0
if __name__=='__main__':main()
