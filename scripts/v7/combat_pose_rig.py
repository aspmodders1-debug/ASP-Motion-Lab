"""Approved two-way articulated combat rig; original code only."""
import math
from render import segment,smooth,lerp
from v4_assets import tint
from v4_rig import pixline
clashes=[]
P={
'guard':[(0,-43),(8,-77),(10,-94),(-12,-65),(-22,-47),(24,-66),(38,-67),(-17,-20),(-27,0),(21,-21),(29,0)],
'wind': [(-4,-43),(-9,-77),(-9,-94),(-28,-62),(-34,-46),(-25,-88),(-29,-110),(-18,-23),(-28,0),(16,-20),(24,0)],
'cut':[(8,-42),(22,-73),(26,-90),(1,-61),(-19,-51),(39,-69),(65,-68),(-17,-21),(-29,0),(22,-18),(36,0)],
'block': [(-9,-43),(-16,-76),(-18,-93),(-32,-64),(-14,-48),(11,-82),(26,-97),(-22,-20),(-29,0),(15,-21),(24,0)],
'crouch':[(0,-27),(15,-49),(23,-66),(-10,-40),(-23,-33),(33,-40),(48,-43),(-21,-14),(-28,0),(25,-13),(36,0)],
'lean':[(0,-40),(-25,-66),(-35,-81),(-32,-49),(-42,-57),(-3,-58),(19,-62),(-21,-20),(-31,0),(20,-16),(33,0)],
'jump':[(0,-39),(12,-71),(17,-88),(-13,-67),(-23,-53),(30,-86),(35,-109),(-18,-26),(-30,-7),(23,-25),(32,-16)],
'kick':[(3,-43),(-10,-75),(-10,-93),(-24,-61),(-37,-47),(16,-68),(36,-75),(-15,-18),(-26,0),(29,-47),(57,-53)],
'stagger':[(0,-29),(-25,-54),(-37,-68),(-38,-42),(-49,-19),(-8,-41),(2,-21),(-24,-14),(-39,0),(15,-18),(24,-6)],
'fall':[(0,-12),(-35,-20),(-53,-19),(-42,-38),(-52,-52),(-26,-7),(-42,0),(18,-12),(35,0),(9,-25),(29,-31)],
'runA':[(0,-42),(15,-74),(19,-92),(0,-55),(-15,-43),(28,-57),(40,-44),(-21,-21),(-41,0),(19,-24),(27,-8)],
'runB':[(0,-42),(15,-74),(19,-92),(25,-57),(40,-43),(0,-55),(-15,-43),(19,-21),(41,0),(-19,-24),(-27,-8)],
# New original hero traversal states: preserve the visor, scarf and proportions.
'slide':[(0,-12),(-28,-29),(-45,-36),(-38,-19),(-48,-11),(-10,-29),(7,-22),(23,-10),(47,0),(17,-5),(35,0)],
'climbA':[(0,-41),(4,-73),(5,-91),(-9,-89),(-6,-109),(14,-80),(18,-92),(-13,-23),(-18,-10),(14,-29),(22,-16)],
'climbB':[(0,-41),(4,-73),(5,-91),(-8,-80),(-9,-92),(14,-89),(16,-109),(-13,-29),(-20,-16),(14,-23),(20,-10)],
'point':[(0,-43),(8,-77),(10,-94),(-12,-65),(-22,-47),(24,-75),(48,-75),(-17,-20),(-27,0),(21,-21),(29,0)],
'cheer':[(0,-43),(4,-77),(6,-94),(-21,-90),(-30,-108),(24,-90),(33,-108),(-17,-20),(-27,0),(21,-21),(29,0)],

}

def sample(tr,t):
 a,b,u=segment(tr,t);q=smooth(u)
 x=lerp(a[1],b[1],q);y=lerp(a[2],b[2],q);f=a[4] if u<.83 else b[4]
 # Body roll during recoil and air motion, not just root translation.
 theta=math.radians(lerp(a[6],b[6],q));pts=[]
 for p,r in zip(P[a[3]],P[b[3]]):
  xx=lerp(p[0],r[0],q)*f;yy=lerp(p[1],r[1],q)+42
  pts.append((x+xx*math.cos(theta)-yy*math.sin(theta),y-42+xx*math.sin(theta)+yy*math.cos(theta)))
 return x,y,f,theta,pts,lerp(a[5],b[5],q)
def polyseg(d,a,b,width,col,border):
 dx=b[0]-a[0];dy=b[1]-a[1];l=max(1,math.hypot(dx,dy));u=(-dy/l*width/2,dx/l*width/2)
 p=[(a[0]+u[0],a[1]+u[1]),(b[0]+u[0],b[1]+u[1]),(b[0]-u[0],b[1]-u[1]),(a[0]-u[0],a[1]-u[1])]
 d.polygon(p,fill=col,outline=border,width=2);d.line((p[0],p[1]),fill=tint(col,1.24),width=2)
