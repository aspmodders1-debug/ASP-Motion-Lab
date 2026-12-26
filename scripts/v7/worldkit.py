"""Original pixel-art world kit. Geometry and textures are created from code.
Game-like 2D platformer environments, not imported Minecraft art or gameplay.
The floor is separate from the scenic layer for physically consistent actors.
"""
from pathlib import Path
from functools import lru_cache
import math,random,argparse
from PIL import Image,ImageDraw,ImageFilter
W,H,F=640,1138,812
THEMES={
 'woodland':{'sky':((48,86,113),(130,183,160)),'soil':(101,76,55),'top':(100,164,83),'far':(77,119,111),'near':(55,91,76)},
 'crystal_mine':{'sky':((27,33,61),(57,72,99)),'soil':(73,79,103),'top':(128,154,163),'far':(44,55,81),'near':(57,68,95)},
 'snow_peak':{'sky':((49,87,127),(186,217,228)),'soil':(99,126,144),'top':(229,240,237),'far':(127,170,192),'near':(81,123,155)},
 'sandstone_ruins':{'sky':((91,101,144),(231,176,111)),'soil':(169,124,80),'top':(216,177,107),'far':(156,130,111),'near':(144,104,77)},
 'lava_forge':{'sky':((52,34,48),(117,54,44)),'soil':(91,63,64),'top':(133,104,96),'far':(60,44,55),'near':(78,52,56)},
 'sky_islands':{'sky':((73,131,177),(204,229,235)),'soil':(123,103,94),'top':(124,185,107),'far':(153,189,211),'near':(106,161,183)},
 'haunted_woods':{'sky':((23,35,64),(69,87,111)),'soil':(76,78,82),'top':(105,124,104),'far':(42,54,78),'near':(47,67,78)},
 'village':{'sky':((69,121,173),(193,212,191)),'soil':(112,84,59),'top':(116,170,80),'far':(105,153,123),'near':(76,128,93)},
 'sunken_ruins':{'sky':((14,57,83),(59,116,122)),'soil':(55,95,105),'top':(104,153,146),'far':(35,79,95),'near':(40,100,111)},
}
def C(c,m):return tuple(max(0,min(255,round(v*m))) for v in c)
def mix(a,b,t):return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))
def rect(d,x,y,w,h,c,o=None,ww=1):d.rectangle((round(x),round(y),round(x+w),round(y+h)),fill=c,outline=o,width=ww)
def poly(d,pts,c,o=None,ww=1):d.polygon([(round(x),round(y)) for x,y in pts],fill=c,outline=o,width=ww)
def line(d,p,c,w=2):d.line([(round(x),round(y)) for x,y in p],fill=c,width=w,joint='curve')
def sky(im,spec):
 d=ImageDraw.Draw(im)
 a,b=spec['sky']
 for y in range(0,im.height,4):rect(d,0,y,im.width,4,mix(a,b,min(1,y/(F+50))))
def block(d,x,y,w,h,c,depth=6,seed=0,pattern=True):
 rect(d,x,y,w,h,c,C(c,.56),2)
 if depth:
  poly(d,[(x,y),(x+depth,y-depth),(x+w+depth,y-depth),(x+w,y)],C(c,1.23),C(c,.72))
  poly(d,[(x+w,y),(x+w+depth,y-depth),(x+w+depth,y+h-depth),(x+w,y+h)],C(c,.74),C(c,.53))
 if pattern and w>=18 and h>=18:
  r=random.Random(seed)
  for _ in range(max(2,int(w*h/300))):
   px=x+r.randrange(4,max(5,int(w)-5));py=y+r.randrange(4,max(5,int(h)-5))
   rect(d,px,py,min(6,x+w-px-1),min(4,y+h-py-1),C(c,r.choice((.82,.92,1.08,1.17))))
def step_ridge(d,r,base,c,amp,step=26):
 yy=base;pts=[(-20,H),(-20,base)]
 for x in range(-20,W+step,step):
  yy=max(base-amp,min(base+amp,yy+r.choice((-step,-step,0,step,step))))
  pts.extend([(x,yy),(x+step,yy)])
 pts.extend([(W+step,H)])
 poly(d,pts,c)
