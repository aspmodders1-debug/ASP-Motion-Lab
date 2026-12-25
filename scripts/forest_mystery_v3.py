"""Original private 38-second visual-first narrative, scene-specific camera and cue plan.
Uses the improved guest rig API, original code-native environment and props.
No external or user images are embedded in public source.
"""
import math, random, json, argparse, subprocess, tempfile
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from render import segment,lerp,smooth
from v4_assets import tile,tint,gem
from v6_character_catalog import draw_creature
from combat_pose_rig import sample,draw_actor,sparks
from guest_joint_rig import draw_guest
W,H,FPS,DUR=720,1280,30,38
WW,HH,FLOOR=1600,1400,960
def clip(v,a=0,b=1):return max(a,min(b,v))
def ease(t,a,b):return smooth(clip((t-a)/(b-a)))
def k(t,x,y,p='guard',f=1,a=-.8,b=0):return(t,x,y,p,f,a,b)
def g(t,x,y,p='IDLE',f=1):return(t,x,y,p,f)
def track(run,t):
 a,b,u=segment(run,t);q=smooth(u);return lerp(a[1],b[1],q),lerp(a[2],b[2],q),a[3],b[3],u,a[4] if u<.8 else b[4]
def tree(d,x,y,h,w,col,leaf,seed,far=False):
 r=random.Random(seed);d.polygon([(x-w/2,y),(x-w*.35,y-h),(x+w*.32,y-h),(x+w/2,y)],fill=col)
 for j in range(11):
  xx=x+r.uniform(-w*.35,w*.35);yy=y-r.uniform(0,h);d.rectangle((xx,yy,xx+r.randint(2,6),yy+r.randint(12,42)),fill=tint(col,.8 if j%2 else 1.2))
 for dx,dy,c in [(-w*1.4,-h*.77,.83),(w*.9,-h*.82,.95),(-w*.5,-h*.98,1.03),(w*.8,-h*1.08,.93)]:
  xx=x+dx;yy=y+dy;ww=w*2.7;hh=h*.31
  d.polygon([(xx-ww/2,yy+hh*.35),(xx-ww/2,yy-hh*.1),(xx-ww*.25,yy-hh*.1),(xx-ww*.25,yy-hh*.4),(xx+ww*.25,yy-hh*.4),(xx+ww*.25,yy-hh*.2),(xx+ww/2,yy-hh*.2),(xx+ww/2,yy+hh*.35)],fill=tint(leaf,c))
  for i in range(9):
   tx=xx+r.uniform(-ww*.35,ww*.35);ty=yy+r.uniform(-hh*.08,hh*.28);d.rectangle((tx,ty,tx+r.randint(5,15),ty+r.randint(4,11)),fill=tint(leaf,r.uniform(.72,1.12)))
 if not far:
  d.line([(x,y-h*.51),(x-w*.8,y-h*.61),(x-w*1.3,y-h*.75)],fill=tint(col,.76),width=13)
  d.line([(x,y-h*.66),(x+w*.95,y-h*.82)],fill=tint(col,1.1),width=11)
