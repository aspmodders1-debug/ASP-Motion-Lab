"""Independent joint-rig cartoons for 2D side-scrolling animation.

Every frame is redrawn from geometry: no sprite swap, no reference picture 
pixels. Nine characters are interpreted from the supplied reference sheets; 
four have only a descriptive brief and are illustrative, not exact-sheet 
validated. Render locally; no external dependency beyond Pillow.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from PIL import Image, ImageDraw
from acting_common import EMOTIONS, facial, gaze_local, blink as eye_blink, face_profile, phase_mix

INK='#182631'; WHITE='#fff7eb'
POSE={p:p for p in ('IDLE','WALK','RUN','JUMP','SLIDE','CROUCH','KICK','CLIMB','ATTACK','TALK','SAD','SCARED','HUG','CARRY','GRIP','BRACE','CHARGE','SPIN','POINT','FALL','CHEER')}
REFERENCE_STATUS={n:'redrawn from supplied reference sheet' for n in ('sonic','spongebob','tom','naruto','goku','pikachu','oggy','shinchan','ben10')}
REFERENCE_STATUS.update({n:'redrawn using supplied December 25 pose sheet' for n in ('doraemon','motu','patlu')})
REFERENCE_STATUS['chhota_bheem']='illustrative only: pose sheet missing'
ABILITY_INFO={
 'sonic':'blue spinning dash','spongebob':'red foam glove karate chop','tom':'giant wooden mallet',
 'naruto':'swirling blue energy sphere','goku':'blue energy beam','pikachu':'cheek lightning',
 'oggy':'yellow fly swatter','shinchan':'playful karate kick','ben10':'glowing green watch',
 'doraemon':'air cannon','motu':'energy punch','patlu':'wooden staff','chhota_bheem':'golden shockwave punch'}
@dataclass(frozen=True)
class Design:
 body:str; leg:str; sleeve:str; skin:str; shoe:str
 width:float; torso:float; leglen:float; arm:float
 headw:float; headh:float
 hand: str=''
 style: str='human'
# body proportions and silhouette tuned per character, not one generic mannequin.
DESIGNS={
 'sonic':Design('#2877d3','#2877d3','#e8b98e','#e8b98e','#df4143',24,29,32,24,37,34,'#fff8ed','sonic'),
 'spongebob':Design('#f3d749','#956540','#f9f1de','#f6d94c','#26313b',45,48,15,22,0,0,'#f6d94c','sponge'),
 'tom':Design('#8b9daa','#8899aa','#889cad','#8b9daa','#f6eee6',31,33,29,32,31,29,'#f5eee4','cat'),
 'naruto':Design('#ed8d38','#e68c39','#e68b37','#edbc91','#315677',30,32,33,32,32,34,'','human'),
 'goku':Design('#f39130','#ed9032','#ed8c2d','#edb287','#2f537f',41,35,34,34,31,31,'','human'),
 'pikachu':Design('#f4cf49','#edbd32','#f4ce46','#f4ce46','#e5b531',34,28,13,17,37,30,'#f4ce46','mouse'),
 'oggy':Design('#73bddb','#74bedb','#6db7d7','#6cb5d6','#f7f2e9',35,33,28,29,35,32,'#fff4eb','cat'),
 'shinchan':Design('#df4c40','#f5d54d','#da5240','#edb58d','#f6ede7',29,24,16,20,53,39,'','child'),
 'ben10':Design('#f4f0e6','#5c7646','#ece9df','#eac19a','#38423c',26,31,35,31,31,33,'','human'),
 'doraemon':Design('#3193db','#3193db','#3193db','#3193db','#f5f0e7',38,27,14,20,51,45,'#fff2e8','robotcat'),
 'motu':Design('#d84735','#4979ad','#d84735','#e6aa77','#7c543d',51,40,22,30,40,37,'','human'),
 'patlu':Design('#f2c741','#d78b36','#f2c741','#e4ae80','#775339',22,40,32,32,29,38,'','human'),
 'chhota_bheem':Design('#e7a06d','#e9a145','#e7a06d','#e7a06d','#d18b54',32,29,26,28,36,35,'','human'),
}
def clamp(x,a=0,b=1): return max(a,min(b,x))
def lerp(a,b,u):return a+(b-a)*u
def ease(u):u=clamp(u);return u*u*(3-2*u)
def add(a,b):return a[0]+b[0],a[1]+b[1]
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def mul(a,s):return a[0]*s,a[1]*s
def vec(l,a):
 r=math.radians(a);return math.sin(r)*l,math.cos(r)*l
def rot(p,theta):
 c,s=math.cos(math.radians(theta)),math.sin(math.radians(theta));return c*p[0]-s*p[1],s*p[0]+c*p[1]
def shade(c,k=.83):
 if c is None:return None
 c=c.lstrip('#');return '#'+''.join(f'{round(clamp(int(c[i:i+2],16)*k,0,255)):02x}' for i in (0,2,4))
def mixcol(c,d,u=.5):
 a=c.lstrip('#');b=d.lstrip('#');return '#'+''.join(f'{round(lerp(int(a[i:i+2],16),int(b[i:i+2],16),u)):02x}' for i in (0,2,4))

class Painter:
 """Supersampled geometry, rounded line ends, self-contained local transforms."""
 def __init__(self,img,s=3,origin=(0,0),angle=0,acting=None):
  self.img=img;self.d=ImageDraw.Draw(img);self.s=s;self.origin=origin;self.angle=angle;self.acting=acting or {}
 def local(self,pt,theta=0):return Painter(self.img,self.s,add(self.origin,rot(pt,self.angle)),self.angle+theta,self.acting)
 def xy(self,pt):return tuple(round(v*self.s) for v in add(self.origin,rot(pt,self.angle)))
 def poly(self,pts,fill,outline=INK,w=1.35):
  pp=[self.xy(p) for p in pts]
  self.d.polygon(pp,fill=fill)
  if outline:
   self.d.line(pp+[pp[0]],fill=outline,width=max(1,round(w*self.s)),joint='curve')
 def ellipse(self,c,rx,ry,fill,outline=INK,w=1.25):
  pts=[(c[0]+rx*math.cos(a*math.tau/40),c[1]+ry*math.sin(a*math.tau/40)) for a in range(40)]
  self.poly(pts,fill,outline,w)
 def curve(self,pts,fill,outline=INK,w=1.35,close=True):
  # cubic segment list: [start,(control1,control2,end),...]
  pp=[pts[0]];p=pts[0]
  for c1,c2,q in pts[1:]:
   for j in range(1,13):
    u=j/12;v=1-u
    pp.append(tuple(v**3*p[k]+3*v*v*u*c1[k]+3*v*u*u*c2[k]+u**3*q[k] for k in range(2)))
   p=q
  if close:self.poly(pp,fill,outline,w)
  else:self.line(pp,fill,w)
 def line(self,pts,c,w=1.4):
  pp=[self.xy(p) for p in pts];sw=max(1,round(w*self.s));self.d.line(pp,fill=c,width=sw,joint='curve')
  # only end caps, no visible joint discs
  for x,y in (pp[0],pp[-1]):
   r=sw/2;self.d.ellipse((round(x-r),round(y-r),round(x+r),round(y+r)),fill=c)
 def stroke(self,pts,c,w,contrast=INK):
  self.line(pts,contrast,w+2.5);self.line(pts,c,w)
 def box(self,c,w,h,r,fill,outline=INK):
  x,y=c;pts=[]
  for cx,cy,base in ((x+w/2-r,y+h/2-r,0),(x-w/2+r,y+h/2-r,90),(x-w/2+r,y-h/2+r,180),(x+w/2-r,y-h/2+r,270)):
   for j in range(7):
    a=math.radians(base+j*15);pts.append((cx+r*math.cos(a),cy+r*math.sin(a)))
  self.poly(pts,fill,outline)
 def highlight(self,center,rx,ry,color='#fff4e6'):
  self.ellipse(center,rx,ry,color,None)
# torso forward tilt, arms and legs absolute joint angle from downward vector, hip crouch fraction.
STATIC={
 'IDLE':(0,8,15,-11,-20,7,-9,-7,9,0),
 'JUMP':(9,134,167,-76,-122,62,-39,-50,55,.09),
 'SLIDE':(-58,95,86,-110,-82,85,85,75,69,.77),
 'CROUCH':(24,20,15,-15,-18,58,-52,-55,52,.55),
 'KICK':(-14,-18,-35,35,52,83,90,-12,10,.12),
 'ATTACK':(12,110,88,-38,-52,25,-19,-24,26,.07),
 'TALK':(-2,100,143,-14,-21,8,-5,-6,9,.02),
 'SAD':(-19,8,17,-14,-14,12,-11,-12,12,.18),
 'SCARED':(-24,128,150,-117,-145,31,-26,-20,26,.12),
 'HUG':(12,84,102,72,94,9,-9,-8,9,.04),
 'CARRY':(14,79,92,83,96,35,-25,-36,24,.05),
 'GRIP':(14,90,97,79,106,12,-7,-12,11,.04),
 'BRACE':(-15,75,91,78,92,35,-16,-37,14,.19),
 'CHARGE':(8,80,130,82,125,27,-19,-27,24,.13),
 'SPIN':(33,117,95,-110,-97,94,-85,-79,74,.43),
 'POINT':(-2,136,90,-7,-13,8,-6,-8,6,.02),
 'FALL':(-22,145,122,-131,-125,64,-48,-40,63,.02),
 'CHEER':(0,104,121,-104,-121,12,-9,-12,9,.04)}
def pose_values(name,p,t):
 if p in ('WALK','RUN','CLIMB'):
  f=6 if p=='WALK' else 10.8 if p=='RUN' else 7.4
  s,c=math.sin(t*f),math.cos(t*f)
  if p=='CLIMB':
   return [7,142+31*s,153+24*c,142-31*s,153-24*c,37+26*s,-25-20*s,37-26*s,-25+20*s,.02+.035*c]
  peak=37 if p=='WALK' else 68
  # swing phase is lifted by the bend in the trailing shin, reducing skating.
  a=peak*s;front=-a;back=a
  fa=front+max(0,c)*(22 if p=='WALK' else 53)
  fb=back+max(0,-c)*(22 if p=='WALK' else 53)
  if name=='pikachu' and p=='RUN':return [58,24+35*s,14+35*s,-5-35*s,-12-35*s,-34-35*s,-12-31*s,-34+35*s,-12+31*s,.34+.05*abs(c)]
  if name=='naruto' and p=='RUN': return [30,-102+5*s,-91,-99-5*s,-89,front,fa,back,fb,.035*abs(c)]
  if name=='sonic' and p=='RUN':return [28,64*s,68*s+35,-64*s,-68*s+35,front,fa,back,fb,.025*abs(c)]
  return [9 if p=='WALK' else 21,a,a+22,-a,-a+22,front,fa,back,fb,.015+.035*abs(c)]
 z=list(STATIC[p]);s=math.sin(t*6)
 if p=='IDLE':z[0]+=1.5*math.sin(t*3);z[-1]+=.015*(1+math.sin(t*4))
 elif p=='TALK':z[1]+=12*s;z[2]+=14*math.cos(t*6)
 elif p=='ATTACK':
  z[1]+=13*math.sin(t*10);z[2]+=12*math.sin(t*10);z[0]+=4*s
  if name=='shinchan':z[5]=97;z[6]=90;z[0]=-18
  elif name in ('goku','naruto','ben10'):z[3]=106;z[4]=92;z[1]=107+5*s;z[2]=94
  elif name in ('tom','oggy','patlu'):z[1]=135+16*s;z[2]=153+12*s
 elif p=='JUMP':z[1]+=9*s;z[3]-=6*s;z[5]+=8*s;z[7]-=8*s
 elif p=='SLIDE':
  z[1]+=3*s;z[0]+=2*s;z[5]+=3*s;z[7]-=3*s
  if name=='spongebob':z[0]=-77+2*s;z[1]=105;z[2]=95;z[3]=-110;z[4]=-94
  elif name=='pikachu':z[0]=63+2*s;z[1]=38;z[2]=27;z[3]=25;z[4]=15;z[5]=-75;z[6]=-78;z[7]=-65;z[8]=-68

 elif p=='SAD':z[0]+=2*s;z[-1]+=.015*s
 elif p=='SCARED':z[1]+=8*s;z[3]-=8*s
 elif p in ('HUG','GRIP','BRACE','POINT'):z[1]+=4*s;z[3]+=4*s
 elif p=='CARRY':
  a=33*math.sin(t*9);z[5]=a;z[7]=-a;z[6]=a+22*max(0,math.cos(t*9));z[8]=-a+22*max(0,-math.cos(t*9));z[-1]+=.035*abs(math.cos(t*9))
 elif p=='CHARGE':z[1]+=3*s;z[3]-=3*s;z[-1]+=.025*math.sin(t*7)
 elif p=='SPIN':z[0]+=6*s;z[5]+=8*s;z[7]-=8*s
 elif p=='FALL':z[0]+=8*s;z[1]+=9*s;z[3]-=11*s
 elif p=='CHEER':z[1]+=5*s;z[3]-=5*s;z[-1]+=.025*abs(s)
 return z

def pose_at(name,p0,p1,u,t):
 a=pose_values(name,p0,t);b=pose_values(name,p1,t);q=ease(u)
 return [lerp(x,y,q) for x,y in zip(a,b)]

def eye(p,c,rx,ry,iris='#303c45',look=1,expression='IDLE',t=0,brow=True,solid=False):
 x,y=c;i=clamp(p.acting.get('intensity',1.));ink=INK;g=p.acting.get('gaze',(.55,0.))
 h,ps,bs,br=face_profile(expression,i)
 close=eye_blink(t,expression,p.acting.get('blink_phase',0.))
 sign=1 if x<0 else -1
 if expression=='THINKING' and x>0:h*=.78
 ry1=ry*h*(1-close)
 if close>.83 or (expression=='CHEER' and i>.68):
  q=ry*.27
  p.curve([(x-rx*.95,y+q),((x-rx*.46,y-q),(x+rx*.43,y-q),(x+rx*.95,y+q))],ink,w=1.45,close=False)
 else:
  if solid:
   p.ellipse((x,y),rx,ry1,ink,None)
   p.highlight((x-rx*.28+g[0]*rx*.2,y-ry1*.36+g[1]*ry1*.2),rx*.38,ry1*.38,'#fffdf2')
  else:
   p.ellipse(c,rx*(1+.05*i*(expression in ('SCARED','SURPRISED'))),max(.7,ry1),WHITE,ink,.96)
   q=(x+rx*.40*g[0],y+ry1*.28*g[1]+.05)
   rpx=min(rx*.42*ps,rx*.55);rpy=min(ry1*.68*ps,max(.6,ry1-.15))
   p.ellipse(q,max(.72,rpx),max(.6,rpy),iris,ink,.6)
   p.ellipse((q[0]+.13,q[1]+.12),max(.58,rpx*.55),max(.5,rpy*.68),ink,None)
   p.highlight((q[0]-rpx*.28,q[1]-rpy*.30),max(.40,rpx*.32),max(.38,rpy*.27),'#fffdf5')
 if brow and expression in ('SCARED','SURPRISED','ANGRY','DETERMINED','SAD','THINKING','EMBARRASSED'):
  yy=y-ry*(1.14-br);out=x-rx*.8*sign;inn=x+rx*.80*sign
  # The near-inner end is high in sadness/fear and low in anger.
  p.curve([(out,yy+bs*ry*.55),((out+sign*rx*.50,yy-ry*.18),(inn-sign*rx*.40,yy-bs*ry*.48),(inn,yy-bs*ry*.62))],ink,w=1.25,close=False)
def mouth(p,x,y,expr,t,size=1):
 i=clamp(p.acting.get('intensity',1.));s=size
 if i<.1:expr='IDLE'
 if expr in ('SCARED','SURPRISED'):
  rx=(2.3 if expr=='SURPRISED' else 3.15)*s;ry=(3.9 if expr=='SURPRISED' else 5.10)*s*lerp(.4,1,i)
  p.ellipse((x,y),rx,ry,'#50313f',INK,.8)
  if expr=='SCARED':p.ellipse((x,y+ry*.45),rx*.65,ry*.24,'#d88881',None)
 elif expr=='SAD':
  p.curve([(x-4*s,y+1.8*s),((x-1*s,y-2*s*i),(x+2*s,y-3*s*i),(x+4*s,y+.5*s))],INK,w=1.45,close=False)
 elif expr=='TALK':
  # Silent gesture phase, not lip-sync or words. Open/close is slow and rounded.
  ht=(1.0+1.8*abs(math.sin(t*4.7)))*s*lerp(.5,1,i);p.ellipse((x,y),3.6*s,ht,'#733f43',INK,.8)
  p.ellipse((x,y+ht*.40),2*s,ht*.27,'#ef9b91',None)
 elif expr=='CHEER':
  p.curve([(x-5.3*s,y-1.7*s),((x-1.5*s,y+.0*s),(x+1.5*s,y+.0*s),(x+5.3*s,y-1.7*s)),((x+5*s,y+6*s),(x-4*s,y+6*s),(x-5.3*s,y-1.7*s))],'#593840',INK,.85)
  p.curve([(x-4*s,y-.5*s),((x-1*s,y+.9*s),(x+1*s,y+.9*s),(x+4*s,y-.5*s)),((x+2*s,y+1.65*s),(x-2*s,y+1.6*s),(x-4*s,y-.5*s))],WHITE,INK,.45)
  p.ellipse((x,y+3*s),2.4*s,.85*s,'#eb9590',None)
 elif expr in ('ANGRY','DETERMINED'):
  p.curve([(x-4.6*s,y+.8*s),((x-1*s,y-1.8*s),(x+2*s,y-1.85*s),(x+4.8*s,y-.55*s))],INK,w=1.45,close=False)
  if expr=='ANGRY' and i>.7:
   p.box((x,y+1*s),6.3*s,2.4*s,.5*s,WHITE,INK)
 elif expr=='THINKING':
  p.curve([(x-2*s,y-.1*s),((x-.1*s,y+.65*s),(x+1.7*s,y+.7*s),(x+3.3*s,y-.2*s))],INK,w=1.35,close=False)
 elif expr=='EMBARRASSED':
  p.curve([(x-3.6*s,y-.5*s),((x-1*s,y+2.1*s),(x+2.7*s,y+2*s),(x+4*s,y-.8*s))],INK,w=1.3,close=False)
  # Tiny blush hatching, placed by muzzle, not a large floating icon.
  for side in (-1,1):
   for j in range(2):
    xx=x+side*(5.7+j*1.45)*s;p.line([(xx,y-1.5*s),(xx-1.0*s,y+.5*s)],'#bd7968',.65)
 else:
  p.curve([(x-3.8*s,y-.35*s),((x-1*size,y+2.2*size),(x+1.8*size,y+2.5*size),(x+4.8*size,y-.8*size))],INK,w=1.45,close=False)
def cat_head(p,name,expr,t):
 b=DESIGNS[name].body
 if name=='tom':
  p.poly([(-15,-6),(-19,-25),(-3,-13),(12,-12),(20,-25),(19,-2)],b)
  p.poly([(-14,-10),(-16,-20),(-6,-12)],'#d89ea4',INK,.8)
  p.poly([(12,-12),(17,-20),(16,-6)],'#d89ea4',INK,.8)
  p.curve([(-19,-3),((-20,-13),(-12,-17),(-2,-16)),((13,-18),(20,-7),(18,5)),((20,8),(12,15),(4,16)),((-8,16),(-18,10),(-19,-3))],b)
  p.poly([(-18,4),(-27,3),(-19,9),(-25,11),(-12,13),(-3,17),(8,16),(19,10),(22,4),(15,6)],'#eee8df')
  p.ellipse((4,8),12,8,'#f4eee4',INK,1)
  eye(p,(-4,-3),5,7,'#a8c75a',expression=expr,t=t)
  eye(p,(7,-3),5,7,'#a8c75a',expression=expr,t=t)
  p.ellipse((11,6),4.4,2.7,INK,None);mouth(p,4,12,expr,t)
  p.line([(-7,8),(-20,5)],INK,.8);p.line([(-7,11),(-21,12)],INK,.8)
 else:
  p.poly([(-15,-4),(-14,-25),(-2,-11),(12,-13),(19,-25),(18,-1)],b)
  p.curve([(-20,0),((-22,-10),(-12,-16),(3,-13)),((17,-16),(21,-7),(21,2)),((20,15),(6,18),(-4,16)),((-16,15),(-21,11),(-20,0))],b)
  eye(p,(-3,-5),6.1,8.4,'#3978a8',expression=expr,t=t);eye(p,(9,-5),5.7,8.2,'#3978a8',expression=expr,t=t)
  p.ellipse((5,9),13,8.5,'#e8f1ea',INK,1.05);p.ellipse((16,4),6.3,4.3,'#de5149',INK,1.4)
  p.highlight((17,2.7),2.1,1,'#ff9d86')
  if expr in ('IDLE','HUG','ATTACK','RUN','WALK','JUMP','CLIMB','CARRY'):
   p.curve([(-6,10),((1,12),(7,11),(13,8)),((11,16),(1,19),(-4,14)),((-5,13),(-6,12),(-6,10))],WHITE,INK,1.0)
   for xx in (0,5,9):p.line([(xx,12),(xx-1,15)],INK,.55)
  else:mouth(p,2,13,expr,t,1.25)
  p.line([(-9,8),(-23,5)],INK,.8);p.line([(-9,11),(-22,12)],INK,.8)

def sonic_head(p,expr,t):
 b='#2877cf'
 # asymmetric multi-point quills, compact recognizable muzzle, green eyes.
 p.curve([(-4,-17),((-17,-20),(-24,-20),(-31,-18)),((-24,-13),(-23,-10),(-17,-7)),((-28,-5),(-36,-1),(-40,5)),((-30,5),(-24,6),(-20,8)),((-29,13),(-34,18),(-35,23)),((-20,20),(-10,15),(-6,14)),((5,13),(12,6),(11,-2)),((8,-9),(5,-17),(-4,-17))],b)
 p.poly([(-13,-10),(-15,-26),(1,-15)],b)
 p.poly([(-10,-13),(-12,-22),(-2,-15)],'#e8b78f',INK,.8)
 p.curve([(-16,-1),((-19,-10),(-12,-18),(-2,-18)),((12,-19),(20,-10),(20,1)),((21,11),(13,17),(1,17)),((-8,17),(-17,10),(-16,-1))],b)
 # curved brow, white double-connected eye field
 p.curve([(-3,-1),((-8,-11),(-3,-15),(5,-14)),((10,-14),(10,-10),(10,-7)),((14,-14),(18,-13),(21,-7)),((24,-1),(20,4),(17,6)),((9,8),(3,6),(-3,-1))],'#fffaf1',INK,1.25)
 g=p.acting.get('gaze',(.55,0.));i=p.acting.get('intensity',1.);h,ps,bs,br=face_profile(expr,i);bl=eye_blink(t,expr,p.acting.get('blink_phase',0.))
 for x,y,rx,ry in [(7.8,-3.7,2.3,6.3),(17.5,-3.8,1.9,5.7)]:
  q=(x+g[0]*1.15,y+g[1]*1.38)
  if bl>.83 or (expr=='CHEER' and i>.68):
   p.curve([(x-3,y),( (x-1,y-2),(x+1,y-2),(x+3,y))],INK,w=1.35,close=False)
  else:
   hh=ry*min(1.07,h)*(1-bl)
   p.ellipse(q,rx*ps,max(.6,hh*ps),'#4ea46c',INK,.75)
   p.ellipse((q[0]+.3,q[1]+.35),1.15*ps,max(.55,hh*.62*ps),INK,None);p.highlight((q[0]-.15,q[1]-hh*.34),.65,max(.4,hh*.16))
 if expr in ('ANGRY','DETERMINED'):
  p.line([(2,-10),(10,-6)],INK,1.6);p.line([(14,-9),(21,-11)],INK,1.5)
 elif expr in ('SAD','SCARED','SURPRISED','THINKING','EMBARRASSED'):
  p.line([(2,-13),(9,-16 if expr=='SURPRISED' else -13)],INK,1.35);p.line([(13,-13),(19,-10)],INK,1.35)
 p.curve([(-10,6),((-8,1),(1,1),(7,4)),((13,1),(20,5),(23,9)),((21,15),(12,18),(6,16)),((-3,17),(-11,13),(-10,6))],'#e9b790',INK,1.15)
 p.ellipse((24,5),4.6,2.9,INK,None);p.highlight((25,4),1,.45)
 p.curve([(-3,-6),((-5,-11),(-.5,-15),(5,-14))],shade('#2877cf',.72),w=1.35,close=False)
 if expr=='SAD':p.line([(3,-12),(9,-9)],INK,1.6)
 elif expr=='SCARED':p.line([(2,-17),(7,-18)],INK,1.3)
 mouth(p,9,11,expr,t,1.1)

def pikachu_head(p,expr,t,body_pose=None):
 b='#f9d54e'
 # During a true low slide, fold the two long ears backward at their bases,
 # preserving each ear's shape and black tip rather than scaling the head.
 def folded_path(path,base,angle):
  f=lambda pt:add(base,rot(sub(pt,base),angle))
  return [f(path[0])]+[tuple(f(pt) for pt in seg) for seg in path[1:]]
 def folded_poly(path,base,angle):
  return [add(base,rot(sub(pt,base),angle)) for pt in path]
 a=-67 if body_pose=='SLIDE' or expr=='SLIDE' else 0;c=-92 if body_pose=='SLIDE' or expr=='SLIDE' else 0
 ear1=[(-15,-5),((-20,-19),(-27,-29),(-28,-39)),((-26,-44),(-25,-43),(-21,-40)),((-13,-30),(-7,-19),(-5,-14)),((-5,-9),(-10,-6),(-15,-5))]
 p.curve(folded_path(ear1,(-12,-9),a),b)
 p.poly(folded_poly([(-28,-39),(-28,-43),(-24,-44),(-21,-40),(-17,-33),(-22,-29)],(-12,-9),a),INK,None)
 ear2=[(7,-14),((11,-25),(18,-38),(24,-42)),((29,-43),(28,-39),(27,-34)),((25,-23),(20,-12),(17,-5)),((11,-6),(9,-12),(7,-14))]
 p.curve(folded_path(ear2,(12,-9),c),b)
 p.poly(folded_poly([(24,-42),(29,-43),(28,-36),(25,-29),(19,-32)],(12,-9),c),INK,None)
 p.curve([(-21,1),((-25,-12),(-14,-18),(0,-17)),((16,-20),(23,-10),(23,1)),((25,12),(13,17),(1,17)),((-13,18),(-21,11),(-21,1))],b)
 for ex,ey in [(-8,-2),(9,-2)]:
  eye(p,(ex,ey),3.6,4.6,expression=expr,t=t,solid=True)
 p.ellipse((-15,7),5.3,4.8,'#e24d40',INK,.65);p.ellipse((17,7),5.2,4.6,'#e24d40',INK,.65)
 p.ellipse((1,4),1.8,.85,INK,None);mouth(p,2,9,expr,t,.9)
 if expr=='SAD':p.line([(-10,-10),(-5,-8)],INK,1.3)
def robotcat_head(p,expr,t):
 p.ellipse((0,-1),25,23,'#318fda')
 p.ellipse((1,4),21.5,19,'#fff4e9',INK,1.3)
 eye(p,(-5,-11),5.4,8.3,expression=expr,t=t);eye(p,(6,-11),5.4,8.3,expression=expr,t=t)
 p.ellipse((2,-.5),4,3.5,'#e24a43',INK,1.1);p.highlight((1,-1.8),1,1)
 p.line([(2,3),(2,10)],INK,1.1)
 mouth(p,2,11,expr,t,1.6)
 for side in (-1,1):
  for i in (-1,0,1):p.line([(2+side*9,3+i*3),(2+side*20,3+i*7)],INK,.8)

def human_head(p,name,expr,t):
 b=DESIGNS[name];skin=b.skin
 if name=='shinchan':
  p.curve([(-24,-8),((-26,-22),(-9,-23),(3,-21)),((18,-23),(27,-9),(23,2)),((29,4),(24,12),(15,16)),((11,23),(-9,23),(-21,12)),((-26,7),(-29,-4),(-24,-8))],skin)
  p.curve([(-24,-7),((-26,-15),(-16,-25),(-1,-24)),((15,-25),(20,-18),(23,-11)),((15,-13),(8,-16),(3,-14)),((-4,-15),(-9,-12),(-16,-10)),((-19,-11),(-21,-8),(-24,-7))],'#27232c')
  for x,y in [(-7,-1),(12,-1)]:
   eye(p,(x,y),4.5,4.2,expression=expr,t=t,solid=True,brow=False)
  h,ps,bs,br=face_profile(expr,p.acting.get('intensity',1.));raise_=br*8
  p.line([(-15,-9+raise_+4*bs),(-10,-12+raise_),(-3,-9+raise_-5*bs)],INK,3.65);p.line([(4,-9+raise_-5*bs),(10,-13+raise_),(18,-7+raise_+4*bs)],INK,3.35)
  mouth(p,8,11,expr,t,1.3);return
 # Character-specific head width plus contour. Ear, cheek, chin defined by curves.
 x=b.headw/2;y=b.headh/2
 p.ellipse((-x*.91,1),3.5,5.4,skin)
 p.curve([(-x*.91,-y*.66),((-x*.99,-y*.9),(-x*.4,-y*1.03),(0,-y*1.03)),((x*.69,-y*1.15),(x*.92,-y*.52),(x*.98,-y*.12)),((x*1.05,y*.53),(x*.35,y*.98),(x*.02,y*1.03)),((-x*.65,y*.99),(-x*1.04,y*.25),(-x*.91,-y*.66))],skin)
 p.ellipse((x*.52,y*.42),x*.2,y*.12,mixcol(skin,'#cf7273',.35),None)
 if name=='goku':
  p.poly([(-x*.95,-y*.15),(-x*1.42,-y*.64),(-x*.78,-y*.69),(-x*1.75,-y*1.42),(-x*.87,-y*1.19),(-x*1.31,-y*1.92),(-x*.35,-y*1.47),(-x*.26,-y*2.05),(x*.13,-y*1.63),(x*.73,-y*2.18),(x*.57,-y*1.35),(x*1.36,-y*1.66),(x*.91,-y*.98),(x*1.7,-y*.93),(x*.97,-y*.42),(x*.38,-y*.75),(x*.3,-y*.12),(-x*.05,-y*.63),(-x*.55,-y*.22)],'#272933')
  p.line([(-x*.62,-y*1.12),(-x*.47,-y*.75)],'#4a4850',1.3)
  p.line([(x*.12,-y*1.45),(x*.26,-y*.87)],'#4a4850',1.4)
 elif name=='naruto':
  p.poly([(-x,-y*.12),(-x*1.26,-y*.75),(-x*.87,-y*.91),(-x*1.15,-y*1.35),(-x*.69,-y*1.27),(-x*.61,-y*1.79),(-x*.28,-y*1.49),(-x*.09,-y*1.85),(x*.23,-y*1.52),(x*.55,-y*1.94),(x*.73,-y*1.38),(x*1.09,-y*1.55),(x*.88,-y*.98),(x*1.24,-y*1.08),(x*.97,-y*.17),(x*.3,-y*.62),(-x*.4,-y*.29)],'#e7bd41')
  p.box((0,-y*.57),x*2,8.5,1.5,'#355978')
  p.box((2,-y*.57),x*1.37,6.5,1.4,'#becbca')
  p.curve([(2,-y*.62),((4,-y*.83),(7,-y*.39),(3,-y*.44)),((0,-y*.42),(0,-y*.69),(2,-y*.62))],INK,w=.75,close=False)
  p.poly([(-x*.94,-y*.91),(-x*.59,-y*.69),(-x*.7,-y*.39),(-x*.86,-y*.61),(-x*.95,-y*.37)],'#e7bd41',INK,.8)
 elif name=='ben10':
  p.curve([(-x,-y*.05),((-x*1.15,-y*.82),(-x*.55,-y*1.27),(-x*.19,-y*1.22)),((x*.29,-y*1.43),(x*.8,-y*1.09),(x*1.05,-y*.68)),((x*.89,-y*.63),(x*.77,-y*.22),(x*.47,-y*.28)),((x*.35,-y*.55),(x*.1,-y*.43),(-x*.1,-y*.13)),((-x*.25,-y*.6),(-x*.52,-y*.15),(-x,-y*.05))],'#714d37')
  p.poly([(-x*.91,-y*.68),(-x*1.02,-y*1.1),(-x*.51,-y*1.04),(-x*.61,-y*1.32),(-x*.21,-y*1.24),(0,-y*1.45),(x*.3,-y*1.21),(x*.56,-y*1.28),(x*.94,-y*.88),(x*.44,-y*.7),(x*.33,-y*.39),(x*.02,-y*.6),(-x*.25,-y*.26),(-x*.53,-y*.55)],'#714d37',INK,1.1)
  p.line([(-x*.56,-y*.94),(x*.02,-y*1.13),(x*.60,-y*.94)],'#967251',1.45)
 elif name=='motu':
  p.ellipse((-x*.85,-y*.18),5.2,9.3,'#302926',INK,.9)
  p.ellipse((x*.91,-y*.16),4.2,8.4,'#302926',INK,.9)
  p.ellipse((-x*.91,-y*.46),5.8,3.4,'#302926',INK,.7)
  if expr in ('IDLE','RUN','WALK','JUMP'):p.line([(-x*.60,-y*.43),(-x*.31,-y*.48),(-x*.12,-y*.39)],INK,1.5);p.line([(x*.14,-y*.39),(x*.36,-y*.48),(x*.58,-y*.40)],INK,1.5)
 elif name=='patlu':
  p.ellipse((-x*.84,-y*.20),3.5,y*.53,'#302926',INK,.9)
  p.ellipse((x*.87,-y*.22),3.4,y*.52,'#302926',INK,.9)
  if expr in ('IDLE','RUN','WALK','JUMP'):p.line([(-x*.52,-y*.49),(-x*.30,-y*.52),(-x*.10,-y*.46)],INK,1.4);p.line([(x*.15,-y*.46),(x*.35,-y*.51),(x*.55,-y*.44)],INK,1.4)
 elif name=='chhota_bheem':
  p.curve([(-x*.95,-y*.25),((-x*1.25,-y*.85),(-x*.6,-y*1.2),(0,-y*1.11)),((x*.5,-y*1.27),(x*1.1,-y*.9),(x*.9,-y*.2)),((x*.39,-y*.63),(x*.02,-y*.37),(-x*.22,-y*.61)),((-x*.39,-y*.4),(-x*.72,-y*.16),(-x*.95,-y*.25))],'#3a302d')
  p.poly([(-1.5,-y*.4),(4,-y*.4),(1.2,-y*.08)],'#c54f37',None)
  p.ellipse((1.5,-y*.35),1.9,1.2,'#c54f37',None)
 iris='#568f7b' if name=='ben10' else '#62a3cb' if name=='naruto' else '#453c3b'
 if name in ('goku','naruto'):
  h,ps,bs,br=face_profile(expr,p.acting.get('intensity',1.));g=p.acting.get('gaze',(.55,0.));bl=eye_blink(t,expr,p.acting.get('blink_phase',0.))
  for xx in (-6,8):
   sg=1 if xx<0 else -1
   if bl>.83 or expr=='CHEER':
    p.curve([(xx-5,1),((xx-2,-2),(xx+2,-2),(xx+5,1))],INK,w=1.5,close=False)
   else:
    hh=max(.8,4.2*h*(1-bl));p.poly([(xx-5,1-hh*.68+sg*bs),(xx+5,1-hh*.68-sg*bs),(xx+5,1+hh*.46),(xx+1,1+hh*.68),(xx-4,1+hh*.48)],WHITE,INK,.8)
    p.ellipse((xx+g[0]*1.75,1+g[1]*.6),1.7*ps,max(.7,hh*.67*ps),iris,INK,.65)
   p.line([(xx-5,-5+br*7+sg*bs*3),(xx+5,-5+br*7-sg*bs*3)],INK,1.8)
 else:
  eye(p,(-x*.32,-1.3),x*.25,y*.29,iris,expression=expr,t=t);eye(p,(x*.36,-1.4),x*.25,y*.29,iris,expression=expr,t=t)
 if name=='patlu':
  p.ellipse((-x*.31,-1),x*.40,y*.36,None,INK,1.75);p.ellipse((x*.39,-1),x*.40,y*.36,None,INK,1.75);p.line([(-.7,-1),(1.4,-1)],INK,1.4)
 p.ellipse((x*.15,5),2.3,2.1,mixcol(skin,'#b27350',.22),INK,.65)
 if name=='motu':
  p.curve([(-x*.61,5),((-x*.39,3),(-x*.11,4),(0,5)),((x*.15,3),(x*.52,3),(x*.7,6)),((x*.65,10),(x*.28,11),(0,8)),((-x*.21,11),(-x*.54,11),(-x*.61,5))],INK,None)
 if name=='naruto':
  for xx in (-x*.68,x*.73):
   for i in range(3):p.line([(xx-2,7+i*2),(xx+2,6+i*2)],'#8f5d55',.7)
 mouth(p,x*.18,y*.66,expr,t,.85)
def tube(p,a,b,w0,w1,col,edge=INK):
 dx,dy=b[0]-a[0],b[1]-a[1];L=max(.01,math.hypot(dx,dy));nx,ny=-dy/L,dx/L
 pp=[(a[0]+nx*w0/2,a[1]+ny*w0/2),(b[0]+nx*w1/2,b[1]+ny*w1/2),(b[0]-nx*w1/2,b[1]-ny*w1/2),(a[0]-nx*w0/2,a[1]-ny*w0/2)]
 p.poly(pp,col,edge,1.15)
def limb(p,root,joint,end,w0,w1,w2,col1,col2):
 # outer silhouette is painted once then tapered continuous overlapping fills.
 p.line([root,joint],INK,w0+2.3);p.line([joint,end],INK,w1+2.3)
 p.ellipse(joint,w1/2+1.15,w1/2+1.15,INK,None)
 tube(p,root,joint,w0,w1,col1,None);p.ellipse(root,w0/2,w0/2,col1,None)
 p.ellipse(joint,w1/2,w1/2,col2,None);tube(p,joint,end,w1,w2,col2,None);p.ellipse(end,w2/2,w2/2,col2,None)
 # Subtle two-tone contour detail confined inside each joint segment.
 for a,b,wa,wb,c in ((root,joint,w0,w1,col1),(joint,end,w1,w2,col2)):
  dx,dy=b[0]-a[0],b[1]-a[1];ll=max(.001,math.hypot(dx,dy));n=(-dy/ll,dx/ll)
  aa=add(a,mul((dx,dy),.24));bb=add(a,mul((dx,dy),.79))
  p.line([add(aa,mul(n,wa*.28)),add(bb,mul(n,wb*.28))],shade(c,.78),max(.58,min(1.4,wa*.13)))
  p.line([add(aa,mul(n,-wa*.23)),add(bb,mul(n,-wb*.23))],mixcol(c,'#fff5d9',.21),max(.50,min(.9,wa*.095)))


def draw_leg(p,name,d,triplet,near,footang=0):
 h,k,f=triplet; c=d.leg if near else shade(d.leg,.79);shoe=d.shoe if near else shade(d.shoe,.8)
 if name in ('sonic','spongebob','pikachu','doraemon','oggy','tom'):
  w0,w1,w2=(6.4,5.5,5.2) if name in ('sonic','spongebob') else (9.4,8,7.8)
 else:w0,w1,w2=(18,14,9) if name=='motu' else (14,12,7.5) if name=='patlu' else (12,10.3,8.5) if name=='goku' else (9.5,8,7)
 if name=='shinchan':limb(p,h,k,f,9,7,6,shade(d.leg,.85) if not near else d.leg,d.skin if near else shade(d.skin,.8))
 elif name=='spongebob':limb(p,h,k,f,6,4,4,shade(d.body,.8) if not near else d.body,WHITE if near else shade(WHITE,.78))
 elif name=='chhota_bheem':limb(p,h,k,f,12,9,7,c,d.skin if near else shade(d.skin,.8))
 else:limb(p,h,k,f,w0,w1,w2,c,c)
 P=p.local((f[0],f[1]),footang*.2)
 if name=='sonic':
  P.box((0,-2.7),11,6,2,WHITE)
  P.curve([(-5,-3),((-3,-5),(4,-5),(7,-3)),((12,-2),(15,2),(14,5)),((9,8),(-2,7),(-7,4)),((-9,0),(-7,-3),(-5,-3))],shoe)
  P.poly([(-3,-4),(1,-4),(7,6),(2,6)],WHITE,INK,.7);P.line([(-5,6),(12,6)],'#e9e9e0',1.3)
 elif name in ('tom','oggy','pikachu','doraemon','chhota_bheem'):
  P.curve([(-4,-3),((-2,-4),(5,-4),(7,-2)),((11,0),(11,3),(8,4)),((4,6),(-2,5),(-5,4)),((-7,2),(-6,-2),(-4,-3))],shoe)
  if name in ('tom','oggy','chhota_bheem'):P.line([(5,1),(6,3)],shade(shoe,.7),.75)
 elif name in ('naruto',):
  P.box((0,-2),8,7,1.5,shoe);P.curve([(-3,-2),((1,-3),(6,-2),(8,1)),((10,4),(3,6),(-4,4)),((-6,2),(-5,-1),(-3,-2))],shoe);P.ellipse((6,2),3,1.5,d.skin,INK,.65)
 elif name=='shinchan':
  P.box((0,-2),7,7,1.6,WHITE);P.ellipse((3,3),8,4.4,shoe)
 else:
  P.curve([(-5,-4),((-2,-5),(3,-3),(4,-3)),((12,-1),(12,3),(7,5)),((3,7),(-6,5),(-7,3)),((-8,0),(-6,-4),(-5,-4))],shoe)
  if name=='ben10':
   P.line([(-1,-1),(5,-1),(7,2)],'#94c68a',1.7);P.line([(-4,4),(8,4)],'#f2efe5',1.3)
  elif name=='goku':P.box((0,-2),9,6,2,'#3a6793');P.line([(1,-1),(2,3)],'#e6a351',1.3)
def draw_hand(p,c,angle,color,glove=False,grip=False):
 q=p.local(c,angle)
 if glove:
  q.box((0,0),8,5,2,color);q.curve([(-4,-2),((-7,-1),(-6,3),(-3,4)),((-2,8),(1,9),(4,6)),((7,5),(8,1),(5,-2)),((2,-5),(-1,-4),(-4,-2))],color)
  q.line([(-1,2),(-1,5)],shade(color,.72),.75);q.line([(2,2),(2,5)],shade(color,.72),.75)
 elif grip:q.ellipse((0,1),4.5,4.2,color);q.line([(-1.8,0),(1.9,1)],shade(color,.7),.8)
 else:
  q.curve([(-3.5,-1),((-4,-4),(2,-4),(3.3,-2)),((5,0),(4,3),(2.3,4)),((-1,5),(-4,3),(-3.5,-1))],color)
  q.line([(-1.8,-1.9),(-.1,-.9)],mixcol(color,'#fff1cf',.31),.75)

def draw_arm(p,name,d,tr,near,expr,angle,wrist_t):
 s,j,h=tr;sk=d.skin if near else shade(d.skin,.83);sleeve=d.sleeve if near else shade(d.sleeve,.8)
 if name in ('pikachu','doraemon'):w0,w1,w2=9,7,6.5
 elif name=='sonic':w0,w1,w2=5.8,5.1,4.8
 elif name=='spongebob':w0,w1,w2=5.7,4.5,4.0
 elif name in ('tom','oggy'):w0,w1,w2=8.4,6.8,6
 elif name=='goku':w0,w1,w2=14,10.5,8
 elif name in ('motu','chhota_bheem'):w0,w1,w2=12,9.2,8.1
 else:w0,w1,w2=8,7,6
 limb(p,s,j,h,w0,w1,w2,sleeve,sk)
 if name in ('goku','naruto','ben10','chhota_bheem'):
  if near:
   p.line([add(h,mul(sub(j,h),.12)),add(h,mul(sub(j,h),.30))], '#274c71' if name in ('goku','naruto') else '#bd7440' if name=='chhota_bheem' else '#293d36',w2+1)
 if name=='ben10' and near:
  c=add(h,mul(sub(j,h),.28));p.box(c,9.6,7.6,2,'#294333')
  p.ellipse(c,3.1,2.7,'#8fe76a' if expr=='ATTACK' else '#6faf60',INK,.8)
  p.poly([(c[0]-1.2,c[1]-2),(c[0]+1.2,c[1]-2),(c[0]-.2,c[1]+1),(c[0]+1.4,c[1]+2),(c[0]-1.4,c[1]+2),(c[0]+.2,c[1]-1)],'#d8f3ad',None)
 glove=name in ('sonic','tom','oggy') or name=='spongebob' and expr=='ATTACK'
 hc=('#e45747' if name=='spongebob' and expr=='ATTACK' else d.hand or d.skin)
 if not near:hc=shade(hc,.82)
 draw_hand(p,h,angle,hc,glove=glove,grip=expr=='ATTACK')
 return h

def draw_torso(p,name,d,expr,t,face_expr=None):
 w,L=d.width,d.torso
 if d.style=='sponge':
  # irregular square outline rather than floating round head.
  pts=[(-w*.48,-2),(-w*.48,-L*.16),(-w*.51,-L*.29),(-w*.46,-L*.41),(-w*.51,-L*.57),(-w*.47,-L*.73),(-w*.5,-L*.91),(-w*.36,-L),(w*.15,-L*1.014),(w*.45,-L*.98),(w*.50,-L*.80),(w*.47,-L*.6),(w*.51,-L*.38),(w*.48,-L*.15),(w*.46,0)]
  p.poly(pts,d.body,INK,1.8)
  p.poly([(-w*.46,-8),(w*.46,-8),(w*.46,0),(-w*.46,0)],d.leg)
  p.poly([(-w*.46,-15),(w*.46,-15),(w*.46,-8),(-w*.46,-8)],WHITE)
  p.poly([(-6,-15),(1,-10),(6,-15)],'#f5f2dd',INK,.9)
  p.poly([(-2,-14),(3,-14),(3,-11),(7,-5),(3,-1),(-1,-4),(0,-10)],'#d7473d')
  p.line([(-w*.43,-5),(-w*.27,-5)],INK,2.7);p.line([(w*.21,-5),(w*.40,-5)],INK,2.7)
  for x,y,r in [(-17,-42,2.6),(17,-42,2.2),(-17,-26,3.0),(16,-21,2.8),(-17,-17,2),(10,-46,2)]:p.ellipse((x,y),r,r*.9,'#b2a440',None)
  q=p.local((1,-L*.66));expr=face_expr or expr
  eye(q,(-6,-1),6.6,9.2,'#68b5da',expression=expr,t=t);eye(q,(7,-1),6.4,9.2,'#68b5da',expression=expr,t=t)
  q.ellipse((5,5),4.6,2.2,d.body,INK,.8);q.ellipse((-13,7),3.5,2.1,mixcol(d.body,'#e98159',.55),None)
  q.ellipse((15,7),3.5,2.1,mixcol(d.body,'#e98159',.55),None)
  if expr in ('IDLE','HUG','WALK','RUN'):
   q.curve([(-10,9),((-4,10),(4,10),(13,9)),((12,17),(4,19),(-2,16)),((-7,15),(-9,12),(-10,9))],'#743e42')
   q.box((-0.5,11),3.5,4,1,WHITE);q.box((4,11),3.5,4,1,WHITE);q.ellipse((3,16),3.3,1.3,'#e77d7a',None)
  else:mouth(q,3,12,expr,t)
  return
 # soft torso contour, a tapered waist or pot belly depending on character.
 topw=w*.39;midw=w*.51
 if name in ('motu','pikachu','doraemon','oggy'):midw=w*.58
 if name=='patlu':midw=w*.48
 p.curve([(-w*.34,0),((-midw,-L*.22),(-midw,-L*.55),(-topw,-L*.83)),((-w*.32,-L*1.04),(w*.32,-L*1.04),(topw,-L*.83)),((midw,-L*.56),(midw,-L*.22),(w*.34,0)),((w*.20,3),(-w*.2,3),(-w*.34,0))],d.body)
 # Low-contrast side shadow and highlight follow the torso transform,
 # intentionally behind the character-specific chest/costume patches.
 p.curve([(topw*.83,-L*.79),((midw*.92,-L*.59),(midw*.91,-L*.24),(w*.30,-L*.08)),((w*.21,-L*.07),(w*.23,-L*.23),(w*.28,-L*.35)),((w*.38,-L*.53),(w*.34,-L*.67),(topw*.83,-L*.79))],shade(d.body,.84),None)
 p.curve([(-topw*.78,-L*.75),((-midw*.78,-L*.57),(-midw*.85,-L*.34),(-w*.30,-L*.13))],mixcol(d.body,'#fff0d0',.25),w=.85,close=False)
 # costume and fur patches; all on the same torso transform.
 if name in ('sonic','tom','oggy','pikachu','doraemon'):
  patch='#edb78f' if name=='sonic' else '#edece6' if name in ('tom','oggy','doraemon') else '#fce36d'
  p.ellipse((2,-L*.41),w*(.29 if name=='sonic' else .35),L*.36,patch,None)
  if name=='oggy':p.curve([(4,-L*.36),((1,-L*.27),(-2,-L*.37),(1,-L*.4)),((3,-L*.42),(5,-L*.39),(4,-L*.36))],shade(patch,.7),w=.9,close=False)
  if name=='doraemon':
   p.curve([(-10,-L*.46),((-9,-L*.15),(11,-L*.14),(11,-L*.46))],INK,w=1.25,close=False)
   p.line([(-w*.40,-L*.82),(w*.4,-L*.82)],'#d74e47',4.3)
   p.ellipse((2,-L*.72),5,5,'#f8d44b');p.highlight((.5,-L*.77),1.1,.9);p.line([(-1,-L*.72),(5,-L*.72)],'#9e7838',.9);p.ellipse((2,-L*.67),.9,1.3,'#9e7838',None)
 elif name=='ben10':
  p.poly([(-4.5,-L),(4.7,-L),(4,0),(-4,0)],INK,None);p.line([(-w*.37,-L*.93),(w*.37,-L*.93)],INK,1.2)
 elif name=='naruto':
  p.poly([(-w*.38,-L*.98),(w*.38,-L*.98),(w*.43,-L*.65),(-w*.44,-L*.65)],'#303945')
  p.line([(0,-L),(0,0)],'#5c4337',2);p.line([(1,-L*.77),(1,-3)],'#f6b85e',.8)
  p.line([(-w*.37,-4),(w*.37,-4)],'#343b45',2.5)
 elif name=='goku':
  p.poly([(-w*.38,-L*.97),(w*.36,-L*.95),(w*.06,-L*.48)],'#31577e')
  p.line([(-w*.35,-L*.6),(w*.15,-L*.2)],'#be5929',1.4)
  p.line([(-w*.34,-3),(w*.34,-3)],'#315881',6);p.poly([(-1,0),(6,0),(10,8),(3,6)],'#315881')
  p.line([(-w*.24,-L*.43),(-w*.12,-L*.33),(-w*.18,-L*.20)],'#c77532',1.15);p.line([(w*.13,-L*.29),(w*.22,-L*.17)],'#ca792d',1.)
 elif name in ('motu','patlu'):
  p.poly([(-w*.28,-L*.95),(0,-L*.82),(w*.25,-L*.95),(w*.13,-L*.7)],shade(d.body,.85),None)
  p.line([(-w*.32,-L*.13),(-w*.14,-L*.05),(w*.10,-L*.08)],shade(d.body,.82),1.2)
  p.line([(-w*.25,-L*.33),(-w*.15,-L*.28),(-w*.10,-L*.29)],shade(d.body,.83),.95)
  p.line([(w*.20,-L*.16),(w*.29,-L*.21)],shade(d.body,.84),.85)
 elif name=='chhota_bheem':
  p.line([(-w*.32,-L*.42),(-w*.04,-L*.53)],'#c48053',1.2);p.line([(w*.08,-L*.42),(w*.33,-L*.48)],'#c48053',1.05)
  p.poly([(-w*.34,-4),(w*.34,-4),(w*.42,2),(w*.05,5),(-w*.43,1)],'#efa844')
  p.line([(-6,-4),(5,2),(10,10)],'#c8772e',1.7)
 elif name=='shinchan':
  p.line([(-w*.34,-L*.92),(-w*.08,-L*.85),(w*.34,-L*.92)],'#b33b35',1.4)

def draw_tail(p,name,d,hip,t,expr='IDLE'):
 if name in ('tom','oggy'):
  q=p.local(hip)
  s=math.sin(t*5)
  q.curve([(-8,-7),((-25,1+s*2),(-34,0),(-34,-13)),((-35,-23),(-25,-27+s*3),(-22,-29+s*3)),((-19,-25+s*3),(-25,-22),(-25,-13)),((-22,-5),(-13,-9),(-8,-11))],d.body,INK,1.3)
  if name=='tom':q.poly([(-34,-17),(-30,-24+s*3),(-22,-29+s*3),(-23,-23+s*3),(-26,-18),(-30,-16)],WHITE,INK,.8)
 elif name=='pikachu':
  q=p.local(hip,-38 if expr=='SLIDE' else 0);a=math.sin(t*6)*5
  q.poly([(-11,-6),(-24,-7),(-36,-20),(-27,-26),(-47,-41+a),(-38,-58+a),(-13,-35),(-25,-24),(-16,-15),(-8,-10)],'#f7d04c')
  q.poly([(-8,-10),(-15,-15),(-25,-24),(-28,-20),(-23,-10),(-11,-5)],'#996337',INK,.8)
 elif name=='doraemon':p.ellipse((hip[0]-20,hip[1]-8),5,5,'#d34b43')

def ability_fx(p,name,h,head,t,amount=1):
 """Optional readable ability effects/held props; for scripted hit moments.
 Drawn elements stay anchored to the hand/cheek/watch, not floating away.
 Returns no sounds, story controls timing separately.
 """
 q=p.local(h)
 if name in ('tom','oggy','patlu'):
  if name=='tom':
   q.stroke([(0,0),(14,-22)],'#b0804d',5);q.local((16,-24),26).box((0,0),23,17,2,'#a96e3e');q.local((16,-24),26).ellipse((9,0),4.1,8.3,'#dab077',INK,.9)
  elif name=='oggy':
   q.stroke([(0,0),(11,-24)],'#be8a39',3.3);r=q.local((14,-28),26);r.box((0,0),15,19,3,'#f3cd45')
   for xx in (-4,0,4):
    for yy in (-6,-1,4):r.ellipse((xx,yy),.9,.9,'#8c7538',None)
  else:q.stroke([(-13,24),(19,-25)],'#99643d',4.6)
 elif name=='doraemon':
  q.box((9,1),24,13,3,'#d4c0a0');q.ellipse((20,1),5,7,'#5a5c59');q.ellipse((20,1),2.4,4.4,'#83bec6',None)
  for i in range(3):q.ellipse((30+i*8,1),(2+i)*1.3,4+i,'#bce8e9',None)
 elif name=='naruto':
  r=q.local((8,0));R=11+2*math.sin(t*17);r.ellipse((0,0),R,R,'#83dee9','#e8ffff',1.4)
  for i in range(3):
   a=t*16+i*2.1;r.curve([(math.cos(a)*R,math.sin(a)*R),((R*.65,-R*.8),(-R*.8,R*.4),(0,0))],'#e4ffff',w=1.2,close=False)
 elif name=='goku':
  q.poly([(4,-8),(21,-15),(49,-14),(71,-5),(80,0),(71,5),(49,14),(21,15),(4,8)],'#55bce7','#b5f7ff',1.6)
  q.ellipse((5,0),10,9,'#e1ffff','#7fe3ee',1.4);q.poly([(12,-4),(74,-3),(83,0),(74,3),(12,4)],'#f7ffff',None)
 elif name=='pikachu':
  r=p.local(head)
  for i in range(3):
   y=7+i*3;dy=math.sin(t*20+i)*4
   pts=[(16,7),(25,y-8),(34,y+2+dy),(43,y-6),(53,y+dy)]
   r.stroke(pts,'#fff6a4',2.1,'#e3ad39')
 elif name=='sonic':
  r=p.local(head)
  for j in range(4):
   y=(j-1.5)*8;r.line([(-25,y),(-43-j*3,y),(-58-(j%2)*4,y+3)],'#9de4fb',1.6+j%2)
 elif name=='ben10':
  for i in range(3):
   q.ellipse((-1,0),7+i*4,7+i*4,None,'#8be96c' if i%2 else '#ccf7a7',1.2)
 elif name in ('motu','chhota_bheem'):
  for i in range(3):
   off=i*10;q.curve([(4+off,-10-i*3),((15+off,-9),(15+off,9),(4+off,10+i*3))],'#ffe29a' if name=='chhota_bheem' else '#ffa774',w=2.4,close=False)
 # Shinchan's kick and SpongeBob's red karate glove are solely physical silhouettes.

def expressive_pose(name,p0,p1,u,t,expr,intensity,action_phase=None):
 v=pose_at(name,p0,p1,u,t);i=clamp(intensity)
 # Distinct emotional body acting acts on stationary/chatter poses only;
 # do not silently change movement/contact choreography for explicit actions.
 if p0==p1 and p0 in ('IDLE','TALK','SAD','SCARED','CHEER'):
  defaults={'SCARED':(-14,126,148,-108,-125,15,-10,-12,13,.13),
            'SURPRISED':(-8,104,143,-96,-124,10,-5,-10,5,.05),
            'CHEER':(0,125,142,-121,-135,9,-9,-9,9,.025),
            'SAD':(-14,9,18,-12,-17,9,-7,-11,9,.12),
            'ANGRY':(8,65,90,-59,-83,11,-13,-13,13,.09),
            'DETERMINED':(8,55,73,-57,-73,11,-11,-12,11,.075),
            'THINKING':(-4,112,169,-10,-18,8,-6,-7,7,.03),
            'EMBARRASSED':(-6,50,73,55,86,9,-8,-9,9,.05),
            'TALK':(-1,93,131,-20,-31,8,-5,-6,7,.025)}
  if expr in defaults and (expr not in ('SCARED','SAD','CHEER') or p0=='IDLE'):
   w=.85*i;v=[lerp(a,b,w) for a,b in zip(v,defaults[expr])]
   if expr=='TALK':v[1]+=9*math.sin(t*4.5);v[2]+=8*math.cos(t*4);v[0]+=1.5*math.sin(t*2.7)
   if expr=='THINKING':v[2]+=2*math.sin(t*2.1)
 if action_phase is not None and (p0=='ATTACK' or p1=='ATTACK'):
  # One intentional strike: anticipation -> extension -> overshoot -> recover.
  # The existing per-character weapon/ability and contact IK are preserved.
  active=clamp(action_phase);amp=1.
  off=phase_mix(active,[(0,[-8,-35,26,16,18,.07]),(.24,[-13,-45,39,21,24,.11]),(.53,[9,14,-9,-8,-7,-.025]),(.68,[14,25,-14,-11,-8,-.02]),(1,[0,-16,19,5,6,.02])])
  if name=='shinchan':
   v[5]+=phase_mix(active,[(0,[-35]),(.24,[-48]),(.55,[0]),(.72,[8]),(1,[-30])])[0];v[6]+=phase_mix(active,[(0,[-35]),(.24,[-45]),(.55,[0]),(.72,[12]),(1,[-28])])[0]
  else:
   for k,j in ((0,0),(1,1),(2,2),(3,3),(4,4),(9,5)):v[k]+=off[j]
  v[9]=clamp(v[9])
 return v

def draw_guest(im,name,x,y,face,p0,p1,u,t,height=116,ability=False,hand_target=None,far_hand_target=None,foot_targets=None,emotion=None,gaze=None,intensity=1.,action_phase=None):
 """Draw a character and return world-space head/hand/feet anchors.
 p0,p1 : poses, u : continuous transition [0,1], t : animation time seconds.
 height : nominal standing height (consistent scale across poses).
 ability : optional FX/weapon on an ATTACK, not enabled for everyday movement.
 """
 if name not in DESIGNS:raise ValueError('Unknown rig: '+str(name))
 if p0 not in POSE or p1 not in POSE:raise ValueError('Unknown pose')
 d=DESIGNS[name];expr=p0 if u<.5 else p1;face_expr=facial(expr,emotion);intensity=clamp(intensity)
 tilt,a0,a1,b0,b1,l0,l1,r0,r1,crouch=expressive_pose(name,p0,p1,u,t,face_expr,intensity,action_phase)
 # Recenter geometry on a fixed actor root. Torso lean is inherited by head,
 # shoulder chains, clothing and tail. Feet are independently anchored.
 W,H=240,245;S=3
 canvas=Image.new('RGBA',(W*S,H*S));p=Painter(canvas,S,acting={'gaze':gaze_local(gaze,face),'intensity':intensity,'blink_phase':(sum(map(ord,name))%11)*.06})
 hip=(110,149+crouch*d.leglen)
 torso=p.local(hip,tilt)
 attach_y=-d.torso*(.32 if name=='spongebob' else .66 if name in ('doraemon','pikachu','sonic','shinchan') else .82)
 local_hips=[(-d.width*.20,0),(d.width*.19,0)]
 local_shoulders=[(-d.width*(.48 if name=='spongebob' else .40),attach_y),(d.width*(.48 if name=='spongebob' else .37),attach_y)]
 hips=[add(hip,rot(v,tilt*.4)) for v in local_hips]
 shoulders=[add(hip,rot(v,tilt)) for v in local_shoulders]
 legs=[];arms=[]
 for r,aa,bb in ((hips[0],r0,r1),(hips[1],l0,l1)):
  j=add(r,vec(d.leglen*.53,aa));f=add(j,vec(d.leglen*.47,bb));legs.append((r,j,f))
 for r,aa,bb in ((shoulders[0],b0,b1),(shoulders[1],a0,a1)):
  j=add(r,vec(d.arm*.49,aa));h=add(j,vec(d.arm*.51,bb));arms.append((r,j,h))
 # Convert requested world-space prop contacts into the actual local arm
 # geometry. Use fixed arm lengths; report reachable contact via anchors.
 extra={'sonic':10,'pikachu':26,'goku':18,'naruto':18,'tom':8,'oggy':7}
 nominal=(d.torso+d.leglen+d.headh+extra.get(name,0)+6) if d.style!='sponge' else (d.torso+d.leglen+8)
 scale=height/nominal
 support=max(legs[0][2][1],legs[1][2][1])+5
 q=ease(u);air=lerp(float(p0 in ('JUMP','CLIMB','FALL','SPIN')),float(p1 in ('JUMP','CLIMB','FALL','SPIN')),q)
 floor=lerp(support,149+d.leglen+5,air)
 locked_floor=floor if foot_targets is not None else None
 if foot_targets is not None:
  # Both ankle contacts are supplied in world coordinates by scene choreography.
  # Preserve the same fixed floor reference when rendering, otherwise anchoring
  # would move the target as the opposite leg swings.
  desireds=[(hip[0]+(tar[0]-x)/scale*(1 if face>=0 else -1),floor+(tar[1]-y)/scale) for tar in foot_targets]
  # Lower the pelvis only enough to make the planted stride reachable.
  lower=0.
  for idx,dst in enumerate(desireds):
   joint=hips[idx];dx,dy=sub(dst,joint)
   maxdy=math.sqrt(max(0,(d.leglen-.2)**2-min(abs(dx),d.leglen-.21)**2))
   lower=max(lower,dy-maxdy)
  lower=min(9,max(0,lower))
  if lower:
   shift=(0,lower);hip=add(hip,shift);torso=p.local(hip,tilt)
   hips=[add(v,shift) for v in hips];shoulders=[add(v,shift) for v in shoulders]
   arms=[tuple(add(v,shift) for v in chain) for chain in arms]
  for idx,dst in enumerate(desireds):
   joint=hips[idx];dx,dy=sub(dst,joint);dist=max(.001,math.hypot(dx,dy));L1,L2=d.leglen*.53,d.leglen*.47
   dd=clamp(dist,abs(L1-L2)+.001,L1+L2-.001);ux,uy=dx/dist,dy/dist
   projection=(L1*L1-L2*L2+dd*dd)/(2*dd);bend=math.sqrt(max(0,L1*L1-projection*projection))
   knee=(joint[0]+ux*projection+uy*bend,joint[1]+uy*projection-ux*bend)
   foot=(joint[0]+ux*dd,joint[1]+uy*dd);legs[idx]=(joint,knee,foot)
 for idx,target in enumerate((far_hand_target,hand_target)):
  if target is None:continue
  desired=(hip[0]+(target[0]-x)/scale*(1 if face>=0 else -1),floor+(target[1]-y)/scale)
  shoulder=shoulders[idx];dx,dy=sub(desired,shoulder);dist=max(.0001,math.hypot(dx,dy));L1,L2=d.arm*.49,d.arm*.51
  dd=clamp(dist,abs(L1-L2)+.001,L1+L2-.001);ux,uy=dx/dist,dy/dist
  projection=(L1*L1-L2*L2+dd*dd)/(2*dd);bend=math.sqrt(max(0,L1*L1-projection*projection))
  # elbow bends down/back rather than through the torso
  elbow=(shoulder[0]+ux*projection-uy*bend,shoulder[1]+uy*projection+ux*bend)
  arm_end=(shoulder[0]+ux*dd,shoulder[1]+uy*dd)
  arms[idx]=(shoulder,elbow,arm_end)

 # actual head coordinate, with character-specific overlap.
 overlap=5 if name in ('doraemon','pikachu','sonic','shinchan','tom','oggy') else 1
 head=add(hip,rot((0,-d.torso-d.headh*.45+overlap),tilt))
 if d.style=='sponge':head=add(hip,rot((0,-d.torso*.67),tilt))
 headtilt=tilt*(.14 if name=='pikachu' else .43)+(math.sin(t*4)*1.4 if expr in ('TALK','IDLE','SAD') else 0)
 if face_expr=='THINKING':headtilt-=4.2*intensity
 elif face_expr=='EMBARRASSED':headtilt+=5.5*intensity
 elif face_expr=='SCARED':headtilt-=3.*intensity
 hp=p.local(head,headtilt)
 ft=t+(sum(ord(c) for c in name)%41)*.115
 draw_tail(p,name,d,hip,t,expr)
 draw_leg(p,name,d,legs[0],False,r1)
 draw_arm(p,name,d,arms[0],False,expr,b1,t)
 draw_torso(torso,name,d,expr,t,face_expr)
 draw_leg(p,name,d,legs[1],True,l1)
 if name=='sonic':sonic_head(hp,face_expr,ft)
 elif name=='pikachu':pikachu_head(hp,face_expr,ft,expr)
 elif name in ('tom','oggy'):cat_head(hp,name,face_expr,ft)
 elif name=='doraemon':robotcat_head(hp,face_expr,ft)
 elif name=='spongebob':pass
 else:human_head(hp,name,face_expr,ft)
 hand=draw_arm(p,name,d,arms[1],True,expr,a1,t)
 if name=='chhota_bheem' and expr=='TALK':
  p.ellipse((hand[0]+2,hand[1]-1),5,4.8,'#f1c466');p.ellipse((hand[0]+.7,hand[1]-2),1.2,1.2,'#bd8f36',None)
 if ability and expr in ('ATTACK','SPIN','CHARGE') and not (name=='sonic' and expr=='SPIN'):ability_fx(p,name,hand,head,t)
 # Scale uses nominal visual stature, not current sprite bounding box. No
 # per-pose length changes. Foot contact uses support-side foot and smooth
 # air weighting for transition so there is no JUMP/ground snapping.
 extra={'sonic':10,'pikachu':26,'goku':18,'naruto':18,'tom':8,'oggy':7}
 nominal=(d.torso+d.leglen+d.headh+extra.get(name,0)+6) if d.style!='sponge' else (d.torso+d.leglen+8)
 scale=height/nominal
 support=max(legs[0][2][1],legs[1][2][1])+5
 q=ease(u);air=lerp(float(p0 in ('JUMP','CLIMB','FALL','SPIN')),float(p1 in ('JUMP','CLIMB','FALL','SPIN')),q)
 # in air use constant reference ankle plane, preserving relative leg poses.
 floor=locked_floor if locked_floor is not None else lerp(support,149+d.leglen+5,air)
 # Spin is a continuous articulated roll. All joints have tightened first, then
 # the whole composed geometry rotates around body mass, not a swapped photo.
 spin=lerp(float(p0=='SPIN'),float(p1=='SPIN'),q) if name=='sonic' else 0
 spin_center=(hip[0],hip[1]-d.torso*.25)
 roll=(math.sin(t*15)*18 + t*780)%360*spin
 if spin>0.001:
  canvas=canvas.rotate(-roll,Image.Resampling.BICUBIC,center=(spin_center[0]*S,spin_center[1]*S))
  if ability:
   r=Painter(canvas,S,spin_center);r.ellipse((0,0),37,36,None,'#70c8ea',1.2)
   for j in range(4):r.line([(-37,(j-1.5)*10),(-53-j*3,(j-1.5)*10)],'#8cd6f5',1.8)
 alpha=canvas.getchannel('A');bbox=alpha.getbbox()
 if bbox is None:return {}
 tile=canvas.crop(bbox)
 destw=max(1,round((bbox[2]-bbox[0])/S*scale));desth=max(1,round((bbox[3]-bbox[1])/S*scale))
 tile=tile.resize((destw,desth),Image.Resampling.LANCZOS)
 left=bbox[0]/S;right=bbox[2]/S;top=bbox[1]/S
 px=x+(left-hip[0])*scale if face>=0 else x-(right-hip[0])*scale
 py=y+(top-floor)*scale
 if face<0:tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 im.paste(tile,(round(px),round(py)),tile)
 def world(pt):
  if spin>0.001:pt=add(spin_center,rot(sub(pt,spin_center),roll))
  return(x+(pt[0]-hip[0])*scale*(1 if face>=0 else -1),y+(pt[1]-floor)*scale)
 return {'head':world(head),'hand':world(hand),'far_hand':world(arms[0][2]),'near_foot':world(legs[1][2]),'far_foot':world(legs[0][2]),'hip':world(hip),'bbox':(round(px),round(py),round(px)+destw,round(py)+desth)}