def cloud(d,x,y,s=1,c=(220,233,235)):
 for xx,yy,w,h in [(-48,0,98,20),(-29,-14,70,20),(-10,-27,44,21),(-60,11,114,8)]:
  rect(d,x+xx*s,y+yy*s,w*s,h*s,c)
def tree(d,x,y,s,kind,seed):
 r=random.Random(seed)
 if kind=='pine':
  trunk=(98,79,72);greens=((64,103,106),(77,131,132),(108,159,154))
  rect(d,x-8*s,y-112*s,16*s,112*s,trunk)
  for k in range(4):
   w=(42+18*k)*s;yy=y-(142-29*k)*s
   poly(d,[(x,yy-40*s),(x-w,yy+14*s),(x-w+13*s,yy+14*s),(x-w+13*s,yy+29*s),(x+w-13*s,yy+29*s),(x+w-13*s,yy+14*s),(x+w,yy+14*s)],greens[k%3])
   if seed%2==0:line(d,[(x-w+15*s,yy+12*s),(x,yy-25*s),(x+w-15*s,yy+12*s)],(210,231,222),max(1,round(5*s)))
 elif kind=='dead':
  c=(47,54,70);rect(d,x-8*s,y-150*s,16*s,150*s,c)
  for f in (-1,1):
   line(d,[(x,y-94*s),(x+f*38*s,y-135*s),(x+f*50*s,y-180*s)],c,max(2,int(9*s)))
   line(d,[(x+f*34*s,y-132*s),(x+f*62*s,y-125*s)],c,max(2,int(4*s)))
 else:
  trunk=(103,76,56);rect(d,x-12*s,y-140*s,24*s,140*s,trunk,C(trunk,.6),2)
  for k in range(4):rect(d,x-10*s+k*5*s,y-115*s,3*s,113*s,C(trunk,.78+k*.10))
  cl=(64,117,73)
  for xx,yy,w,h in [(-60,-160,120,55),(-43,-195,88,44),(-72,-133,144,38),(-31,-211,62,28)]:
   block(d,x+xx*s,y+yy*s,w*s,h*s,C(cl,r.uniform(.88,1.2)),int(6*s),seed+int(xx),True)
def crystal(d,x,y,s,color):
 for i,(dx,h) in enumerate([(0,73),(-24,45),(24,54)]):
  xx=x+dx*s;hh=h*s;w=(14 if i==0 else 11)*s
  poly(d,[(xx-w,y),(xx-w,y-hh+13*s),(xx,y-hh),(xx+w,y-hh+13*s),(xx+w,y)],color,C(color,.4),2)
  poly(d,[(xx,y-hh),(xx+w,y-hh+13*s),(xx+w,y),(xx,y)],C(color,.63));line(d,[(xx-w+3*s,y-hh+15*s),(xx-w+3*s,y-8*s)],C(color,1.34),max(1,round(s*3)))
def house(d,x,y,s,seed):
 wall=(188,160,111);roof=(121,73,63);wood=(107,79,56)
 block(d,x-61*s,y-108*s,122*s,108*s,wall,int(9*s),seed)
 poly(d,[(x-75*s,y-104*s),(x-75*s,y-121*s),(x-45*s,y-121*s),(x-45*s,y-140*s),(x-20*s,y-140*s),(x-20*s,y-158*s),(x+20*s,y-158*s),(x+20*s,y-140*s),(x+45*s,y-140*s),(x+45*s,y-121*s),(x+75*s,y-121*s),(x+75*s,y-104*s)],roof,C(roof,.56),2)
 for dx in (-53,48):rect(d,x+dx*s,y-106*s,8*s,106*s,wood)
 rect(d,x-15*s,y-50*s,30*s,50*s,wood,C(wood,.56),2)
 for dx in (-41,24):
  rect(d,x+dx*s,y-75*s,20*s,24*s,(205,195,144),wood,2);line(d,[(x+(dx+10)*s,y-75*s),(x+(dx+10)*s,y-51*s)],wood,2)
