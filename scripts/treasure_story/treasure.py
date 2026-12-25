"""Original 54s story, articulated supplied-character interpretations in a 2D dungeon.
No imported gameplay, photo cutouts, copyrighted music or dialogue copies."""
from pathlib import Path
from functools import lru_cache
import math,random,json,subprocess,argparse
from PIL import Image,ImageDraw,ImageFilter
from guest_joint_rig import draw_guest,DESIGNS
from combat_pose_rig import sample,draw_actor,blade
from v4_assets import tile,tint
from v6_character_catalog import draw_creature
W,H,FPS,DUR=640,1138,30,54
F=812
def clamp(x,a=0,b=1):return max(a,min(b,x))
def E(t,a,b):u=clamp((t-a)/max(.00001,b-a));return u*u*(3-2*u)
def L(a,b,u):return a+(b-a)*u
def line(d,p,c,w=3):d.line([(round(x),round(y)) for x,y in p],fill=c,width=w,joint='curve')
def rect(d,x,y,w,h,c,o=None,ww=2):d.rectangle((x,y,x+w,y+h),fill=c,outline=o,width=ww)
def ellipse(d,x,y,rx,ry,c,o=None,w=2):d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c,outline=o,width=w)
@lru_cache(maxsize=12)
def background(zone):
 rng=random.Random(604+zone)
 colors=[(42,57,68),(39,62,67),(58,49,76),(69,58,54)]
 col=colors[zone];im=Image.new('RGB',(W,H),col)
 for y in range(0,H,36):
  for x in range(-60,W,64):
   im.paste(tile(tint(col,rng.uniform(.82,1.10)),rng.randrange(24),'stone',64).resize((64,36)),(x+32*(y//36%2),y))
 d=ImageDraw.Draw(im)
 # Receding arches, barred openings, columns, mineral inclusions and torches.
 for x in (-35,195,425,655):
  p=[(x-66,F-30),(x-66,355),(x-39,307),(x+39,307),(x+66,355),(x+66,F-30)]
  d.polygon(p,fill='#24313f' if zone<2 else '#352e46',outline=tint(col,1.65),width=7)
  for j in (-46,-23,0,23,46):line(d,[(x+j,356),(x+j,F-36)],tint(col,1.22),3)
  rect(d,x-74,F-58,148,19,tint(col,1.5),tint(col,.8),3)
 for x in (88,320,552):
  rect(d,x-13,430,26,23,'#645844','#302b37',2);rect(d,x-7,416,14,20,'#e3a759','#674c3c',2)
 for yy in range(F,H,42):
  for xx in range(0,W,42):im.paste(tile(tint((63,78,74) if zone<2 else (86,71,83),rng.uniform(.78,1.15)),rng.randrange(20),'stone',42),(xx,yy))
 d=ImageDraw.Draw(im);rect(d,0,F,W,7,'#a7ae92' if zone<2 else '#aa91b5');rect(d,0,F+8,W,7,'#435851' if zone<2 else '#584568')
 # Stylized lower level, deliberately retains texture rather than plain empty floor.
 for x in (32,218,404,590):
  d.rounded_rectangle((x-56,F+90,x+56,F+246),radius=35,fill=tint(col,.56),outline=tint(col,1.2),width=5)
 return im
@lru_cache(maxsize=8)
def torch_glow():
 im=Image.new('RGBA',(180,180));d=ImageDraw.Draw(im);ellipse(d,90,90,24,24,(255,174,76,100));return im.filter(ImageFilter.GaussianBlur(36))
def stage(zone,t):
 im=background(zone).convert('RGBA')
 for x in (88,320,552):im.alpha_composite(torch_glow(),(x-90,345))
 d=ImageDraw.Draw(im)
 for x in (88,320,552):
  h=24+5*math.sin(t*6+x);d.polygon([(x-8,427),(x-4,427-h),(x+3,421-h*.42),(x+7,427-h*.75),(x+9,427)],fill='#efb765',outline='#a36a47')
 return im
def K(t,x,y=F,p='IDLE',f=1):return (t,x,y,p,f)
def state(rows,t):
 if t<rows[0][0]:a=b=rows[0];u=0.
 elif t>=rows[-1][0]:a=b=rows[-1];u=0.
 else:
  a,b=next((a,b) for a,b in zip(rows,rows[1:]) if a[0]<=t<b[0]);u=clamp((t-a[0])/(b[0]-a[0]))
 q=E(u,0,1);return L(a[1],b[1],q),L(a[2],b[2],q),a[3],b[3],u,a[4] if u<.7 else b[4],a,b
HEIGHT={'motu':188,'patlu':204,'doraemon':164,'hero':176}
def foot_path(st,name):
 x,y,p,q,u,face,a,b=st
 if abs(a[2]-b[2])>1 or abs(a[1]-b[1])<12 or not any(k in ('RUN','WALK') for k in (p,q)):return None
 dist=abs(b[1]-a[1]);v=dist*E(u,0,1);sgn=1 if b[1]>a[1] else -1
 stride={'motu':40,'patlu':50,'doraemon':33}[name]
 out=[]
 for j in (0,1):
  ph=(v/stride+.5*j)%1;start=v-ph*stride;old=clamp(start+stride*.24,0,dist);nxt=clamp(start+stride*1.24,0,dist)
  z=clamp((ph-.55)/.45);out.append((a[1]+sgn*L(old,nxt,E(z,0,1)),y-7-11*math.sin(math.pi*z)))
 return out
def hero_draw(im,x,y,t,p,q,u,face,attack=False,target=None,weapon=True):
 # Match the new pose sheet without using cut-out pixels: round visor and scarf,
 # thicker articulated yellow limbs. Original main rig stays the geometry driver.
 cv=Image.new('RGBA',(260,270));d=ImageDraw.Draw(cv)
 names={'IDLE':'guard','RUN':'runA','WALK':'runB','JUMP':'jump','ATTACK':'cut','SLIDE':'slide','CLIMB':'climbA','CHEER':'cheer','SCARED':'stagger','SAD':'lean','POINT':'point','TALK':'point','BRACE':'block','FALL':'fall','GRIP':'guard','CHARGE':'wind'}
 a,b=names[p],names[q]
 if p==q and p in ('RUN','WALK'):
  a,b='runA','runB';u=(math.sin(t*11)+1)/2
 st=sample([(0,130,205,a,face,-.82,0),(1,130,205,b,face,-.82,0)],u)
 pts=st[4];hip,sh,hd,e1,h1,e2,h2,k1,f1,k2,f2=pts
 outline='#20303b';yellow='#f7b94f';shade='#d9903f'
 def limb(path,c,w):
  line(d,path,outline,w+4);line(d,path,c,w)
 limb([hip,k1,f1],shade,11);limb([sh,e1,h1],shade,10);limb([hip,sh],yellow,18)
 limb([hip,k2,f2],yellow,12);limb([sh,e2,h2],yellow,10)
 for a in (h1,h2):ellipse(d,*a,5,5,yellow,outline,1)
 hx,hy=hd;ellipse(d,hx,hy,20,21,yellow,outline,3)
 d.rounded_rectangle((hx-15,hy-8,hx+15,hy+8),radius=5,fill='#152b3c',outline='#233441',width=1)
 for dx in (-6,6):rect(d,hx+dx-2,hy-4,4,8,'#fff5d6')
 sx,sy=sh;line(d,[(sx-10,sy-5),(sx+9,sy-4),(sx-face*25,sy+4),(sx-face*(38+4*math.sin(t*7)),sy+13)],outline,8)
 line(d,[(sx-10,sy-5),(sx+9,sy-4),(sx-face*25,sy+4),(sx-face*(38+4*math.sin(t*7)),sy+13)],'#dc6b3d',5)
 scale=HEIGHT['hero']/116;wx=x-130*scale;wy=y-205*scale
 if attack:
  ang=math.atan2((target[1]-wy)/scale-h2[1],((target[0]-wx)/scale-h2[0])*face) if target else -.6
 else:ang=1.12 if face==-1 else -.45
 tip=blade(d,h2,ang,face,'#77dbe7') if weapon else h2
 cv=cv.resize((round(cv.width*scale),round(cv.height*scale)),Image.Resampling.LANCZOS);im.alpha_composite(cv,(round(wx),round(wy)))
 return {'hand':(wx+h2[0]*scale,wy+h2[1]*scale),'far_hand':(wx+h1[0]*scale,wy+h1[1]*scale),'head':(wx+hx*scale,wy+hy*scale),'tip':(wx+tip[0]*scale,wy+tip[1]*scale)}
def actor(im,name,t,rows,hand=None,far=None,feet=None,attack=False,target=None,propeller=False,weapon=True):
 x,y,p,q,u,f,a,b=state(rows,t);dr=ImageDraw.Draw(im)
 if y>=F-12:ellipse(dr,x,y-1,HEIGHT[name]*.22,5,'#243445')
 if name=='hero':return hero_draw(im,x,y,t,p,q,u,f,attack,target,weapon)
 if feet is None:feet=foot_path((x,y,p,q,u,f,a,b),name)
 h=draw_guest(im,name,x,y,f,p,q,u,t,height=HEIGHT[name],hand_target=hand,far_hand_target=far,foot_targets=feet)
 if propeller:
  d=ImageDraw.Draw(im);hx,hy=h['head'];line(d,[(hx,hy-40),(hx,hy-61)],'#b58a55',4)
  ellipse(d,hx,hy-62,25+5*abs(math.sin(t*30)),4,'#eac56d','#a28250',2);ellipse(d,hx,hy-62,4,4,'#f4dc9a','#937748',1)
 return h
def particles(im,x,y,t,color='#e9c777',size=50):
 d=ImageDraw.Draw(im);u=clamp(t)
 for j in range(17):
  a=j*2.4;dist=5+u*(size+(j%4)*7);xx=x+math.cos(a)*dist;yy=y+math.sin(a)*dist+14*u*u;r=max(1,4*(1-u))
  rect(d,xx-r,yy-r,r*2,r*2,color if j%3 else '#fff0ce')
def samosa(d,x,y,s=1):
 pts=[(x,y-20*s),(x-18*s,y+8*s),(x+18*s,y+8*s)]
 d.polygon(pts,fill='#e9a84b',outline='#825b38',width=max(1,round(2*s)))
 line(d,[(x,y-17*s),(x-3*s,y+5*s),(x+13*s,y+5*s)],'#f8d57b',max(1,round(2*s)))
def laddu(d,x,y,s=1):ellipse(d,x,y,11*s,11*s,'#efc04a','#8b6539',2);ellipse(d,x-4*s,y-4*s,3*s,3*s,'#f7df75')
def doracake(d,x,y,s=1):
 ellipse(d,x,y,17*s,9*s,'#b56b3a','#623f32');ellipse(d,x,y-3*s,17*s,7*s,'#df9d5c','#925b3d');line(d,[(x-10*s,y+3*s),(x+10*s,y+3*s)],'#704333',2)
def plate(d,x,y,kind='samosa',count=3,s=1):
 ellipse(d,x,y+8*s,32*s,9*s,'#dfded2','#5b727a',2)
 for i in range(count):
  {'samosa':samosa,'laddu':laddu,'cake':doracake}[kind](d,x+(i-(count-1)/2)*19*s,y-4*s,s*.78)
def chest(d,x,y,op=0,mimic=False,s=1,gold=False):
 c='#a47a50' if not gold else '#c99a48';edge='#5c4437'
 X=lambda v:x+v*s;Y=lambda v:y+v*s
 rect(d,X(-55),Y(-83),110*s,83*s,c,edge,3)
 for dx in (-36,28):rect(d,X(dx),Y(-80),9*s,79*s,'#d6bc7a',edge,2)
 rect(d,X(-10),Y(-56),20*s,24*s,'#f0d48c',edge,2)
 if op>0:
  rect(d,X(-51),Y(-85),102*s,13*s,'#202b38',edge,2)
  d.polygon([(X(-55),Y(-84)),(X(55),Y(-84)),(X(51),Y(-84-51*op)),(X(-51),Y(-84-51*op))],fill=c,outline=edge,width=3)
  if mimic:
   for i in range(7):
    xx=X(-44+i*14)
    d.polygon([(xx,Y(-84)),(xx+8*s,Y(-84)),(xx+4*s,Y(-70))],fill='#fff0cf',outline='#6d6255')
    d.polygon([(xx,Y(-76-36*op)),(xx+8*s,Y(-76-36*op)),(xx+4*s,Y(-62-36*op))],fill='#fff0cf',outline='#6d6255')
 else:rect(d,X(-56),Y(-103),112*s,24*s,c,edge,3)
 if mimic:
  for dx in (-22,22):ellipse(d,X(dx),Y(-95-31*op),9*s,7*s,'#e9b65c','#6e4037');ellipse(d,X(dx-2),Y(-95-31*op),3*s,4*s,'#322d37')
def staff(im,h,target):
 d=ImageDraw.Draw(im);x,y=h['hand'];xx,yy=target;line(d,[(x-(xx-x)*.3,y-(yy-y)*.3),(xx,yy)],'#563f32',9);line(d,[(x-(xx-x)*.3,y-(yy-y)*.3),(xx,yy)],'#aa8656',5)
def cannon(im,h,target,t0,fire=False):
 d=ImageDraw.Draw(im);x,y=h['hand'];xx,yy=target;dx=xx-x;dy=yy-y;ln=max(1,math.hypot(dx,dy));ux=dx/ln;uy=dy/ln;nx=-uy;ny=ux
 end=(x+ux*55,y+uy*55)
 p=[(x+nx*15,y+ny*15),(end[0]+nx*16,end[1]+ny*16),(end[0]-nx*16,end[1]-ny*16),(x-nx*15,y-ny*15)]
 d.polygon(p,fill='#8095a8',outline='#283645',width=3);ellipse(d,*end,8,15,'#374d5f','#a3bfd1',3)
 if fire:
  u=clamp(t0);k=L(56,ln,u);px=x+ux*k;py=y+uy*k
  for j in range(4):ellipse(d,px-ux*j*13,py-uy*j*13,11+j*3,20+j*3,None,'#c5f1f1',3)
def punch(im,h,target,u):
 d=ImageDraw.Draw(im);x,y=h['hand'];px,py=target
 for j in (0,1,2):
  v=clamp(u+j*.13);cx=L(x,px,v);cy=L(y,py,v);ellipse(d,cx,cy,12+j*6,17+j*6,None,'#ffc365',3)
def ladder(d,x,top,bottom):
 for dx in (-25,25):rect(d,x+dx-4,top,8,bottom-top,'#ad8b62','#58483f',2)
 for yy in range(top,bottom+1,22):rect(d,x-25,yy,50,6,'#c3a479','#6e573d',1)
def platform(d,x,y,w,h=26):rect(d,x,y,w,h,'#67746c','#314044',3);rect(d,x,y,w,6,'#aeb68d')
def golem(d,x,y,t,arm=0,stomp=0,core=0,recoil=0,cracked=False):
 # Separate jointed stone arms, original pixel block geometry, connected fists.
 # animates anticipation, blocking, ground slam and recoil (not a floating sprite).
 x+=recoil; y-=8*stomp
 base='#a4b5a6';light='#c5d2be';dark='#617773';moss='#73915d';edge='#394b4e'
 def bx(xx,yy,w,h,c=base):
  rect(d,xx,yy,w,h,c,edge,3);line(d,[(xx+4,yy+4),(xx+w-4,yy+4)],light,3);line(d,[(xx+w-4,yy+5),(xx+w-4,yy+h-5)],dark,4)
 ellipse(d,x,y+2,60,7,'#302d3e')
 for f in (-1,1):
  xx=x+f*31;bx(xx-19,y-57,38,50,dark);bx(xx-22,y-13,44,17,base)
 def blocklimb(a,b,w,c):
  dx=b[0]-a[0];dy=b[1]-a[1];ln=max(1,math.hypot(dx,dy));nx=-dy/ln*w/2;ny=dx/ln*w/2
  pts=[(a[0]+nx,a[1]+ny),(b[0]+nx,b[1]+ny),(b[0]-nx,b[1]-ny),(a[0]-nx,a[1]-ny)]
  d.polygon(pts,fill=c,outline=edge,width=3);line(d,[pts[0],pts[1]],light,3)
 for f in (-1,1):
  a=(x+f*52,y-174)
  b=(x+f*(69+15*arm),y-113-61*arm+35*stomp)
  e=(x+f*(71-18*arm+15*stomp),y-48-93*arm+43*stomp)
  blocklimb(a,b,27,base);blocklimb(b,e,31,base);bx(e[0]-18,e[1]-15,36,31)
 bx(x-55,y-194,110,141);bx(x-41,y-267,82,74)
 for xx in (x-23,x+13):rect(d,xx,y-244,13,11,'#e8d7a0',dark,2);rect(d,xx+4,y-241,4,5,'#536c54')
 rect(d,x-6,y-229,13,22,dark,edge,2);rect(d,x-17,y-201,34,4,dark)
 for xx,yy in [(x-42,y-181),(x+12,y-92),(x-29,y-123),(x+31,y-65)]:rect(d,xx,yy,14,8,moss)
 if core>0:
  ellipse(d,x,y-137,21,21,'#cda04c','#ffdb85',3)
  d.polygon([(x,y-155),(x+13,y-138),(x,y-120),(x-13,y-138)],fill='#ffe08d',outline='#aa8549')
 # A chest armor plate travels up with the chain; no magical disappearance.
 yy=y-160-94*core;bx(x-34,yy,68,49,'#7b8780')
 if core>.95:
  # plate has moved above the crystal, making the hit readable
  pass
 if cracked:
  line(d,[(x-44,y-153),(x-26,y-136),(x-34,y-109),(x-16,y-92)],'#4f5451',5)
def chain(d,x,top,bottom):
 for yy in range(top,bottom,13):ellipse(d,x,yy,6,10,None,'#b1aa9c',3)
def hazard(d,x,y,width):
 for j in range(int(width//20)):d.polygon([(x+j*20,y),(x+j*20+9,y-31),(x+j*20+18,y)],fill='#c6c7bc',outline='#606d72',width=2)
def switch(d,x,y,active):
 rect(d,x-23,y-12,46,12,'#8d745d','#51463e');line(d,[(x,y-10),(x+(-18 if active else 16),y-45)],'#c7aa77',7);ellipse(d,x+(-18 if active else 16),y-45,7,7,'#c9b0a2','#50453b')
def jump_y(t,a,b,y=F,h=120):
 u=clamp((t-a)/(b-a));return y-h*math.sin(math.pi*u)
# Each scene is a new framing of the same sequential level. Calls are in local time.
def render(t):
 d0=0
 if t<6:
  s=t;im=stage(0,t);d=ImageDraw.Draw(im)
  # The food lure is physically on a pressure plate, not unrelated exposition.
  platform(d,304,F-45,85,45);rect(d,314,F-49+(6 if s>1.12 else 0),66,7,'#d3b56d','#8e784b')
  if s<1.12:samosa(d,347,F-66,1.16)
  if s>1.12:rect(d,314,F-49+6,66,7,'#d26249','#8e473b')
  p=[K(0,133,F,'POINT'),K(.8,136,F,'POINT'),K(1.3,126,F,'SCARED'),K(2.5,132,F,'SCARED'),K(3.9,158,F,'BRACE'),K(4.5,172,F,'CHEER'),K(6,230,F,'RUN')]
  m=[K(0,250,F,'POINT'),K(.85,278,F,'GRIP'),K(1.12,290,F,'GRIP'),K(1.5,255,F,'SCARED'),K(2.3,255,F-84,'JUMP'),K(3.,282,F,'ATTACK'),K(3.6,295,F,'ATTACK'),K(4.3,300,F,'CHEER'),K(6,395,F,'RUN')]
  actor(im,'patlu',s,p)
  ma=actor(im,'motu',s,m,hand=(347,F-65) if .72<s<1.14 else None)
  d=ImageDraw.Draw(im)
  if s<1.12 and s>.62:pass
  # A split-second gulp: visibly move food into his own hand after lifting it.
  if 1.12<=s<1.55:
   xx,yy=ma['hand'];hx,hy=ma['head'];q=E(s,1.12,1.55);samosa(d,L(xx,hx,q),L(yy,hy+12,q),.65*(1-q*.7))
  if 1.1<s<3.48:
   xx=L(550,387,E(s,1.1,2.0));yy=F-42*abs(math.sin(s*5.2));draw_creature(d,xx,yy,s,'slime',1.35,face=-1,moving=True)
   if 2.85<s<3.45:punch(im,ma,(xx,yy-38),E(s,2.85,3.45))
  if 3.45<=s<4.2:particles(im,387,F-38,(s-3.45)/.75,'#8bd69a')
  if 4.5<s: d=ImageDraw.Draw(im);hazard(d,520,F,100)
  return im
 if t<12:
  s=t-6;im=stage(0,t);d=ImageDraw.Draw(im)
  # Skeleton swings above the slide; Patlu uses staff to hit its ribcage.
  hazard(d,473,F,88);d.rectangle((463,F-218,573,F-203),fill='#8f775e',outline='#554c45')
  enemyx=L(540,415,E(s,.25,1.4))
  if s<4.2:draw_creature(d,enemyx,F-22,s,'bone_guard',1.34,face=-1,moving=s<1.5)
  if 1.05<s<3.05:
   # Arrow passes over low bodies, not through them.
   x=L(430,20,E(s,1.05,3.05));line(d,[(x,F-122),(x+32,F-122)],'#c7bda8',4);d.polygon([(x,F-122),(x+11,F-130),(x+11,F-114)],fill='#a6b1b6')
  p=[K(0,234,F,'RUN'),K(.95,285,F,'SCARED'),K(1.65,290,F,'SLIDE'),K(2.7,328,F,'SLIDE'),K(3.05,350,F,'BRACE'),K(3.8,350,F,'ATTACK'),K(4.35,355,F,'CHEER'),K(5.1,442,F,'RUN'),K(5.52,516,F-103,'JUMP'),K(6,574,F,'JUMP')]
  m=[K(0,100,F,'RUN'),K(.95,180,F,'RUN'),K(1.55,196,F,'SLIDE'),K(2.75,242,F,'SLIDE'),K(3.3,250,F,'BRACE'),K(4.2,260,F,'POINT'),K(5.3,385,F,'RUN'),K(6,454,F,'RUN')]
  actor(im,'motu',s,m);pa=actor(im,'patlu',s,p)
  if 3.25<s<4.25:staff(im,pa,(L(375,enemyx-12,E(s,3.25,3.83)),F-96))
  if 4.17<s<4.9:particles(im,enemyx,F-90,(s-4.17)/.73,'#d6d8cf')
  ladder(ImageDraw.Draw(im),580,F-260,F)
  return im
 if t<17:
  s=t-12;im=stage(1,t);d=ImageDraw.Draw(im)
  # The viewport shows two real adjoining platforms and ladder contacts.
  top=F-236;platform(d,360,top,280);ladder(d,345,top,F)
  for name,delay in [('patlu',0),('motu',1.55)]:
   z=s-delay
   if z<0:actor(im,name,s,[K(0,205,F,'WALK'),K(.6,258,F,'WALK')]);continue
   if z<.6:actor(im,name,z,[K(0,252,F,'RUN'),K(.6,316,F,'CLIMB')]);continue
   if z<2.95:
    root=L(F,top,E(z,.6,2.95));phase=(z-.6)*3
    # fixed rung increments; each contact alternates with the climb cycle.
    x=330;pts=draw_guest(Image.new('RGBA',(1,1)),name,x,root,1,'CLIMB','CLIMB',0,s,height=HEIGHT[name])
    offs=lambda v: round((v-top)/22)*22+top
    hand=(365,offs(pts['hand'][1]));far=(321,offs(pts['far_hand'][1]));ft=[(321,offs(pts['far_foot'][1])),(365,offs(pts['near_foot'][1]))]
    actor(im,name,s,[K(0,x,root,'CLIMB')],hand=hand,far=far,feet=ft)
   else:
    actor(im,name,s,[K(0,L(363,470,E(z,2.95,3.70)),top,'WALK')])
  # glint at next room's edge foreshadows the dangerous moss spark.
  if s>3.8:ellipse(ImageDraw.Draw(im),570,top-79,14,14,'#aac96b','#dae7a2',2)
  return im
 if t<24:
  s=t-17;im=stage(1,t);d=ImageDraw.Draw(im)
  # Creeper-like original moss spark is menacing and glowing; no full screen flash.
  ex=L(530,447,E(s,0,2.3))
  if s<5.3:
   if s>2.0:ellipse(d,ex,F-75,73,112,None,'#d9e6a4',3)
   draw_creature(d,ex,F,s,'moss_spark',1.35,face=-1,moving=s<2.3)
  m=[K(0,185,F,'WALK'),K(.8,188,F,'SCARED'),K(2.1,108,F,'RUN',-1),K(3.5,100,F,'SCARED'),K(6,100,F,'CHEER'),K(7,190,F,'RUN')]
  p=[K(0,290,F,'POINT'),K(.7,290,F,'SCARED'),K(2.1,225,F,'RUN',-1),K(3.5,217,F,'BRACE'),K(6,217,F,'CHEER'),K(7,290,F,'RUN')]
  actor(im,'motu',s,m);actor(im,'patlu',s,p)
  if s>=2.1:
   dd=[K(2.1,325,430,'JUMP'),K(3.25,330,F,'JUMP'),K(3.5,330,F,'POINT'),K(4.2,330,F,'CHARGE'),K(5.05,330,F,'ATTACK'),K(5.6,330,F,'CHEER'),K(7,395,F,'RUN')]
   a=actor(im,'doraemon',s,dd,propeller=s<3.22)
   if 3.95<s<5.45:cannon(im,a,(ex,F-95),E(s,4.5,5.25),fire=s>=4.5)
   if 5.25<s<6.05:particles(im,ex,F-85,(s-5.25)/.8,'#b7d876')
  return im
 if t<31:
  s=t-24;im=stage(1,t);d=ImageDraw.Draw(im)
  # A clearly visible pit, stones falling behind, and step-by-step parkour.
  d.rectangle((255,F,406,H),fill='#192a35');rect(d,249,F,7,H-F,'#687d77');rect(d,405,F,7,H-F,'#687d77')
  for xx in (263,294,325,356,387):d.polygon([(xx,H),(xx+12,H-48),(xx+24,H)],fill='#766d6b')
  for j in range(4):
   u=clamp((s-.15-j*.32)/1.7);x=60+j*48;yy=L(255,F-32,u)
   if 0<u<1:rect(d,x,yy,29,28,'#85908b','#46565b',2)
  for name,delay,x0 in [('doraemon',0,215),('patlu',.9,128),('motu',1.7,53)]:
   q=s-delay
   if q<0:xx=x0;yy=F;pose='SCARED'
   elif q<1.3:xx=L(x0,239,E(q,0,1.3));yy=F;pose='RUN'
   elif q<2.7:xx=L(239,428,E(q,1.3,2.7));yy=jump_y(q,1.3,2.7,h=138 if name=='motu' else 117);pose='JUMP'
   elif q<3.05:xx=428;yy=F;pose='BRACE'
   else:xx=L(428,{'doraemon':600,'patlu':523,'motu':441}[name],E(q,3.05,4.0));yy=F;pose='RUN' if q<4 else 'POINT'
   if s>5.58 and s<6.62 and yy==F:pose='SLIDE'
   actor(im,name,s,[K(0,xx,yy,pose)],propeller=name=='doraemon' and 1.3<q<2.7)
  if s>5.4:
   d=ImageDraw.Draw(im)
   for jj in range(2):
    x=L(626,405,E(s,5.45+.18*jj,6.4+.18*jj));line(d,[(x,F-159),(x+34,F-159)],'#a9b9ba',3);d.polygon([(x,F-159),(x+10,F-165),(x+10,F-153)],fill='#ccd7d7')
  return im
 if t<38:
  s=t-31;im=stage(2,t);d=ImageDraw.Draw(im)
  # The three failed solo attempts motivate cooperation. Golem tower above everybody.
  gx=526;raise_arm=max(E(s,0,.65)*(1-E(s,.82,1.1)),E(s,1.05,1.45)*(1-E(s,1.9,2.15)),E(s,2.85,3.45)*(1-E(s,3.83,4.15)),E(s,4.15,4.65)*(1-E(s,4.65,4.98)))
  stomp=E(s,4.65,4.98)*(1-E(s,5.15,5.65));golem(d,gx,F,s,arm=raise_arm,stomp=stomp,recoil=8*E(s,1.3,1.7)*(1-E(s,1.8,2.15)))
  mx=535 if s<4.4 else L(535,413,E(s,4.4,5.55));chest(d,mx,F-17*abs(math.sin(s*8)) if 4.4<s<5.7 else F,.78+.17*math.sin(s*7),mimic=True,s=.78)
  m=[K(0,125,F,'IDLE'),K(1.2,125,F,'SCARED'),K(2.4,240,F,'RUN'),K(3.05,360,F-75,'JUMP'),K(3.55,378,F,'ATTACK'),K(4.1,300,F-38,'FALL'),K(5.,160,F,'SCARED'),K(7,160,F,'BRACE')]
  p=[K(0,242,F,'POINT'),K(1.3,223,F,'SCARED'),K(3.5,120,F,'BRACE'),K(4.2,347,F,'RUN'),K(4.7,365,F,'ATTACK'),K(5.3,305,F-44,'FALL'),K(6.05,248,F,'SCARED'),K(7,248,F,'POINT')]
  dd=[K(0,345,F,'POINT'),K(.7,345,F,'CHARGE'),K(1.55,356,F,'ATTACK'),K(2.3,220,F,'SCARED'),K(4.2,210,F,'BRACE'),K(5.4,190,F-42,'FALL'),K(6.2,335,F,'SCARED'),K(7,335,F,'BRACE')]
  ma=actor(im,'motu',s,m);pa=actor(im,'patlu',s,p);da=actor(im,'doraemon',s,dd)
  if .8<s<2.05:cannon(im,da,(gx-67,F-180),E(s,1.25,1.9),s>1.25)
  if 3.15<s<3.85:punch(im,ma,(gx-78,F-155),E(s,3.2,3.65))
  if 4.3<s<5.1:staff(im,pa,(gx-81,F-70))
  if 4.85<s<5.6:particles(im,gx-70,F-5,E(s,4.85,5.6),'#a59eae',80)
  if s>6:
   d=ImageDraw.Draw(im);chain(d,575,205,F-260);ellipse(d,575,F-260,13,13,'#d5b06a','#715f63');switch(d,70,F,False)
  return im
 if t<46:
  s=t-38;im=stage(2,t);d=ImageDraw.Draw(im)
  # Four heroes each contribute: staff lever opens armor, air cannon stops mimic,
  # Motu knocks off armor, Yellow Hero slices the now exposed golden crystal.
  gx=526 if s<6.45 else L(526,555,E(s,6.45,7.25))
  if s<7.12:
   opened=E(s,2.8,3.65);recoil=16*E(s,5.2,5.5)*(1-E(s,5.8,6.25));arm=E(s,.8,1.5)*(1-E(s,1.7,2.2))
   golem(d,gx,F,s,arm=arm,core=opened,recoil=recoil,cracked=s>5.30)
  chest(d,541 if s<3.85 else L(541,610,E(s,3.85,4.8)),F,.78 if s<4.7 else 0,mimic=s<4.7,s=.74,gold=s>=4.7)
  platform(d,247,F-260,116,22)
  switch(d,51,F,s>2.8)
  # visible mechanical floor linkage and chain attached to the raised armor.
  line(d,[(51,F+10),(gx,F+10)],'#988575',3)
  chain(d,gx,245,round(F-160-94*E(s,2.8,3.65)))
  p=[K(0,248,F,'POINT',-1),K(.9,206,F,'RUN',-1),K(2.15,117,F,'CHARGE',-1),K(2.8,112,F,'ATTACK',-1),K(3.45,117,F,'CHEER'),K(8,120,F,'POINT')]
  dd=[K(0,335,F,'BRACE'),K(1.2,335,F,'POINT'),K(2.8,377,F,'CHARGE'),K(3.9,377,F,'ATTACK'),K(4.8,242,F,'CHEER'),K(8,270,F,'POINT')]
  m=[K(0,160,F,'BRACE'),K(1.2,175,F,'POINT'),K(2.9,213,F,'RUN'),K(4.1,296,F,'CHARGE'),K(4.8,375,F-76,'JUMP'),K(5.35,378,F,'ATTACK'),K(6.15,280,F,'BRACE'),K(8,240,F,'CHEER')]
  h=[K(0,303,350,'JUMP'),K(1.22,302,F-260,'JUMP'),K(1.7,302,F-260,'POINT'),K(3.6,295,F-260,'BRACE'),K(5.1,325,F-260,'BRACE'),K(5.8,414,F-120,'JUMP'),K(6.45,414,F-60,'ATTACK'),K(7.3,390,F,'JUMP'),K(8,390,F,'CHEER')]
  pa=actor(im,'patlu',s,p);da=actor(im,'doraemon',s,dd);ma=actor(im,'motu',s,m);ha=actor(im,'hero',s,h,attack=5.65<s<6.65,target=(gx-4,F-138))
  if 2.2<s<3.1:staff(im,pa,(51-18,F-45))
  if 3.15<s<4.6:cannon(im,da,(541,F-53),E(s,3.65,4.4),fire=s>3.65)
  if 4.75<s<5.65:punch(im,ma,(gx-48,F-130),E(s,4.75,5.35));particles(im,gx-44,F-136,E(s,5.35,5.75),'#c7b7af') if s>5.35 else None
  if 6.4<s<7.18:particles(im,gx,F-138,E(s,6.4,7.18),'#ffe08a',90)
  if 7.1<s<7.95:particles(im,gx,F-145,E(s,7.1,7.95),'#a8aeb1',130)
  return im
 # The same chest opens. The payoff is visible food and Motu choosing to share.
 s=t-46;im=stage(3,t);d=ImageDraw.Draw(im);cx=493
 op=E(s,.1,1.4);chest(d,cx,F,op,mimic=False,s=1.05,gold=True)
 if s>.75: 
  for j in range(12):
   xx=cx+(j%4-1.5)*22+math.sin(j+t)*5;yy=F-100-((s*47+j*14)%150)
   ellipse(d,xx,yy,2.5,2.5,'#f6d783')
 # Three plates, Motu grabs everything, then notices friend's empty hands.
 if s>=1.18:
  pp=E(s,1.18,2.2)
  for j,kind in enumerate(('samosa','laddu','cake')):
   xx=L(cx,421+j*69,pp);yy=L(F-88,F-143,pp)
   if s<3.35:plate(d,xx,yy,kind,3,.84)
 m=[K(0,185,F,'POINT'),K(1.28,185,F,'CHEER'),K(2.35,335,F,'RUN'),K(3.2,370,F,'GRIP'),K(3.7,352,F,'SCARED',-1),K(4.65,344,F,'SAD',-1),K(5.35,344,F,'GRIP',-1),K(6.5,344,F,'CHEER'),K(8,344,F,'CHEER')]
 p=[K(0,90,F,'POINT'),K(1.8,110,F,'CHEER'),K(3.35,110,F,'SAD'),K(4.55,120,F,'SAD'),K(5.65,137,F,'GRIP'),K(6.5,137,F,'CHEER'),K(8,137,F,'CHEER')]
 dd=[K(0,260,F,'POINT'),K(1.85,235,F,'CHEER'),K(3.15,220,F,'SAD',1),K(4.8,220,F,'SAD'),K(5.65,220,F,'GRIP'),K(6.5,220,F,'CHEER'),K(8,220,F,'CHEER')]
 h=[K(0,405,F,'POINT'),K(1.8,410,F,'POINT'),K(3.45,470,F,'POINT',-1),K(4.8,470,F,'POINT',-1),K(6.4,470,F,'CHEER',-1),K(8,470,F,'CHEER',-1)]
 pa=actor(im,'patlu',s,p);da=actor(im,'doraemon',s,dd);ma=actor(im,'motu',s,m);ha=actor(im,'hero',s,h,weapon=False)
 d=ImageDraw.Draw(im)
 if 3.35<=s<5.1:
  # The selfish heap visibly moves with Motu's actual hand.
  x,y=ma['hand'];plate(d,x,y-15,'samosa',4,.83);plate(d,x+7,y-37,'laddu',3,.65);plate(d,x-8,y-57,'cake',2,.66)
 if 5.1<=s:
  q=E(s,5.1,5.85)
  for a,kind in [(pa,'laddu'),(da,'cake'),(ha,'samosa'),(ma,'samosa')]:
   x,y=a['hand'];sx,sy=ma['hand'];plate(d,L(sx,x,q),L(sy-20,y-6,q),kind,2,.62)
 if s>6.75:
  # A miniature friendly slime steals one spare samosa: amusing final payoff.
  q=E(s,6.75,8.0);x=L(535,615,q);draw_creature(d,x,F-2-24*abs(math.sin(s*9)),s,'slime',.48,moving=True);samosa(d,x,F-45-24*abs(math.sin(s*9)),.42)
 return im
# Compose around the action, not a full distant static dungeon frame.
CAMERAS=[
 (0,6,[(0,240,410),(.9,268,430),(1.7,310,520),(3,312,430),(4.3,280,445),(6,340,570)]),
 (6,12,[(0,290,550),(1.5,280,490),(2.8,310,465),(3.8,365,400),(4.8,385,475),(6,425,540)]),
 (12,17,[(0,320,520),(1.8,340,430),(3.2,365,435),(5,400,510)]),
 (17,24,[(0,330,530),(1.8,300,540),(3.25,340,450),(4.7,397,410),(6.1,315,540),(7,350,550)]),
 (24,31,[(0,255,540),(1.7,300,460),(3.4,388,470),(4.8,425,450),(6.0,485,490),(7,490,510)]),
 (31,38,[(0,360,620),(1.6,446,405),(3.55,425,420),(4.8,390,510),(6.3,340,570),(7,320,600)]),
 (38,46,[(0,325,580),(1.25,300,460),(2.7,205,450),(3.9,421,415),(5.1,445,405),(6.45,470,395),(7.65,330,620),(8,330,620)]),
 (46,54,[(0,350,590),(1.85,475,390),(3.45,348,460),(4.65,315,520),(5.8,320,620),(7.4,363,620),(8,370,620)])]
def framed(t):
 im=render(t);a,b,rows=next((z for z in CAMERAS if z[0]<=t<z[1]),CAMERAS[-1]);u=t-a
 for ar,br in zip(rows,rows[1:]):
  if ar[0]<=u<br[0]:break
 else:ar=br=rows[-1]
 q=E(u,ar[0],br[0]);cx=L(ar[1],br[1],q);w=round(L(ar[2],br[2],q));h=round(w*H/W);left=round(clamp(cx-w/2,0,W-w))
 floor=F
 if 12<=t<17:floor=F-110*E(t,12.4,15.5)
 if 19.1<t<20.4:floor=F-70*(1-E(t,19.1,20.4))
 if 38<t<39.1:floor=F-110*(1-E(t,38,39.1))
 top=round(clamp(floor-h*.71,0,H-h))
 return im.crop((left,top,left+w,top+h)).resize((W,H),Image.Resampling.LANCZOS)
# Authored scene-specific effects; footsteps generated at purposeful contact intervals.
SCENES=[(0,6,'Motu lifts a samosa from a trap; punch slime'),(6,12,'Skeleton arrow, slide and staff'),(12,17,'Planted ladder climb'),(17,24,'Doraemon joins, air cannon pushes moss spark'),(24,31,'Falling stones and pit parkour'),(31,38,'Solo attacks fail against golem and mimic'),(38,46,'Yellow Hero joins; four abilities cooperate'),(46,54,'Food treasure; Motu shares; mischievous slime')]
EVENTS=[
(.95,'switch_real',-2), (1.28,'surprise',0),(1.58,'fear_a',0),(2.3,'cloth',-1),(3.0,'cinematic_whoosh',-4),(3.45,'landing',1),(3.5,'low_hit',0),(4.45,'yeah',-2),
(6.82,'fear_b',-1),(7.1,'cinematic_whoosh',-4),(7.85,'cloth',-2),(8.3,'cloth',-3),(9.85,'branch_snap',1),(10.18,'landing',-3),
(12.6,'wood_shift',-5),(13.15,'step_wood',-3),(13.8,'step_wood',-3),(14.5,'step_wood',-4),(15.2,'step_wood',-4),(15.78,'step_wood',-3),(16.5,'landing',-2),
(17.7,'fear_a',0),(19.05,'surprise',-1),(19.35,'cinematic_whoosh',-6),(20.25,'landing',-2),(21.35,'cloth',-3),(21.6,'air_burst',-1),(22.28,'stone_hit',1),(23.0,'yay',-1),
(24.5,'stone_hit',-3),(25.0,'stone_hit',-4),(25.45,'cinematic_whoosh',-6),(26.7,'landing',-2),(27.6,'landing',-1),(28.4,'landing',0),(29.65,'cinematic_whoosh',-4),(30.1,'cinematic_whoosh',-5),
(31.45,'stone_hit',-1),(31.8,'fear_b',-1),(32.35,'air_burst',-2),(32.9,'stone_hit',-1),(34.25,'cinematic_whoosh',-4),(34.56,'stone_hit',0),(35.58,'branch_snap',-2),(36.05,'stone_hit',0),(36.55,'fear_a',0),
(38.20,'cinematic_whoosh',-4),(39.22,'landing',0),(40.8,'switch_real',-2),(40.92,'chain',-2),(41.85,'air_burst',-1),(42.6,'wood_shift',0),(43.32,'landing',0),(43.42,'stone_hit',1),(44.4,'sword_swing',0),(44.48,'sword_clash',0),(45.12,'stone_hit',1),(45.55,'group_cheer',-2),
(46.12,'latch',-1),(47.18,'reward',-1),(47.55,'wow',0),(48.55,'cloth',-1),(49.2,'surprise',-2),(50.6,'cloth',-2),(51.8,'yay',0),(52.7,'yeah',-2),(53.17,'cloth',-4)]
def plan():
 cues=list(EVENTS)
 for a,b,actorname,pace,pan in [(4.7,5.9,'motu',.41,.15),(4.75,5.93,'patlu',.41,-.25),(6.02,6.85,'motu',.35,-.25),(6.02,6.85,'patlu',.35,.21),(10.6,11.9,'patlu',.38,.22),(10.65,11.85,'motu',.38,-.22),(17.9,19.1,'motu',.36,-.24),(17.9,19.1,'patlu',.36,.03),(23.37,23.95,'doraemon',.33,.3),(24.10,25.3,'doraemon',.34,.2),(24.96,26.2,'patlu',.36,-.15),(25.8,27.0,'motu',.38,-.25),(31.5,32,'motu',.4,-.2),(33.3,33.75,'motu',.35,.2),(34.7,35.35,'patlu',.34,.3),(38.6,40.1,'patlu',.36,-.3),(41,41.8,'motu',.38,-.1),(43.0,43.6,'hero',.32,.3),(48.3,49.15,'motu',.35,.1)]:
  k=0;z=a
  while z<b:cues.append((round(z,3),'step_stone',-3 if actorname=='motu' else -6,actorname,pan));z+=pace;k+=1
 out=[]
 for v in sorted(cues,key=lambda x:x[0]):
  t,n,g,*r=v;out.append(dict(time=t,name=n,gain=g,actor=r[0] if r else n,pan=r[1] if r else 0,duck_db=5 if n in ('fear_a','fear_b','wow','yay','yeah','group_cheer','surprise') else 2.4))
 return {'title':'जादुई समोसा और खज़ाना','duration_seconds':DUR,'fps':FPS,'width':720,'height':1280,'scenes':SCENES,'sound_cues':out,'ambience':[{'start':0,'end':54,'name':'room','level_db':-43}],
 'music_envelope':[{'time':t,'gain_db':g} for t,g in [(0,-39),(1,-44),(2,-47),(4,-40),(6,-43),(10,-46),(12,-42),(17,-45),(19,-48),(21,-44),(23,-38),(24,-41),(27,-45),(30,-41),(31,-44),(34,-47),(38,-45),(40,-40),(44,-45),(46,-38),(49,-44),(51.6,-38),(53.6,-42),(54,-50)]],
 'target_lufs':-24,'gentle_master_gain':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--plan',action='store_true');p.add_argument('--preview',action='store_true');p.add_argument('--start',type=float,default=0);p.add_argument('--end',type=float,default=DUR);a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True)
 if a.plan:a.output.write_text(json.dumps(plan(),indent=2,ensure_ascii=False));return
 if a.preview:
  ts=[.3,1.4,2.5,3.3,4.55,7.4,8.3,9.85,11.6,13.8,15.7,17.9,19.8,21.6,22.6,24.9,26.2,27.4,28.5,30.1,31.4,32.6,34.55,36.0,38.9,40.8,41.95,43.35,44.55,45.6,47.45,49.4,50.5,51.9,53.3]
  sh=Image.new('RGB',(160*7,285*5));d=ImageDraw.Draw(sh)
  for j,t in enumerate(ts):
   fr=framed(t).convert('RGB').resize((160,285));sh.paste(fr,(j%7*160,j//7*285));d.rectangle((j%7*160,j//7*285,j%7*160+43,j//7*285+15),fill='#23313b');d.text((j%7*160+2,j//7*285+1),str(t),fill='white')
  sh.save(a.output,quality=93);return
 f=subprocess.Popen(['ffmpeg','-v','error','-y','-threads','2','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-vf','scale=720:1280:flags=lanczos','-c:v','libx264','-threads','2','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(a.output)],stdin=subprocess.PIPE)
 for i in range(round(a.start*FPS),round(a.end*FPS)):f.stdin.write(framed(i/FPS).convert('RGB').tobytes())
 f.stdin.close();assert f.wait()==0
if __name__=='__main__':main()
