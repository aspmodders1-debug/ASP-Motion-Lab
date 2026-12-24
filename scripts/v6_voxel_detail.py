"""Original perspective-styled voxel backdrops for the continuous story renderer.
Procedural materials, depth-sorted geometry, ambient occlusion and environment-specific scenery.
No game textures, logos or assets are embedded. No network or AI calls.
"""
import math, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFilter
from v4_assets import WORLDS, tint, blend
W,H,G=1640,1280,800
def mix(a,b,f):return blend(a,b,max(0,min(1,f)))
@lru_cache(maxsize=1500)
def tex(c,seed,mat,sz):
 r=random.Random(seed);n=16;img=Image.new('RGB',(n,n),c);d=ImageDraw.Draw(img)
 for y in range(n):
  for x in range(n):d.point((x,y),fill=tint(c,r.uniform(.88,1.13)))
 for j in range(21):
  x,y=r.randrange(16),r.randrange(16);w,h=r.choice((1,2,3,4)),r.choice((1,2,3))
  sc=r.uniform(.75,1.25);d.rectangle((x,y,min(15,x+w),min(15,y+h)),fill=tint(c,sc))
 if mat=='dirt':
  for j in range(10):
   x,y=r.randrange(15),r.randrange(15);d.rectangle((x,y,x+1,y+1),fill=tint(c,r.choice((.62,1.35))))
 if mat=='stone':
  for j in range(5):
   x,y=r.randrange(1,12),r.randrange(1,13);d.line((x,y,x+r.randrange(2,5),y),fill=tint(c,.66))
 if mat=='bark':
  for x in (2,5,9,13):d.line((x,0,x+r.choice((-1,0,1)),15),fill=tint(c,.59),width=r.choice((1,2)))
 if mat=='plank':
  for y in (4,9,13):d.line((0,y,15,y),fill=tint(c,.66))
 if mat=='leaf':
  for _ in range(10):
   x,y=r.randrange(14),r.randrange(14);d.rectangle((x,y,x+1,y+1),fill=tint(c,r.choice((.61,1.4))))
 if mat=='water':
  for _ in range(7):
   x,y=r.randrange(12),r.randrange(16);d.line((x,y,x+3,y),fill=tint(c,r.choice((.78,1.22))))
 d.line((0,15,15,15),fill=tint(c,.73));d.line((15,0,15,15),fill=tint(c,.76))
 return img.resize((sz,sz),Image.Resampling.NEAREST)
def affine_face(im,texture,quad):
 # quadrilateral is an affine parallelogram, corners TL, TR, BR, BL.
 (x0,y0),(x1,y1),(x2,y2),(x3,y3)=quad
 a,b=(x1-x0),(x3-x0);c,e=(y1-y0),(y3-y0)
 det=a*e-b*c
 if abs(det)<1:return
 L,T,R,B=math.floor(min(x for x,y in quad)),math.floor(min(y for x,y in quad)),math.ceil(max(x for x,y in quad))+1,math.ceil(max(y for x,y in quad))+1
 n=texture.width
 ax,bx=n*e/det,-n*b/det;ay,by=-n*c/det,n*a/det
 tm=(ax,bx,ax*(L-x0)+bx*(T-y0),ay,by,ay*(L-x0)+by*(T-y0))
 out=texture.convert('RGBA').transform((R-L,B-T),Image.Transform.AFFINE,tm,resample=Image.Resampling.NEAREST,fillcolor=(0,0,0,0))
 im.paste(out,(L,T),out)
def block(im,x,y,s,c,seed,material='stone',depth=None,top=None):
 # x,y = upper-left front face. Top face recedes up/right.
 dep=depth if depth is not None else max(3,int(s*.38))
 dy=max(2,int(dep*.63))
 tf=tex(tint(c,.96),seed,material,s);im.paste(tf,(int(x),int(y)))
 topc=top or tint(c,1.23)
 affine_face(im,tex(topc,(seed+5)%37,material,s),[(x,y),(x+s,y),(x+s+dep,y-dy),(x+dep,y-dy)])
 affine_face(im,tex(tint(c,.66),(seed+7)%37,material,s),[(x+s,y),(x+s+dep,y-dy),(x+s+dep,y+s-dy),(x+s,y+s)])
def soft_shadow(im,x,y,w,h,opacity=55):
 # Alpha composited local patch; baked into static backdrop.
 mask=Image.new('RGBA',(w+16,h+16),(0,0,0,0))
 d=ImageDraw.Draw(mask);d.ellipse((8,6,w+7,h+7),fill=(14,32,27,opacity))
 mask=mask.filter(ImageFilter.GaussianBlur(5));im.paste(mask,(int(x-w/2-8),int(y-h/2-8)),mask)