def pillar(d,x,y,s,c,broken=False):
 block(d,x-22*s,y-19*s,44*s,19*s,C(c,.85),int(5*s),3)
 count=3 if broken else 6
 for j in range(count):block(d,x-15*s,y-(j+1)*26*s-15*s,30*s,25*s,C(c,.90+j*.025),int(5*s),j+40)
 if not broken:block(d,x-23*s,y-(count+1)*26*s-12*s,46*s,20*s,C(c,1.04),int(6*s),32)
def cave_ceiling(d,r,col):
 for x in range(-35,W+10,48):
  length=r.randint(130,310)
  block(d,x,-20,48,length*.38,col,5,x,True)
  poly(d,[(x+5,length*.38),(x+22,length),(x+44,length*.38)],C(col,1.12),C(col,.76),2)
@lru_cache(maxsize=48)
def compose(theme,seed=1,phase=0):
 if theme not in THEMES:raise ValueError(theme)
 spec=THEMES[theme];r=random.Random(seed*104729+sum(map(ord,theme))+phase*211)
 im=Image.new('RGB',(W,H));sky(im,spec);d=ImageDraw.Draw(im)
 far,near=spec['far'],spec['near']
 if theme in ('woodland','village','snow_peak','sandstone_ruins','sky_islands','haunted_woods'):
  if theme=='haunted_woods':rect(d,444,152,72,72,(166,192,199));rect(d,433,164,94,48,(166,192,199))
  else:
   for x,y in [(60,175),(309,234),(550,155)]:cloud(d,x+phase*9,y,.8,C(spec['sky'][1],1.07))
  step_ridge(d,r,490,far,110,37);step_ridge(d,r,610,near,85,26)
 if theme=='woodland':
  for x,s in [(-18,.8),(118,1.4),(298,.8),(519,1.4),(660,.9)]:tree(d,x,F-10,s,'oak',r.randrange(1000))
  for i in range(17):
   x=r.randrange(640);rect(d,x,F-5,4,r.randint(2,6),(121,184,97));rect(d,x,F-18,4,12,(97,160,83))
 elif theme=='snow_peak':
  # distant stepped snow-capped mountains and a sparse foreground forest.
  for x,base in [(0,555),(264,580),(540,530)]:
   for k in range(8):
    w=260-30*k;rect(d,x-w/2,base-30*k,w,32,(160+k*6,191+k*5,205+k*4))
  for x,s in [(10,.9),(155,1.3),(445,1.25),(615,1.05)]:tree(d,x,F-8,s,'pine',r.randrange(1000))
  for x in range(12,W,95):rect(d,x,F-8,50,7,(202,223,225))
 elif theme=='sandstone_ruins':
  for x in (50,180,330,480,605):pillar(d,x,F,1.35,(174,139,98),broken=(x%3==0))
  for x in (115,405,608):
   rect(d,x-6,F-85,12,85,(93,130,89));rect(d,x+5,F-64,20,9,(104,144,97));rect(d,x+20,F-91,8,36,(104,144,97))
 elif theme=='village':
  for j,(x,s) in enumerate([(0,.75),(126,1.2),(330,1),(535,1.25),(680,.8)]):house(d,x,F-10,s,j+seed)
  for x in range(35,640,46):rect(d,x,F-35,8,35,(129,101,72));rect(d,x,F-24,46,6,(167,135,93))
 elif theme=='haunted_woods':
  for x,s in [(28,1.55),(186,1.15),(475,1.5),(650,1.6)]:tree(d,x,F-6,s,'dead',r.randrange(1000))
  for x in (75,250,395,560):
   rect(d,x-12,F-43,25,43,(80,95,106),(48,59,75),2);rect(d,x-17,F-9,36,9,(102,119,128))
  for y in (F-44,F-65,F-86):line(d,[(x,y+r.randrange(-4,5)) for x in range(0,641,24)],(74,94,113),2)
 elif theme=='sky_islands':
  for x,y,ss in [(75,335,.65),(327,450,1),(564,289,.6)]:
   cloud(d,x,y+60,ss,(174,204,219));poly(d,[(x-92*ss,y),(x+92*ss,y),(x+55*ss,y+42*ss),(x+32*ss,y+75*ss),(x-45*ss,y+55*ss)],(113,124,129))
   rect(d,x-92*ss,y-9*ss,184*ss,13*ss,(106,174,107))
  for x in (20,505):tree(d,x,F-10,.8,'oak',r.randrange(1000))
 elif theme in ('crystal_mine','lava_forge','sunken_ruins'):
  # uneven cave segments and material veins instead of repeating arches.
  cave_ceiling(d,r,near)
  for x in (42,215,415,592):
   block(d,x-45,350,70,F-350,C(far,1.08),6,x,True)
  if theme=='crystal_mine':
   for x,s in [(42,1.5),(132,.7),(388,1.15),(560,1.4)]:crystal(d,x,F-4,s,(122,151,217) if x%2==0 else (111,207,189))
   for x,y in [(80,380),(300,460),(538,325)]:crystal(d,x,y,.63,(151,117,205))
  elif theme=='lava_forge':
   for x in (62,290,527):
    rect(d,x-22,F-155,44,155,(78,68,70),(49,35,46),3);rect(d,x-14,F-125,28,52,(207,95,51),(95,48,45),2);rect(d,x-10,F-108,20,22,(249,165,64))
   for x in range(0,640,35):rect(d,x,F-18,23,12,(186,89,54))
  else:
   for x in (70,200,380,560):pillar(d,x,F,1.1,(69,136,137),broken=x%3==0)
   for x in (28,220,417,602):
    for j in range(3):line(d,[(x+j*6,F),(x+j*6-10,F-25-j*12),(x+j*6+2,F-52-j*13)],(80+j*18,151,143),5)
 # Playable surface: separately defined top y=F across all world kits.
 for y in range(F,H,40):
  for x in range(0,W,40):block(d,x,y,40,39,C(spec['soil'],r.uniform(.82,1.11)),0,r.randrange(100000))
 rect(d,0,F,W,9,spec['top']);rect(d,0,F+9,W,5,C(spec['top'],.65))
 for x in range(0,W,40):rect(d,x+3,F+3,16,4,C(spec['top'],1.20))
 if theme in ('woodland','village','sky_islands'):
  for x in range(14,W,27):rect(d,x,F+12,13,5,C(spec['top'],.86))
 if theme=='lava_forge':
  for y in range(F+82,H,62):
   for x in range(18,W,85):rect(d,x,y,34,4,(188,78,45));rect(d,x+4,y-2,13,3,(229,143,56))
 if theme=='sunken_ruins':
  for y in range(F+118,H,51):line(d,[(x,y+3*math.sin(x*.03)) for x in range(0,W+1,12)],C(spec['top'],.7),3)
 return im.convert('RGBA')
