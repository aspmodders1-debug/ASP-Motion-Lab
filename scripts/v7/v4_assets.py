"""Original block-world visual asset library. No game textures or character designs copied."""
import math,random
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFilter
W,H,G=720,1280,800
T=48
WORLDS=[
 ('Verdant Ridge',(116,181,193),(100,145,121),(113,83,60),(139,180,83),'forest'),
 ('Amber Dunes',(230,174,119),(185,137,93),(139,94,64),(210,164,91),'desert'),
 ('Frost Harbor',(163,201,219),(113,152,178),(89,107,132),(214,232,230),'snow'),
 ('Reef Circuit',(75,162,181),(55,119,139),(66,90,108),(74,179,163),'reef'),
 ('Crystal Vault',(35,47,65),(62,69,91),(63,70,89),(83,157,173),'chamber'),
 ('Jungle Ruins',(115,170,146),(53,112,91),(90,91,72),(112,174,92),'jungle'),
 ('Ember Forge',(93,49,55),(106,68,70),(98,62,66),(231,144,76),'forge'),
 ('Moon Docks',(44,53,87),(72,83,110),(81,89,114),(115,182,184),'moon'),
 ('Mushroom Hollow',(170,151,190),(111,95,140),(102,83,109),(195,151,177),'mushroom'),
 ('Copper Port',(120,171,183),(104,134,141),(117,84,69),(192,143,83),'port'),
 ('Sunset Mesa',(222,151,105),(161,111,93),(135,83,63),(205,144,94),'desert'),
 ('Clockwork Mines',(43,60,68),(61,78,86),(73,82,86),(169,136,79),'chamber'),
 ('Sky Orchard',(142,198,220),(115,159,178),(100,117,117),(164,208,131),'sky'),
 ('Lantern Marsh',(91,145,143),(62,108,100),(77,86,74),(155,186,95),'marsh'),
 ('Twilight Citadel',(89,96,148),(89,108,141),(81,79,110),(182,162,139),'chamber'),
]
def tint(c,s):return tuple(max(0,min(255,round(v*s))) for v in c)
def blend(a,b,u):return tuple(round(x+(y-x)*u) for x,y in zip(a,b))
@lru_cache(maxsize=512)
def tile(c,seed,kind='stone',size=48):
 r=random.Random(seed);im=Image.new('RGB',(16,16),c);d=ImageDraw.Draw(im)
 for y in range(16):
  for x in range(16):d.point((x,y),fill=tint(c,r.uniform(.85,1.15)*(.95 if (x//4+y//4)%2 else 1)))
 if kind=='metal':
  for x in range(-14,16,7):d.line((x,15,x+15,0),fill=tint(c,1.19),width=2)
 elif kind=='wood':
  for y in (4,9,13):d.line((1,y,14,y),fill=tint(c,.67))
 else:
  for k in range(4):
   x=r.randrange(2,12);y=r.randrange(2,13);d.line((x,y,x+r.randrange(1,4),y),fill=tint(c,.69))
 d.line((0,0,15,0),fill=tint(c,1.3));d.line((0,0,0,15),fill=tint(c,1.18))
 d.line((0,15,15,15),fill=tint(c,.57));d.line((15,0,15,15),fill=tint(c,.66))
 return im.resize((size,size),Image.Resampling.NEAREST)
def cube(d,x,y,s,c,depth=0):
 d.rectangle((x,y,x+s,y+s),fill=c,outline=tint(c,.58),width=2)
 d.line((x+2,y+2,x+s-2,y+2),fill=tint(c,1.32),width=3)
 d.line((x+2,y+2,x+2,y+s-2),fill=tint(c,1.15),width=2)
 if depth:
  d.polygon([(x,y),(x+depth,y-depth),(x+s+depth,y-depth),(x+s,y)],fill=tint(c,1.3),outline=tint(c,.72))
  d.polygon([(x+s,y),(x+s+depth,y-depth),(x+s+depth,y+s-depth),(x+s,y+s)],fill=tint(c,.72),outline=tint(c,.62))
def platform(im,x,y,width,earth,top):
 d=ImageDraw.Draw(im)
 for yy in range(y,min(y+145,H),T):
  for xx in range(x,x+width,T):
   im.paste(tile(earth,(xx+yy)//11%16,'stone'),(xx,yy))
 d.rectangle((x,y,x+width,y+6),fill=top)
 d.line((x,y+10,x+width,y+10),fill=tint(top,.65),width=3)
def bg_world(seed,profile,architecture=False,gaps=()):
 name,sky,far,earth,top,kind=WORLDS[profile%len(WORLDS)];r=random.Random(seed);im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
 for y in range(H):d.line((0,y,W,y),fill=blend(sky,far,min(.6,y/H*.55)))
 chamber=architecture or kind in ('chamber','forge','moon')
 if chamber:
  for yy in range(0,H,24):
   for xx in range(-24,W+24,48):
    im.paste(tile(earth,r.randrange(16)).resize((48,24),Image.Resampling.NEAREST),(xx+(24 if (yy//24)%2 else 0),yy))
  for cx in (120,360,600):
   for yy in (90,490,910):
    d.rectangle((cx-76,yy+35,cx+76,yy+315),fill=tint(sky,.58))
    d.polygon([(cx-76,yy+35),(cx-48,yy),(cx+48,yy),(cx+76,yy+35)],fill=tint(sky,.58))
    for j in range(7):
     im.paste(tile(tint(earth,1.25),j, size=36),(cx-104,yy+36+j*37));im.paste(tile(tint(earth,1.25),j+5,size=36),(cx+68,yy+36+j*37))
    for xx in (cx-72,cx-36,cx,cx+36):im.paste(tile(tint(earth,1.18),xx%15,size=36),(xx,yy))
    d.line((cx-52,yy+120,cx+52,yy+120),fill=tint(earth,1.4),width=3)
  for yy in (285,575,985):
   d.rectangle((0,yy,W,yy+8),fill=tint(earth,.52));d.line((0,yy,W,yy),fill=tint(top,.65),width=3)
   for xx in (45,650):
    d.rectangle((xx-13,yy-45,xx+13,yy-10),fill='#5a5541',outline='#c6a56e',width=2)
    d.rectangle((xx-8,yy-39,xx+8,yy-16),fill='#f5c681')
    d.line((xx,yy-38,xx,yy-16),fill='#8f6344',width=2)
  for yy in (405,1100):
   for a,b in ((0,245),(465,720)):
    for xx in range(a,b,T):im.paste(tile(tint(earth,1.15),xx%16,'metal'),(xx,yy))
    d.rectangle((a,yy,b,yy+6),fill=top)
  if kind=='forge':
   for xx in range(0,W,100):d.rectangle((xx,500,xx+9,760),fill='#be5c41')
 else:
  for xx in range(-70,W+70,110):
   yy=r.randrange(100,300,12);c=blend(sky,(240,235,208),.64)
   d.rectangle((xx,yy,xx+78,yy+16),fill=c);d.rectangle((xx+18,yy-14,xx+60,yy+3),fill=c)
  for xx in range(-50,W+90,55):
   yy=r.randrange(290,645,12);d.rectangle((xx,yy,xx+68,G),fill=blend(far,sky,.48))
   for yy2 in range(yy+4,G,52):
    d.rectangle((xx+4,yy2,xx+64,yy2+3),fill=blend(far,sky,.53))
  for xx in range(-40,W+80,70):
   yy=r.randrange(440,690,14);d.rectangle((xx,yy,xx+95,G),fill=blend(far,earth,.14))
  for cx in range(32,W+60,134):
   if any(a-50<cx<b+50 for a,b in gaps):continue
   h=r.randrange(148,263,12)
   if kind in ('forest','jungle','sky','marsh','snow','mushroom'):
    for y in range(G-h,G,28):im.paste(tile(tint(earth,.85),r.randrange(12),'wood',28),(cx,y))
    leaf=top
    for j in range(5):
     for k in range(5):
      if (j-2)**2+(k-2)**2>7:continue
      x=cx-48+j*26;y=G-h-58+k*26;im.paste(tile(tint(leaf,r.uniform(.77,1.13)),r.randrange(12),size=26),(x,y))
    if kind=='snow':d.rectangle((cx-41,G-h-58,cx+80,G-h-48),fill='#e8f6ed')
   elif kind in ('desert','reef','port'):
    for k in range(4):cube(d,cx+k*4,G-(k+1)*25,25,tint(top,.8+k*.08),5)
  if kind=='reef':
   for i in range(30):
    xx=r.randrange(W);yy=r.randrange(100,G);d.ellipse((xx,yy,xx+6,yy+6),outline=tint(sky,1.34))
 # textured floor from top to bottom; actual gaps remain open.
 intervals=[];last=0
 for a,b in gaps:intervals.append((last,a));last=b
 intervals.append((last,W))
 for a,b in intervals:
  for yy in range(G,H,T):
   for xx in range(a,b,T):
    piece=tile(earth,(xx+yy)//13%16).crop((0,0,min(T,b-xx),T))
    im.paste(piece,(xx,yy))
   if yy==G:
    d.rectangle((a,G,b,G+7),fill=top)
    for xx in range(a,b,12):d.rectangle((xx,G+7,min(xx+8,b),G+r.randrange(8,20)),fill=tint(top,.68+r.random()*.2))
 # Layered geological cross section and original ore seams, visible below paths.
 for a,b in intervals:
  if b-a<45:continue
  for yy in (G+105,G+246,G+382):
   for xx in range(a+10,b-20,94):
    if r.random()<.72:
     c=tint(earth,r.uniform(.60,.85));wide=min(62,b-xx-2)
     d.rectangle((xx,yy,xx+wide,min(H-1,yy+29)),fill=c)
     d.line((xx+2,yy+2,xx+wide-2,yy+2),fill=tint(c,1.23),width=2)
     if r.random()<.4:
      for z in range(3):
       ox=xx+5+z*12;oy=yy+6+(z%2)*8
       d.rectangle((ox,oy,ox+9,oy+8),fill=tint(top,r.uniform(.72,1.22)))
  for xx in range(a+9,b-12,36):
   if r.random()<.5:
    h=r.randrange(9,28);d.line((xx,G,xx-4,G-h),fill=tint(top,.9),width=4);d.line((xx,G,xx+9,G-h+5),fill=tint(top,1.15),width=3)
 for a,b in gaps:d.rectangle((a,G,b,H),fill=tint(sky,.4))
 return im
def gem(d,x,y,r=18,color=(91,223,219)):
 p=[(x-r*.75,y-r*.6),(x,y-r),(x+r*.75,y-r*.6),(x+r,y),(x,y+r),(x-r,y)]
 d.polygon(p,fill=color,outline='#dbeedc',width=2);d.polygon([(x,y-r),(x+r*.75,y-r*.6),(x+r,y),(x,y+r)],fill=tint(color,.63));d.line((x-r*.75,y-r*.6,x,y-r),fill='#f5fff0',width=2)
def chest(d,x,y,opened=False,scale=1):
 s=scale;w=74*s;h=45*s;left=x-w/2;top=y-h
 d.rectangle((left,top,left+w,y),fill='#9b6950',outline='#e6bc81',width=3)
 for i in range(3):d.line((left+4,top+12+i*12*s,left+w-4,top+12+i*12*s),fill='#6d4d40',width=2)
 if opened:d.polygon([(left,top),(left+w,top),(left+w-8*s,top-28*s),(left-3*s,top-20*s)],fill='#b88b59',outline='#f2c788',width=3)
 else:d.rectangle((left,top-8*s,left+w,top+7*s),fill='#b88b59',outline='#ead099',width=2)
 d.rectangle((x-8*s,top+8*s,x+8*s,top+23*s),fill='#e9cf94',outline='#6c5c49',width=2)
def tool(d,x,y,t,color,kind='pick',angle=0):
 ca,sa=math.cos(angle),math.sin(angle)
 def tr(u,v):return x+u*ca-v*sa,y+u*sa+v*ca
 d.line((tr(0,0),tr(0,-47)),fill='#d0a06c',width=7)
 if kind=='pick':d.line((tr(-22,-43),tr(-14,-52),tr(0,-56),tr(16,-51),tr(24,-42)),fill=color,width=9,joint='curve')
 elif kind=='hammer':d.polygon([tr(-21,-54),tr(19,-54),tr(19,-39),tr(-21,-39)],fill=color,outline='#d7e2db')
 else:d.polygon([tr(-5,-42),tr(0,-63),tr(7,-42),tr(6,-13),tr(-6,-13)],fill=color,outline='#dcf2d9')
def bench(d,x,y):
 chest(d,x,y,False,1.1);d.rectangle((x-42,y-53,x+42,y-42),fill='#c6a06d',outline='#ecd7a3',width=2)
 for k in range(4):d.line((x-38+k*22,y-51,x-38+k*22,y-44),fill='#695143',width=2)
def portal(d,x,y,t,openq=True):
 d.rounded_rectangle((x-60,y-180,x+60,y),radius=8,fill='#394558',outline='#9aa8bc',width=5)
 for yy in range(y-175,y,26):
  cube(d,x-57,yy,23,(76,91,102),4);cube(d,x+34,yy,23,(76,91,102),4)
 d.rectangle((x-30,y-147,x+30,y-9),fill='#263b48' if not openq else '#805c9d')
 if openq:
  for i in range(16):
   yy=y-143+((i*11+t*55)%131);xx=x+math.sin(i*2.1+t*5)*23
   d.rectangle((xx-3,yy,xx+3,yy+5),fill='#c0a4ef')
def lamp(d,x,y,t):
 d.rectangle((x-13,y-35,x+13,y-4),fill='#6b5545',outline='#e5d3ad',width=2)
 d.rectangle((x-8,y-29,x+8,y-9),fill='#ffd77f')
 d.line((x,y-29,x,y-9),fill='#a77b4d',width=2)
def creature(d,x,y,t,kind=0,scale=1,face=1,awake=True):
 """Original 10 silhouette families: animal, machine, flying & mineral creatures."""
 s=scale;pal=[(191,127,74),(142,183,182),(169,122,157),(111,157,132),(181,145,82),(130,123,176),(94,156,172),(184,170,135),(166,113,108),(117,158,104)]
 c=pal[kind%len(pal)];bob=(2*math.sin(t*4) if awake else 0)*s
 def bx(dx,dy,w,h,col,depth=3):
  xx=x+dx*s;yy=y+dy*s+bob;ww=w*s;hh=h*s
  d.rectangle((xx,yy,xx+ww,yy+hh),fill=col,outline=tint(col,.55),width=max(1,round(s*2)))
  d.line((xx+2*s,yy+2*s,xx+ww-2*s,yy+2*s),fill=tint(col,1.25),width=max(1,round(s*2)))
  if depth:
   z=depth*s;d.polygon([(xx,yy),(xx+z,yy-z),(xx+ww+z,yy-z),(xx+ww,yy)],fill=tint(col,1.20))
 def eye(dx,dy):
  bx(dx,dy,8,8,(234,237,211),0);bx(dx+2,dy+1,4,5,(30,54,63),0)
 k=kind%10
 if k in (0,1,4,7): # copper foxlet, mist calf, honey beetle, cloud sheep
  bodycol=c;bx(-31,-43,62,33,bodycol,6);hx=26*face
  bx(hx-18,-59,36,29,tint(c,1.08),5);eye(hx-5+face*5,-50)
  if k==0:
   bx(hx-16,-71,10,14,tint(c,.8));bx(hx+6,-71,10,14,tint(c,.8))
   bx(-45*face-8,-42,18,14,tint(c,1.15),4);bx(-55*face-8,-45,15,13,(237,202,155),3)
  elif k==1:
   bx(hx-16,-66,12,8,(218,218,185),2);bx(hx+4,-66,12,8,(218,218,185),2);bx(hx-8,-37,26,9,(185,157,132))
  elif k==4:
   for dx in (-20,1,22):bx(dx,-43,6,33,tint(c,.62),0)
   for dx in (-25,8):bx(dx,-62-int(7*abs(math.sin(t*12))),23,11,(212,231,206),1)
  else:
   for dx in (-28,-9,10):bx(dx,-50,23,22,tint(c,1.23),4)
  for dx in (-23,-7,12,25):
   dy=int(3*math.sin(t*7+dx)) if awake else 0;bx(dx,-12-dy,11,12+dy,tint(c,.65),1)
 elif k in (2,5,6): # petal bird, sky wyrm, crystal bat
  bx(-22,-35,44,26,c,4);bx(-13,-52,29,22,tint(c,1.12),3);eye(-5,-46)
  lift=math.sin(t*12)*21 if awake else 0
  for f in (-1,1):
   d.polygon([(x,y-30*s+bob),(x+f*58*s,y-(42+lift)*s+bob),(x+f*31*s,y-10*s+bob)],fill=tint(c,.85),outline=tint(c,.55),width=2)
  if k==5:
   for i in range(5):bx(-30-i*12*face,-25+i*2,13,11,tint(c,.9-i*.08),2)
 elif k in (3,8): # moss golem and sentry
  bx(-22,-64,44,49,c,6);bx(-19,-92,38,31,tint(c,1.12),3);eye(-11,-83);eye(4,-83)
  for f in (-1,1):
   bx(f*26-7,-60,15,40,tint(c,.8),3);bx(f*15-8,-15,16,15,tint(c,.7))
  if k==8:bx(-4,-71,8,9,(237,154,101),0)
 else: # gem crab
  bx(-28,-29,56,26,c,6);eye(-10,-26);eye(6,-26)
  for f in (-1,1):
   for j in range(3):d.line((x+f*20*s,y-13*s,x+f*(36+j*7)*s,y-(j%2)*5*s),fill=tint(c,.75),width=5)
   bx(f*45-8,-34,18,19,tint(c,1.15),2)