def plant(im,x,y,col,r,kind):
 d=ImageDraw.Draw(im)
 if kind in ('snow','desert','moon','chamber'):
  if kind=='desert':
   for i in range(3):block(im,x-5+i*2,y-9-i*8,8,tint(col, .7+i*.07),r.randrange(37),'leaf',3)
  else:
   block(im,x,y-8,8,tint(col,.65),r.randrange(37),'stone',3)
  return
 for i in range(r.randrange(2,5)):
  dx=r.randrange(-9,10);h=r.randrange(9,26)
  d.polygon([(x+dx,y),(x+dx-3,y-h),(x+dx+3,y-h+5),(x+dx+5,y)],fill=tint(col,r.uniform(.76,1.26)))
 if r.random()<.36:
  cc=r.choice(((244,182,89),(240,132,119),(232,230,174),(172,142,211)))
  d.rectangle((x-1,y-21,x+2,y-8),fill=tint(col,.7))
  for dx,dy in [(-4,0),(4,0),(0,-4),(0,4)]:d.rectangle((x+dx-3,y-25+dy-3,x+dx+3,y-25+dy+3),fill=cc)
  d.rectangle((x-2,y-27,x+2,y-22),fill=(237,207,94))
def tree(im,x,y,s,c,wood,r,kind):
 # Ground at y; canopy is many overlapping textured voxel blocks, darker behind.
 soft_shadow(im,x+12,y+2,int(s*4.7),int(s*.55),50)
 height=r.randint(5,8)
 for i in range(height):
  block(im,x,y-(i+1)*s,s,wood,r.randrange(37),'bark',int(s*.28))
 if kind=='snow':
  for tier in range(4):
   size=3-min(2,tier//2)
   yy=y-(height-2+tier)*s
   for i in range(-size,size+1):
    if abs(i)==size and tier>2:continue
    block(im,x+i*s,yy,s,tint(c,.80+r.random()*.20),r.randrange(37),'leaf',s//3,top=(216,235,234))
 elif kind=='mushroom':
  cap=(185,106,132)
  for j in range(2):
   for i in range(-2,3):
    block(im,x+i*s,y-height*s-j*s,s,tint(cap,.82+r.random()*.33),r.randrange(37),'leaf',s//3,top=(225,165,175))
  d=ImageDraw.Draw(im)
  for i in range(-2,3):
   if r.random()<.8:d.rectangle((x+i*s+4,y-height*s+4,x+i*s+10,y-height*s+11),fill=(241,221,182))
 else:
  coords=[]
  for row in range(4):
   for i in range(-2,3):
    if row in (0,3) and abs(i)==2:continue
    if r.random()<.1:continue
    coords.append((i,row))
  for i,row in sorted(coords,key=lambda p:(-p[1],p[0])):
   xx=x+i*s;yy=y-height*s+(row-2)*s
   block(im,xx,yy,s,tint(c,r.uniform(.69,1.10)),r.randrange(37),'leaf',s//3)
  if kind=='jungle':
   d=ImageDraw.Draw(im)
   for i in (-2,2):
    xx=x+i*s+s//2;ll=r.randint(2,4)
    d.line((xx,y-height*s+2*s,xx,y-height*s+(2+ll)*s),fill=tint(c,.57),width=4)
def draw_world(seed,profile):
 name,sky,far,earth,top,kind=WORLDS[profile];r=random.Random(seed)
 cave=kind in ('chamber','forge','moon')
 im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
 for y in range(H):
  d.line((0,y,W,y),fill=mix(tint(sky,.79),mix(sky,(249,225,175),.24),min(1,y/730)))
 # Sky: luminous layered clouds, blocky skyline and stepped distant ranges.
 if not cave:
  sx=r.randrange(900,1400);sy=210
  glow=Image.new('RGBA',(W,H));gd=ImageDraw.Draw(glow)
  for rad in range(200,12,-12):gd.ellipse((sx-rad,sy-rad,sx+rad,sy+rad),fill=(255,225,153,max(0,int(55*(1-rad/220)))))
  im=Image.alpha_composite(im.convert('RGBA'),glow).convert('RGB');d=ImageDraw.Draw(im)
  d.rectangle((sx-45,sy-45,sx+45,sy+45),fill=(255,238,183))
  for x in range(-80,W+180,245):
   y=r.randrange(95,345,25);c=mix(sky,(248,242,216),.6)
   for j in range(r.randrange(3,6)):
    xx=x+j*33;yy=y-r.choice((0,15,30))
    d.rectangle((xx,yy,xx+70,yy+23),fill=tint(c,.93))
    d.rectangle((xx,yy-11,xx+70,yy+2),fill=tint(c,1.07))
 else:
  for x in range(20,W,44):
   for y in range(45,575,48):
    if r.random()<.19:d.rectangle((x,y,x+4,y+3),fill=tint(far,r.uniform(1.4,2.2)))
 for layer in range(4):
  c=mix(sky,far,.44+layer*.15);base=490+layer*65;step=50-layer*5
  for x in range(-step,W+step,step):
   y=base-int((math.sin(x/(175-layer*17)+layer)*.5+.5)*(105+layer*15))-r.randrange(0,55,11)
   d.rectangle((x,y,x+step,760),fill=c)
   d.rectangle((x,y,x+step,y+4),fill=tint(c,1.12))
   if layer>=2 and r.random()<.45:
    for j in range(1,4):d.rectangle((x+4,y+j*18,x+step-5,y+j*18+3),fill=tint(c,r.uniform(.88,1.06)))
 # Distant landscape: visible textured block terraces, fog separates them from play area.
 mild=mix(earth,far,.40);grass=mix(top,far,.32)
 for layer in range(3):
  size=28+layer*12; Y=620+layer*47
  for x in range(-size,W+size,size):
   py=Y-r.randrange(0,3)*size//2-abs(round(10*math.sin(x/90+layer)))
   block(im,x,py,size,mild,r.randrange(37),'stone',size//3,grass)
   for i in range(1,3):im.paste(tex(tint(mild,.84),r.randrange(37),'stone',size),(x,py+i*size))
 # Scene-specific backdrop, terrain sits behind the action lane.
 if kind in ('forest','jungle','snow','sky','mushroom','marsh'):
  for x in range(-15,W+100,95):tree(im,x+r.randrange(-20,20),701-r.randrange(0,80),r.randrange(15,24),mix(top,far,.24),tint(earth,.91),r,kind)
  for x in range(20,W+100,245):tree(im,x+r.randrange(-40,40),752-r.randrange(10,44),r.randrange(26,34),mix(top,(68,127,61),.15),tint(earth,.89),r,kind)
 elif kind in ('desert','reef','port'):
  for x in range(20,W+100,150):
   for j in range(r.randrange(3,7)):
    sz=r.randrange(22,37);block(im,x+j*8,728-(j+1)*sz,sz,tint(mix(top,earth,.23),r.uniform(.83,1.17)),r.randrange(37),'stone',sz//3)
  if kind=='port':
   for x in range(70,W,360):
    for j in range(4):
     for k in range(3):block(im,x+k*29,680-j*29,29,mix(earth,top,.30),r.randrange(37),'plank',9)
    for k in range(5):block(im,x-25+k*29,558-abs(k-2)*9,29,tint(earth,.7),r.randrange(37),'plank',9)
 elif cave:
  for x in range(0,W,147):
   for yy in range(249,750,32):
    block(im,x,yy,30,tint(mix(earth,far,.15),r.uniform(.75,1.02)),r.randrange(37),'stone',12)
   for j in range(5):
    block(im,x+32+j*6,702-j*23,22,tint(top,.75+j*.09),r.randrange(37),'stone',8)
  # warm lantern halos against deep stone
  for x in range(65,W,280):
   y=564;glow=Image.new('RGBA',(104,104));gd=ImageDraw.Draw(glow)
   for rad in range(47,3,-4):gd.ellipse((52-rad,52-rad,52+rad,52+rad),fill=(246,190,95,int(70*(1-rad/49))))
   im.paste(glow,(x-52,y-52),glow);d=ImageDraw.Draw(im);d.rectangle((x-9,y-13,x+9,y+12),fill=(82,66,58));d.rectangle((x-5,y-9,x+5,y+8),fill=(249,214,130))
 # Stable path with full oblique top-plane (no tree occludes hero).
 d=ImageDraw.Draw(im)
 surface=mix(top,earth,.28 if kind not in ('chamber','moon','forge') else .53)
 for y in range(735,G,21):
  for x in range(-44,W+44,44):
   xx=x+(G-y)//2
   affine_face(im,tex(tint(surface,r.uniform(.91,1.11)),r.randrange(37),'dirt' if not cave else 'stone',44),[(xx,y),(xx+44,y),(xx+27,y+21),(xx-17,y+21)])
 # grass/stone front edge and detailed stratified block cross section.
 layer_cols=(earth,mix(earth,far,.22),mix(earth,(65,72,79),.36),mix(earth,(40,53,64),.49))
 for y in range(G,H,44):
  c=layer_cols[min(3,(y-G)//119)]
  for x in range(0,W,44):
   im.paste(tex(tint(c,r.uniform(.81,1.18)),r.randrange(37),'dirt' if y<G+92 else 'stone',44),(x,y))
   if y==G:
    # irregular grassy cap rather than flat line
    td=ImageDraw.Draw(im);td.rectangle((x,y,x+43,y+4),fill=tint(top,1.10))
    for xx in range(x,x+44,4):td.rectangle((xx,y+4,xx+3,y+r.randrange(8,19)),fill=tint(top,r.uniform(.73,1.04)))
   elif y>G+72 and r.random()<.18:
    td=ImageDraw.Draw(im);ore=mix(top,(229,201,115),.32)
    for j in range(5):
     xx=x+r.randrange(4,35);yy=y+r.randrange(4,35);td.rectangle((xx,yy,xx+4,yy+4),fill=tint(ore,r.uniform(.64,1.27)))
 for x in range(0,W,26):
  if r.random()<.54:plant(im,x+r.randrange(-8,9),G-r.randrange(8,33),top,r,kind)
 return im