def base_world(mode):
 im=Image.new('RGB',(WW,HH));d=ImageDraw.Draw(im);r=random.Random({'road':284,'tunnel':997,'reveal':451}[mode])
 top,bottom=((17,35,59),(70,104,99)) if mode=='road' else ((12,25,44),(45,65,68)) if mode=='tunnel' else ((36,53,80),(91,117,100))
 for y in range(HH):
  q=min(1,y/FLOOR);d.line((0,y,WW,y),fill=tuple(int(lerp(a,b,q)) for a,b in zip(top,bottom)))
 d.ellipse((1170,110,1314,254),fill=(162,182,175));d.ellipse((1207,91,1337,237),fill=top)
 for layer in (0,1,2):
  for j,x in enumerate(range(-100,WW+200,115 if layer==0 else 190 if layer==1 else 280)):
   h=r.randint(290,670) if layer<2 else r.randint(540,820);y=FLOOR-35+layer*15
   c=[(34,57,68),(39,66,68),(45,63,56)][layer];l=[(36,67,74),(38,85,79),(38,86,67)][layer]
   tree(d,x+r.randint(-50,55),y,h,33+layer*11,c,l,j*19+layer*71,layer<2)
 for i in range(85):
  x=r.randrange(WW);y=FLOOR-r.randrange(0,62);c=tint((63,110,80),r.uniform(.6,1.35))
  for j in range(3):d.line((x+j*5,y,x+j*5+r.randrange(-8,8),y-r.randrange(9,23)),fill=c,width=3)
 # ground terraced pixel path, stable lighting
 for y in range(FLOOR,HH,38):
  for x in range(-40,WW,40):
   c=(70,78,70) if mode!='tunnel' else (62,67,75)
   im.paste(tile(tint(c,r.uniform(.82,1.16)),r.randrange(24),'stone',40).resize((40,38)),(x,y))
 d.rectangle((0,FLOOR,WW,FLOOR+8),fill=(144,154,119));d.rectangle((0,FLOOR+9,WW,FLOOR+15),fill=(65,82,66))
 # Darkening toward the bottom keeps attention on characters rather than decorative tiles.
 for yy in range(FLOOR+20,HH):
  fade=clip((yy-FLOOR)/240)*.24
  if fade>0:
   line=im.crop((0,yy,WW,yy+1));line=Image.blend(line,Image.new('RGB',(WW,1),(18,30,35)),fade);im.paste(line,(0,yy))
 for x in range(0,WW,47):
  yy=FLOOR+r.randrange(22,80);d.rectangle((x,yy,x+r.randrange(5,18),yy+3),fill=(126,132,105))
 if mode!='road':
  # ruined wall and broken arch, providing a physical projection surface.
  for yy in range(395,FLOOR,32):
   for xx in range(720,WW,58):
    if xx<820 and yy<565:continue
    im.paste(tile(tint((56,68,80),r.uniform(.75,1.15)),r.randrange(24),'stone',58).resize((58,32)),(xx+(29 if yy//32%2 else 0),yy))
  d.polygon([(1000,960),(1000,670),(1065,603),(1160,565),(1255,603),(1320,670),(1320,960)],fill='#172b3a',outline='#849584',width=7)
  d.rectangle((1160,650,1295,960),fill='#213747')
  for yy in range(660,960,45):d.line((1160,yy,1295,yy),fill='#304954',width=3)
  d.rectangle((785,915,1070,960),fill='#72796d',outline='#344c4c',width=4)
 return im
def pix_moto(d,x,y,t,speed,headlight=True):
 # readable motorcycle + single rigid sidecar; wheels anchored to ground.
 cy=y-29;w1=x-79;w2=x+82
 for xx in (w1,w2):
  d.ellipse((xx-31,cy-31,xx+31,cy+31),fill='#18292f',outline='#0d1823',width=5)
  d.ellipse((xx-20,cy-20,xx+20,cy+20),fill='#6c8589',outline='#b5c0b0',width=3)
  for j in range(5):
   a=t*speed/22+j*math.tau/5;d.line((xx,cy,xx+18*math.cos(a),cy+18*math.sin(a)),fill='#31474f',width=4)
  d.ellipse((xx-5,cy-5,xx+5,cy+5),fill='#d6bc8d')
 d.line([(w1,cy),(x-24,y-82),(x+40,y-61),(w1,cy),(x+40,y-61),(w2,cy)],fill='#182b36',width=13)
 d.line([(w1,cy),(x-24,y-82),(x+40,y-61),(w1,cy),(x+40,y-61),(w2,cy)],fill='#6c9e9e',width=8)
 d.polygon([(x-29,y-85),(x+23,y-91),(x+42,y-69),(x+18,y-56),(x-31,y-58)],fill='#c77545',outline='#242d36',width=4)
 d.line((x+11,y-88,x+34,y-83),fill='#e6b47c',width=3)
 d.rounded_rectangle((x-63,y-95,x-11,y-83),radius=4,fill='#172d34',outline='#819a8b',width=2)
 d.rounded_rectangle((x-113,y-90,x-63,y-80),radius=3,fill='#26363b',outline='#819a8b',width=2)
 d.line([(x+82,cy),(x+43,y-100),(x+57,y-111)],fill='#849b9c',width=7)
 d.line((x+40,y-111,x+70,y-111),fill='#182833',width=7)
 d.ellipse((x+62,y-105,x+80,y-85),fill='#ffe9ab' if headlight else '#52636b',outline='#263746',width=3)
 d.rectangle((x-113,y-86,x-104,y-77),fill='#e3635e')
 # sidecar visible in foreground
 d.rounded_rectangle((x-130,y-52,x-8,y-20),radius=8,fill='#637b87',outline='#1d3341',width=4)
 d.line((x-126,y-47,x-12,y-47),fill='#9ab6b4',width=3)
 d.ellipse((x-83,y-36,x-49,y-2),fill='#1e3038',outline='#101c2b',width=3);d.ellipse((x-76,y-29,x-56,y-9),fill='#8a9c9a',outline='#46585e',width=2)
def log(d,x,y,angle,scale=1):
 p0=(x,y);p1=(x+math.cos(angle)*132*scale,y+math.sin(angle)*132*scale);dx=p1[0]-x;dy=p1[1]-y;L=max(1,math.hypot(dx,dy));nx=-dy/L*16*scale;ny=dx/L*16*scale
 d.polygon([(x+nx,y+ny),(p1[0]+nx,p1[1]+ny),(p1[0]-nx,p1[1]-ny),(x-nx,y-ny)],fill='#7d5948',outline='#342f35',width=3)
 d.line([(x+nx*.55,y+ny*.55),(p1[0]+nx*.55,p1[1]+ny*.55)],fill='#b38f60',width=4)
 d.ellipse((x-13*scale,y-13*scale,x+13*scale,y+13*scale),fill='#ad865e',outline='#654b42',width=3)
 d.ellipse((p1[0]-13*scale,p1[1]-13*scale,p1[0]+13*scale,p1[1]+13*scale),fill='#b49167',outline='#654b42',width=3)
 d.line([(x+dx*.46,y+dy*.46),(x+dx*.4-25,y+dy*.4-24),(x+dx*.38-36,y+dy*.38-32)],fill='#7a5a46',width=8)
def kitten(d,x,y,t,face=1,walking=False):
 # Original small block-art cat; short square muzzle, triangular ears and flexible tail.
 def p(xx,yy):return (x+face*xx,y+yy)
 def poly(points,c,ed='#332f37',w=2):d.polygon([p(*v) for v in points],fill=c,outline=ed,width=w)
 def rect(x1,y1,x2,y2,c,ed='#332f37',w=2):
  a,b=p(x1,y1),p(x2,y2);d.rectangle((min(a[0],b[0]),a[1],max(a[0],b[0]),b[1]),fill=c,outline=ed,width=w)
 a=3*math.sin(t*14) if walking else 0
 d.line([p(-20,-17),p(-34,-22),p(-41,-42+4*math.sin(t*5))],fill='#342f38',width=10)
 d.line([p(-20,-17),p(-34,-22),p(-41,-42+4*math.sin(t*5))],fill='#c6a278',width=6)
 rect(-21,-28,17,-9,'#c9a578')
 for j,dx in enumerate((-16,-6,6,15)):rect(dx+(-1)**j*a,-12,dx+6+(-1)**j*a,-1,'#ad8b69')
 rect(7,-48,35,-18,'#d9b88d')
 poly([(8,-46),(9,-59),(20,-48)],'#d9b88d');poly([(25,-47),(34,-59),(34,-46)],'#d9b88d')
 poly([(11,-48),(12,-54),(17,-48)],'#d6a9a8',None,1);poly([(27,-48),(32,-54),(32,-48)],'#d6a9a8',None,1)
 rect(13,-40,19,-33,'#f9f0cc');rect(25,-40,31,-33,'#f9f0cc');rect(16,-39,18,-34,'#2e4142');rect(28,-39,30,-34,'#2e4142')
 rect(21,-30,24,-27,'#ad7677',None,1)
 d.line([p(22,-27),p(20,-24),p(18,-25)],fill='#674f50',width=1)
def beam(im,x,y,end,weight):
 layer=Image.new('RGBA',im.size);d=ImageDraw.Draw(layer);d.polygon([(x,y-4),(end,y-180),(end,y+82),(x,y+4)],fill=(237,216,131,round(54*weight)))
 im.alpha_composite(layer)
@lru_cache(maxsize=128)
def glow_tile(col,rad,a):
 h=rad*3;layer=Image.new('RGBA',(h*2,h*2));d=ImageDraw.Draw(layer);d.ellipse((h-rad,h-rad,h+rad,h+rad),fill=(*col,a));return layer.filter(ImageFilter.GaussianBlur(rad*.42))
def glow(im,x,y,col,rad=115,a=85):
 h=rad*3;layer=glow_tile(tuple(col),int(rad),int(round(a/5)*5));im.alpha_composite(layer,(round(x-h),round(y-h)))
def draw_shadow(im,x,y,t):
 # Same articulated kitten geometry projected onto the wall, not an unrelated silhouette.
 # Preserve ear spacing and paw/tail proportions. Scale becomes large because lamp is
 # close to the kitten and the wall beyond it.
 m=Image.new('RGBA',(120,96));kitten(ImageDraw.Draw(m),63,84,t,face=-1,walking=True)
 alpha=m.getchannel('A');bbox=alpha.getbbox();alpha=alpha.crop(bbox)
 scale=2.65;mask=alpha.resize((round(alpha.width*scale),round(alpha.height*scale)),Image.Resampling.NEAREST)
 fill=Image.new('RGBA',mask.size,(12,24,37,222));fill.putalpha(mask.point(lambda v:round(v*.87)))
 im.alpha_composite(fill,(round(x-mask.width/2),round(y-mask.height)))
def log_geometry(t):
 # Continuous rigid body: lift, hold while the kitten crawls right, then carry left
 # and place down well behind the freed animal.
 if t<22.2:rx,ry,ang=890,FLOOR-17,math.pi*1.10
 elif t<25.2:
  u=ease(t,22.2,25.2);rx,ry,ang=890,lerp(FLOOR-17,FLOOR-72,u),lerp(math.pi*1.10,math.pi,u)
 elif t<27.1:rx,ry,ang=890,FLOOR-72,math.pi
 elif t<29.6:
  u=ease(t,27.1,29.6);rx,ry,ang=lerp(890,755,u),lerp(FLOOR-72,FLOOR-18,u),math.pi
 else:rx,ry,ang=755,FLOOR-18,math.pi
 left=(rx+132*math.cos(ang),ry+132*math.sin(ang));right=(rx,ry)
 return left,right,ang
def hero_contact(st,target,other=None):
 pts=list(st[4]);sh=pts[1]
 for pair,tgt in [((5,6),target),((3,4),other)]:
  if tgt is None:continue
  dx,dy=tgt[0]-sh[0],tgt[1]-sh[1];dist=max(.0001,math.hypot(dx,dy));L1,L2=29,28;dd=min(dist,L1+L2-.001)
  ux,uy=dx/dist,dy/dist;proj=(L1*L1-L2*L2+dd*dd)/(2*dd);perp=math.sqrt(max(0,L1*L1-proj*proj))
  pts[pair[0]]=(sh[0]+ux*proj-uy*perp,sh[1]+uy*proj+ux*perp);pts[pair[1]]=(sh[0]+ux*dd,sh[1]+uy*dd)
 return (*st[:4],pts,st[5])
HERO=[k(0,396,925,'jump'),k(.36,407,865,'jump'),k(.86,414,824,'jump'),k(1.28,429,863,'jump'),k(1.73,454,960,'crouch'),k(2.4,470,960,'guard'),k(3.05,472,960,'block'),k(3.7,483,960,'guard'),k(4.4,490,960,'lean'),k(5,545,960,'crouch'),k(5.8,567,960,'guard'),k(6.8,625,960,'runA'),k(7.4,643,960,'guard'),k(8.5,650,960,'lean'),k(9.8,637,960,'block'),k(11.2,647,960,'guard'),k(13,677,960,'guard'),k(14.2,696,960,'crouch'),k(15.3,730,960,'guard'),k(17,744,960,'lean'),k(18.2,750,960,'guard'),k(19.5,754,960,'guard'),k(20.5,725,960,'crouch'),k(21.5,734,960,'crouch'),k(22.8,741,960,'block'),k(24.1,773,960,'wind'),k(25.1,775,960,'guard'),k(26.5,776,960,'crouch'),k(27.6,790,960,'guard'),k(29.3,606,960,'crouch'),k(29.6,606,960,'guard'),k(30.7,813,960,'runA'),k(32,852,960,'crouch'),k(33,852,960,'crouch'),k(34.2,920,960,'guard'),k(35.2,965,960,'runA'),k(36.4,1060,960,'runB'),k(38,1155,960,'runA')]
SONIC=[g(0,135,960,'RUN'),g(.8,184,960,'SCARED'),g(1.8,270,960,'RUN'),g(2.5,340,960,'RUN'),g(3.5,400,960,'RUN'),g(4.4,408,960,'TALK'),g(5,433,960,'JUMP'),g(5.7,456,960,'IDLE'),g(6.8,535,960,'RUN'),g(7.7,577,960,'SCARED'),g(9.8,574,960,'SCARED'),g(11.2,595,960,'TALK'),g(13,520,960,'WALK',-1),g(14.3,508,960,'IDLE'),g(16.2,521,960,'TALK'),g(18.2,681,960,'IDLE'),g(20.0,670,960,'BRACE'),g(20.65,680,960,'CHARGE'),g(21.0,790,810,'SPIN'),g(21.48,940,818,'SPIN'),g(21.78,947,960,'GRIP',-1),g(22.6,940,960,'BRACE',-1),g(24.1,939,960,'BRACE',-1),g(25.2,940,960,'IDLE',-1),g(26.6,931,960,'IDLE'),g(28,912,960,'TALK'),g(29.3,780,960,'GRIP',-1),g(29.6,780,960,'IDLE'),g(30.5,911,960,'RUN'),g(31.5,970,960,'IDLE',-1),g(33,970,960,'TALK',-1),g(34.2,1000,960,'TALK'),g(35.5,1038,960,'WALK'),g(36.6,1141,960,'RUN'),g(38,1225,960,'RUN')]
PIKA=[g(0,58,960,'RUN'),g(.8,105,960,'SCARED'),g(1.8,182,960,'RUN'),g(2.5,251,960,'RUN'),g(3.5,304,960,'RUN'),g(4.4,324,960,'TALK'),g(5,402,960,'JUMP'),g(5.7,409,960,'IDLE'),g(7.2,471,960,'RUN'),g(9.1,499,960,'SCARED'),g(11.8,505,960,'TALK'),g(13.3,534,960,'WALK'),g(15,570,960,'CHARGE'),g(16.4,597,960,'ATTACK'),g(17.7,635,960,'WALK'),g(19.5,688,960,'TALK'),g(21,655,960,'IDLE'),g(22.8,659,960,'IDLE'),g(25.5,672,960,'TALK'),g(28,691,924,'JUMP'),g(29.5,694,960,'IDLE'),g(30.5,695,960,'IDLE'),g(32.5,785,960,'WALK'),g(34.8,843,960,'TALK'),g(35.4,895,960,'RUN'),g(36.6,970,960,'RUN'),g(38,1065,960,'RUN')]
# Shot cuts use target-specific framing, each starts from readable composition.
SHOTS=[
 (0,1.1,330,840,2.43,388,827,2.48,'road','near-miss'),
 (1.1,2.7,405,852,2.30,429,873,2.25,'road','landing'),
 (2.7,4.1,500,867,2.30,525,875,2.34,'tunnel','brake'),
 (4.1,5.5,469,871,2.73,493,875,2.73,'tunnel','riderless'),
 (5.5,7.7,550,878,2.36,596,875,2.30,'tunnel','investigate'),
 (7.7,9.1,1014,804,2.48,1014,804,2.48,'tunnel','shadow'),
 (9.1,10.8,612,870,3.02,614,870,3.07,'tunnel','reaction'),
 (10.8,12.5,626,888,3.2,638,892,3.35,'tunnel','blackout'),
 (12.5,14.3,571,872,3.26,597,864,3.23,'tunnel','plan'),
 (14.3,16.7,610,884,3.45,620,887,3.48,'tunnel','power'),
 (16.7,18.4,980,868,2.55,878,890,2.60,'reveal','matched shadow and kitten'),
 (18.4,20.1,856,887,2.72,793,877,2.48,'reveal','understand'),
 (20.1,22.2,818,854,2.16,835,866,2.50,'reveal','contact'),
 (22.2,23.8,827,879,2.52,830,866,2.50,'reveal','lift'),
 (23.8,25.2,830,865,2.52,842,865,2.52,'reveal','lift close-up'),
 (25.2,27.4,865,881,2.35,924,882,2.35,'reveal','kitten free'),
 (27.4,30.5,819,880,2.42,836,880,2.36,'reveal','relief'),
 (30.5,34.8,875,881,2.25,904,885,2.52,'reveal','kitten thanks'),
 (34.8,38,973,872,2.16,1150,870,1.98,'reveal','safe walk')
]
def ride_position(t):
 if t<2.7:return lerp(238,510,t/2.7),101
 if t<5:return lerp(510,515,ease(t,2.7,4)),max(0,96*(1-ease(t,2.7,3.45)))
 return 515,0

@lru_cache(maxsize=16)
def arc_table(data):
 distances=[0.]
 for a,b in zip(data,data[1:]):distances.append(distances[-1]+abs(b[1]-a[1]))
 return distances
def world_step_targets(track_data,t,cycle=.72,foot_sep=4,sole_offset=6,lift=10,phase_only=False):
 """Distance-parametrized world stance contacts: as the actor accelerates,
 its cadence responds automatically, with no stance foot translation.
 Returns far/near targets (or phases for event cues).
 """
 a,b,u=segment(track_data,t);duration=max(.001,b[0]-a[0]);speed=abs(b[1]-a[1])/duration
 grounded=abs(a[2]-FLOOR)<1 and abs(b[2]-FLOOR)<1
 if not grounded or speed<25 or not any(str(z[3]).upper() in ('WALK','RUN','RUNA','RUNB','CARRY') for z in (a,b)):return None
 data=tuple(track_data);ds=arc_table(data);idx=data.index(a);dist=ds[idx]+abs(b[1]-a[1])*smooth(u)
 # A fixed 48-world-pixel stride, adjusted only through actual distance. 56%
 # of each cycle remains planted; swing has eased horizontal and vertical arcs.
 stride=46.;stance=.56
 def x_at(val):
  val=clip(val,0,ds[-1])
  for j in range(len(ds)-1):
   if ds[j+1]>=val and ds[j+1]>ds[j]:return lerp(data[j][1],data[j+1][1],(val-ds[j])/(ds[j+1]-ds[j]))
  return data[-1][1]
 out=[];phases=[]
 for j in range(2):
  ph=(dist/stride+j*.5)%1;start=dist-ph*stride
  phases.append(ph)
  prior=x_at(start+stride*stance*.5)+(j*2-1)*foot_sep
  future=x_at(start+stride+stride*stance*.5)+(j*2-1)*foot_sep
  if ph<stance:tx,ty=prior,FLOOR-sole_offset
  else:
   q=(ph-stance)/(1-stance);tx=lerp(prior,future,smooth(q));ty=FLOOR-sole_offset-lift*math.sin(math.pi*q)
  out.append((tx,ty))
 return phases if phase_only else out
def footfall_cues():
 # Only record a contact cue on an actual distance-phased swing-to-stance
 # transition while the relevant actor is visible in the chosen shot.
 rows=[]
 for actor,data,gain in [('hero',HERO,-3),('sonic',SONIC,-6)]:
  prev=None
  for i in range(FPS*DUR):
   t=i/FPS;ph=world_step_targets(data,t,phase_only=True)
   if ph is not None and prev is not None and not 21.8<=t<=29.6:
    x,y,*_=track(data,t);s=active_shot(t);q=ease(t,s[0],s[1]);cx=lerp(s[2],s[5],q);z=lerp(s[4],s[7],q);visible=abs(x-cx)<W/z*.49
    if visible:
     for j,p in enumerate(ph):
      if p<.24 and prev[j]>.78:
       rows.append((round(t,3),'step_gravel' if t<4.1 or t>34.8 else 'step_stone',gain,max(-.72,min(.72,(x-cx)/(W/z*.5)))))
   prev=ph
 # Prevent stacking excessive footsteps from two characters within 85ms.
 out=[]
 for row in sorted(rows):
  if out and row[0]-out[-1][0]<.085:
   if row[2]>out[-1][2]:out[-1]=row
  else:out.append(row)
 return out
def hero_motion(t):
 st=sample(HERO,t);targets=world_step_targets(HERO,t,cycle=.69,foot_sep=6,sole_offset=0,lift=13)
 if targets is None:return st
 x,y,f,theta,ps,angle=st;ps=list(ps);hip,sh=ps[:2]
 for idx,foot in enumerate(targets):
  Hx,Hy=hip;dx,dy=foot[0]-Hx,foot[1]-Hy;dist=max(.001,math.hypot(dx,dy));L1,L2=25,27;dd=min(dist,L1+L2-.01)
  ux,uy=dx/dist,dy/dist;proj=(L1*L1-L2*L2+dd*dd)/(2*dd);perp=math.sqrt(max(0,L1*L1-proj*proj))
  knee=(Hx+ux*proj+f*uy*perp,Hy+uy*proj-f*ux*perp);pidx=7+idx*2;ps[pidx]=knee;ps[pidx+1]=(Hx+ux*dd,Hy+uy*dd)
  phase=world_step_targets(HERO,t,phase_only=True)[idx]*math.tau;sw=math.sin(phase)
  ex=sh[0]-f*17*sw;ey=sh[1]+20;h1=(ex-f*18*sw,ey+15-9*max(0,-sw))
  ps[3+idx*2]=(ex,ey);ps[4+idx*2]=h1
 return (x,y,f,theta,ps,angle)
def active_shot(t):return next((s for s in SHOTS if s[0]<=t<s[1]),SHOTS[-1])
def draw_hero(d,st,weapon=False):return draw_actor(d,st,True,st[-1],weapon=weapon)
class Mystery:
 def __init__(self):self.worlds={m:base_world(m) for m in ('road','tunnel')};self.worlds['reveal']=self.worlds['tunnel']
 def render(self,i):
  t=i/FPS;start,end,c0,y0,z0,c1,y1,z1,mode,name=active_shot(t);q=ease(t,start,end);camx=lerp(c0,c1,q);camy=lerp(y0,y1,q);zoom=lerp(z0,z1,q)
  im=self.worlds[mode].convert('RGBA');mx,vel=ride_position(t);d=ImageDraw.Draw(im)
  lamp=t<11.9 or t>16.25;light=1 if lamp else 0
  lx=lerp(mx+70,650,ease(t,3.0,4.2));ly=lerp(FLOOR-95,FLOOR-18,ease(t,3.0,4.2))-12*math.sin(math.pi*ease(t,3,4.2))
  if 3<t<34.8 and lamp:
   beam(im,lx,ly,1090,light)
   if t<18:glow(im,1022,FLOOR-115,(230,210,145),155,85)
  if 13.5<t<17.2:glow(im,lx,ly,(232,218,122),80,110*ease(t,13.5,16.0))
  d=ImageDraw.Draw(im)
  if 3<t<35:
   d.rounded_rectangle((lx-20,ly-13,lx+21,ly+14),radius=4,fill='#6b7974',outline='#20333d',width=3);d.rectangle((lx-22,ly-17,lx+16,ly-11),fill='#a2a99a',outline='#273b3e',width=2);d.ellipse((lx+4,ly-10,lx+22,ly+11),fill='#ffe7a1' if lamp else '#3e505c',outline='#253947',width=2)
  # Rigid log and matching shadow are tied to the same physical event.
  left,right,ang=log_geometry(t)
  if 2.7<t:
   if 7.7<t<19.8 and lamp:
    draw_shadow(im,1014,FLOOR-6,t)
   d=ImageDraw.Draw(im)
   if t<16.7:log(d,*right,ang,1.)
   else:
    fx=853 if t<25.2 else lerp(853,994,ease(t,25.2,27.1))
    if t>=30.6:fx=lerp(994,914,ease(t,30.6,32.4)) if t<32.4 else lerp(914,1102,ease(t,34.2,38))
    walking=(25.2<t<27.1 or 30.6<t<32.4 or t>34.2)
    if t<25.2:kitten(d,fx+1.3*math.sin(t*13),FLOOR,t,face=-1,walking=False)
    log(d,*right,ang,1.)
    if t<22.2:
     # Keep the face and exposed paw visible in front of the log.
     d.rectangle((fx-35,FLOOR-48,fx-7,FLOOR-18),fill='#d9b88d',outline='#49383d',width=2)
     d.polygon([(fx-35,FLOOR-48),(fx-34,FLOOR-59),(fx-25,FLOOR-48)],fill='#d9b88d',outline='#49383d')
     d.polygon([(fx-15,FLOOR-48),(fx-7,FLOOR-59),(fx-7,FLOOR-46)],fill='#d9b88d',outline='#49383d')
     d.rectangle((fx-29,FLOOR-40,fx-23,FLOOR-34),fill='#f5edcb',outline='#3c3437');d.rectangle((fx-18,FLOOR-40,fx-12,FLOOR-34),fill='#f5edcb',outline='#3c3437')
     d.point((fx-26,FLOOR-37),fill='#273943');d.point((fx-15,FLOOR-37),fill='#273943');d.rectangle((fx-23,FLOOR-31,fx-20,FLOOR-28),fill='#a77478')
     pawx=fx-22;yy=FLOOR-7+2*math.sin(t*11);d.rectangle((pawx-4,yy-6,pawx+11,yy+3),fill='#dabd94',outline='#67483e',width=2)
  # bike, with wheels spinning and fixed mechanical geometry.
  pix_moto(d,mx,FLOOR,t,vel,headlight=t<3)
  if name=='brake' and t<3.45:
   for n in range(7):
    p=(t-2.7)/.75;xx=mx-115-n*11-p*60;yy=FLOOR-2-p*(10+n*2);d.rectangle((xx,yy,xx+5,yy+4),fill='#a9a78b')
  hs=hero_motion(t);sx,sy,sa,sb,su,sf=track(SONIC,t);px,py,pa,pb,pu,pf=track(PIKA,t)
  # Both characters approach the separately graspable ends. Contact is solved
  # with fixed upper/lower arm lengths and the same rigid log transform.
  active=21.8<=t<=29.6
  if active:
   weight=ease(t,21.8,22.2)*(1-ease(t,29.25,29.6))
   # y-target is the upper surface, not an arbitrary midpoint in the log.
   h_target=(left[0]+7,left[1]-9);h_far=(left[0]+18,left[1]-8)
   s_target=(right[0]-4,right[1]-19);s_far=(right[0]+10,right[1]-24)
   # actual body follows each endpoint; fixed standing height, no floating roots
   root_h=left[0]-35;root_s=right[0]+16
   st=sample([k(0,root_h,FLOOR,'crouch'),k(38,root_h,FLOOR,'crouch')],t)
   if 27.1<t<29.6:
    # carry step legs alternate rather than sliding with the log
    pp=list(st[4]);hip=pp[0];ph=(t-27.1)*math.tau/.75
    for j in range(2):
     r=ph+j*math.pi;foot=(root_h+22*math.sin(r),FLOOR-8*max(0,math.cos(r)))
     pp[7+2*j]=((hip[0]+foot[0])/2+5,(hip[1]+foot[1])/2-5);pp[8+2*j]=foot
    st=(*st[:4],pp,st[5])
   st=hero_contact(st,h_target,h_far)
   # fade from prior poses during approach/withdrawal, actual contact is exact during load
   hs=(*hs[:4],[(lerp(a[0],b[0],weight),lerp(a[1],b[1],weight)) for a,b in zip(hs[4],st[4])],hs[5])
   hs=(lerp(hs[0],root_h,weight),*hs[1:])
   sx=lerp(sx,root_s,weight);sy=FLOOR;sf=-1
   sa=sb='CARRY' if 27.1<t<29.6 else 'GRIP';su=0
   s_target=s_target if weight>.98 else None;s_far=s_far if weight>.98 else None
  else:s_target=s_far=None
  # Spread the third character out of the log carry path; it can be seen reacting.
  if 21.8<t<29.6:px=lerp(px,560,ease(t,25.7,27.3))
  for xx in (hs[0],sx,px):d.ellipse((xx-22,FLOOR-4,xx+22,FLOOR+4),fill='#243944')
  pa_anchors=draw_guest(im,'pikachu',px,py,pf,pa,pb,pu,t,height=105,ability=False)
  sonic_feet=world_step_targets(SONIC,t,cycle=.73,foot_sep=4,sole_offset=6,lift=9) if not active else None
  so_anchors=draw_guest(im,'sonic',sx,sy,sf,sa,sb,su,t,height=132,ability=(20.6<t<21.78),hand_target=s_target,far_hand_target=s_far,foot_targets=sonic_feet)
  d=ImageDraw.Draw(im)
  if 32.2<t<33.6:
   pet=(914-22,FLOOR-59+2*math.sin(t*4));hs=hero_contact(hs,pet)
  hand=draw_hero(d,hs,False)
  if t>=25.2:
   # Ground depth is indicated by a small foreground offset, so the freed kitten
   # can pass safely in front of Sonic rather than disappearing through his body.
   fy=FLOOR+8 if 25.2<t<30.6 else FLOOR+3
   d.ellipse((fx-16,fy-1,fx+16,fy+4),fill='#31464b')
   kitten(d,fx,fy,t,face=-1 if 30.6<t<32.4 else 1,walking=walking)

  if 11.83<t<12.05:
   sparks(d,lx,ly,ease(t,11.83,12.05),'#edbe86')
  if 14.6<t<16.55:
   target=(lx,ly);hx,hy=pa_anchors['head'];src=(hx+pf*8,hy+6)
   rr=random.Random(int(t*12));pts=[src]
   for j in range(1,6):pts.append((lerp(src[0],target[0],j/6),lerp(src[1],target[1],j/6)+rr.randint(-13,13)))
   pts.append(target);d.line(pts,fill='#ffe775',width=6);d.line(pts,fill='#fff4ac',width=2)
   if 16.1<t<16.55:
    sparks(d,*target,ease(t,16.1,16.55),'#ffe5a2')
    glow(im,*target,(255,227,147),64,95)
  if 7.7<t<16.2:
   # darkening is subtle; no strobe, preserve face visibility.
   shade=Image.new('RGBA',im.size,(11,20,37,round(27*ease(t,7.7,8.6)+62*ease(t,11.8,12.05))))
   im.alpha_composite(shade)
  # Shot camera centre is fixed enough to read cause/effect before cutting.
  cw,ch=round(W/zoom),round(H/zoom);l=round(clip(camx-cw/2,0,WW-cw));top=round(clip(camy-ch*.52,0,HH-ch))
  return im.crop((l,top,l+cw,top+ch)).convert('RGB').resize((W,H),Image.Resampling.NEAREST)
 def plan(self):
  # Sound events start at visible contact, footfalls follow actual travelling gait.
  cues=[(0.70,'motorcycle_pass',0),(2.75,'bike_brake',0),(3.4,'motorcycle_stop',-2),(4.2,'landing',-3),(1.73,'landing',-2),(5.15,'cloth',0),(5.6,'step_stone',0),(6.1,'step_stone',-1),(6.5,'step_stone',0),(7.0,'step_stone',0),(7.9,'branch_snap',-4),(11.8,'headlamp_switch',-2),(13.8,'step_stone',-2),(14.6,'electric_spark',0),(16.18,'headlamp_switch',0),(17.6,'kitten_meow',1),(19.6,'step_stone',-1),(20.3,'step_stone',0),(21.78,'landing',-2),(22.33,'wood_shift',0),(23.4,'wood_shift',-1),(27.35,'wood_shift',-1),(29.6,'landing',0),(25.5,'kitten_meow',-1),(26.2,'step_gravel',-2),(26.8,'step_gravel',-1),(27.6,'step_gravel',0),(28.4,'step_gravel',0),(29.1,'step_gravel',0),(31.2,'step_gravel',-1),(32.0,'step_gravel',-1),(33.3,'cloth',-1),(32.4,'kitten_meow',0),(33.0,'cloth',-3),(35.4,'step_gravel',2),(36.0,'step_gravel',2),(36.6,'step_gravel',1),(37.2,'step_gravel',1)]
  dynamic=footfall_cues();cues=[c for c in cues if not c[1].startswith('step_') or 27.1<=c[0]<=29.6]
  cues=[(*c,0) for c in cues]+dynamic; cues.sort(key=lambda c:c[0])
  return {'title':'The Forest Shadow','genre':'horror + friendship','duration_seconds':DUR,'fps':FPS,'width':W,'height':H,
   'sound_cues':[dict(time=a,name=b,gain=c,pan=pan,**({'duration':1.15} if b=='motorcycle_start' else {'duration':1.6} if b=='motorcycle_rev' else {})) for a,b,c,pan in cues],
   'ambience':[{'start':0,'end':7.7,'name':'forest_night','level_db':-38},{'start':7.7,'end':17.1,'name':'forest_night','level_db':-42},{'start':17.1,'end':34.8,'name':'forest_night','level_db':-39},{'start':34.8,'end':38,'name':'forest_night','level_db':-38}],
   'music_envelope':[{'time':t,'gain_db':v} for t,v in [(0,-26),(2.5,-28),(4,-33),(8,-30),(12,-29),(15,-36),(17,-38),(21,-32),(25,-32),(28,-25),(30.2,-31),(33.5,-32),(34,-27),(37,-32),(38,-50)]],
   'shots':[{'start':s[0],'end':s[1],'scene':s[-1]} for s in SHOTS]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--plan',action='store_true');a=p.parse_args();a.output.parent.mkdir(parents=True,exist_ok=True);f=Mystery()
 if a.plan:a.output.write_text(json.dumps(f.plan(),indent=2));return
 if a.preview:
  times=[.25,2.9,5.8,8.6,9.8,12.2,13.8,15.6,17.4,19,22.2,23.7,25.6,27.5,29.6,31.7,34.1,36.6]
  sheet=Image.new('RGB',(200*6,354*3))
  for j,t in enumerate(times):sheet.paste(f.render(round(t*30)).resize((200,354)),(j%6*200,j//6*354))
  sheet.save(a.output,quality=91);return
 r=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)],stdin=subprocess.PIPE)
 for i in range(FPS*DUR):r.stdin.write(f.render(i).tobytes())
 r.stdin.close()
 if r.wait():raise RuntimeError('render failed')
if __name__=='__main__':main()