def blade(d,h,angle,face,col):
 x,y=h;dx=math.cos(angle)*face;dy=math.sin(angle);px=-dy*face;py=math.cos(angle)
 def p(l,w):return(x+dx*l+px*w,y+dy*l+py*w)
 d.polygon([p(-12,-3),p(11,-3),p(11,3),p(-12,3)],fill='#bb9468',outline='#312f3b',width=1)
 d.polygon([p(8,-10),p(15,-10),p(15,10),p(8,10)],fill='#d4bea1',outline='#47414b',width=2)
 d.polygon([p(15,-6),p(59,-6),p(73,0),p(59,6),p(15,6)],fill=col,outline='#2e515e',width=2);d.line([p(18,-3),p(58,-3),p(70,0)],fill='#fff1df',width=2)
 return p(73,0)
clashes=[.24,1.91,4.64]
hero_hits=[1.17,2.30,6.17,7.13]
enemy_hits=[3.23]
def contact_tip(s1,s2,t,angle):
 # A clash uses a common physical intersection near the midpoint of hand positions.
 h=s1[4][6];h2=s2[4][6]
 for c in clashes:
  if abs(t-c)<.095:
   target=((h[0]+h2[0])/2,(h[1]+h2[1])/2-35);a=math.atan2(target[1]-h[1],(target[0]-h[0])*s1[2])
   return lerp(angle,a,1-abs(t-c)/.095)
 return angle
def draw_actor(d,s,is_hero,angle,kind=0,hitflash=False,weapon=True):
 x,y,f,theta,ps,_=s;hip,sh,h,e1,h1,e2,h2,k1,f1,k2,f2=ps
 d.ellipse((x-26,y-4,x+26,y+4),fill='#243944')
 if is_hero:
  col=(252,182,76);dark=(144,88,51);ed='#152b33'
  for pts,c,w in [((hip,k1,f1),dark,8),((sh,e1,h1),dark,7),((hip,sh),col,10),((hip,k2,f2),col,8),((sh,e2,h2),col,8)]:
   pixline(d,pts,ed,w+3);pixline(d,pts,c,w)
  hx,hy=h;d.polygon([(hx-14,hy-11),(hx-5,hy-18),(hx+10,hy-15),(hx+17,hy),(hx+9,hy+15),(hx-10,hy+15),(hx-16,hy+4)],fill=col,outline=ed,width=3)
  d.rounded_rectangle((hx-10,hy-5,hx+10,hy+5),radius=3,fill='#16313a');d.rectangle((hx-6,hy-3,hx-3,hy+3),fill='#fff0d0');d.rectangle((hx+3,hy-3,hx+6,hy+3),fill='#fff0d0')
  pixline(d,[(sh[0]-6,sh[1]+3),(sh[0]+7,sh[1]+3),(sh[0]-f*18,sh[1]+12)],(204,101,61),4)
  for xx,yy in (h1,h2):d.ellipse((xx-4,yy-4,xx+4,yy+4),fill='#fed894',outline=ed,width=1)
  return blade(d,h2,angle,f,'#6cdce0') if weapon else h2
 else:
  c=(138,167,130) if kind==0 else (186,194,179);cloth=(93,122,105) if kind==0 else (108,110,127);border='#30474c'
  if hitflash:c=(226,167,139)
  for i,(a,b) in enumerate([(hip,k1),(k1,f1),(sh,e1),(e1,h1),(hip,k2),(k2,f2),(sh,e2),(e2,h2)]):
   polyseg(d,a,b,13 if i in (0,1,4,5) else 12,c if i not in (0,4) else cloth,border)
  polyseg(d,hip,sh,36,cloth,border)
  hx,hy=h
  # head rotates with torso, block profile and visible face.
  v=[(-21,-22),(21,-22),(21,18),(-21,18)]
  pp=[(hx+xx*math.cos(theta)-yy*math.sin(theta),hy+xx*math.sin(theta)+yy*math.cos(theta)) for xx,yy in v]
  d.polygon(pp,fill=c,outline=border,width=3);d.line((pp[0],pp[1]),fill=tint(c,1.3),width=3)
  for ex in (-10,8):
   d.rectangle((hx+ex-3,hy-8,hx+ex+4,hy-2),fill='#263b40')
  d.rectangle((hx-8,hy+5,hx+8,hy+9),fill='#5b6d65')
  return blade(d,h2,angle,f,'#e2a16d')
def sparks(d,x,y,q,clr):
 for i in range(16):
  a=i*2.4;rad=6+q*(45+(i%4)*7);xx=x+math.cos(a)*rad;yy=y+math.sin(a)*rad+q*q*23
  z=max(1,int((2+i%4)*(1-q)));d.rectangle((xx-z,yy-z,xx+z,yy+z),fill=clr if i%3 else '#fff5d7')