def world_frame(theme,t,seed=1,phase=0):
 im=compose(theme,seed,phase).copy();d=ImageDraw.Draw(im)
 # Dynamics are small localized environmental details, no full-screen flicker.
 r=random.Random(seed+81)
 if theme in ('snow_peak','haunted_woods','lava_forge','sunken_ruins','woodland'):
  for i in range(22):
   x=r.randrange(W);y=r.randrange(200,F-10);speed=r.uniform(8,25)
   if theme=='snow_peak':yy=200+(y-200+t*speed)%(F-214);xx=(x+8*math.sin(t+i))%W;c=(212,230,232)
   elif theme in ('lava_forge','sunken_ruins'):yy=F-5-((F-5-y+t*speed)%(F-200));xx=x+5*math.sin(t*2+i);c=(231,126,69) if theme=='lava_forge' else (113,185,194)
   else:yy=y+4*math.sin(i+t*2);xx=x+8*math.sin(i+t);c=(138,185,136) if theme=='woodland' else (114,137,162)
   rect(d,xx,yy,2,2,c)
 return im
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--preview',required=True,type=Path);a=p.parse_args()
 sheet=Image.new('RGB',(180*3,320*3));d=ImageDraw.Draw(sheet)
 for i,theme in enumerate(THEMES):
  im=world_frame(theme,2,77).convert('RGB').resize((180,320));sheet.paste(im,(i%3*180,i//3*320));d.rectangle((i%3*180,i//3*320,i%3*180+180,i//3*320+17),fill='#243340');d.text((i%3*180+4,i//3*320+2),theme,fill='white')
 sheet.save(a.preview,quality=96)
