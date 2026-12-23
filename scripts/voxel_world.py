"""Original voxel-inspired scenery using reproducible procedural pixel textures, no external assets."""
from PIL import Image, ImageDraw, ImageColor
import random, math
from functools import lru_cache
W,H,G=360,640,485
PROFILES=[
 ('green valley','#8ac2ce','#648a60','#74564b','#abcf6c','#4c744f','trees'),
 ('sandstone desert','#eaba88','#b08b62','#b67855','#ead094','#9f7852','desert'),
 ('snow village','#c1d9ee','#86a8bd','#6a778f','#f0f7f9','#91bbcb','snow'),
 ('coral ruins','#72b9cc','#488a9b','#667181','#76d3bb','#5b93a4','coral'),
 ('crystal cavern','#34496a','#685e83','#5d5274','#aa93ee','#405473','cave'),
 ('jungle temple','#8cbb9c','#527b59','#796a4c','#acd785','#557757','jungle'),
 ('volcanic forge','#754c65','#824c51','#644a57','#f8aa76','#9c5c55','lava'),
 ('moon colony','#33436c','#566183','#656980','#9cdfcf','#3e5171','moon'),
 ('mushroom woods','#c8a6d4','#775b8a','#775976','#e2a7b8','#6c5d87','mushroom'),
 ('harbor town','#9cc8d4','#75929d','#8a7263','#dabe83','#527c9c','town'),
 ('amber mesa','#e7ac83','#ab7657','#9f6253','#e5b971','#bd8968','mesa'),
 ('clockwork mine','#4d6175','#5d7580','#776c68','#d2b477','#43566d','mine'),
 ('sky orchard','#a1cce4','#84a9a4','#7d8b78','#bddc92','#86b3c4','sky'),
 ('marsh lanterns','#85a8a3','#526f64','#6f6552','#d4cd83','#537d70','marsh'),
 ('twilight citadel','#676893','#777b9f','#6e6886','#edb9a7','#5a668b','castle')
]
def rgb(c):return ImageColor.getrgb(c)
def mix(a,b,u):return tuple(round(x+(y-x)*u) for x,y in zip(a,b))
def tint(c,f):return tuple(min(255,max(0,int(x*f))) for x in c)
def cube(d,x,y,s,c,highlight=None):
    d.rectangle((x,y,x+s-1,y+s-1),fill=c)
    d.line((x,y,x+s-1,y),fill=highlight or tint(c,1.35),width=2)
    d.line((x,y,x,y+s-1),fill=tint(c,1.22))
    d.line((x+s-1,y,x+s-1,y+s-1),fill=tint(c,.69),width=2)
    d.line((x,y+s-1,x+s-1,y+s-1),fill=tint(c,.72))
@lru_cache(maxsize=512)
def tile(color,variant,s=18):
    rng=random.Random(variant); base=rgb(color) if isinstance(color,str) else color
    im=Image.new('RGB',(s,s),base);d=ImageDraw.Draw(im)
    for yy in range(0,s,3):
        for xx in range(0,s,3):
            shade=tint(base,rng.choice([.75,.84,.91,.98,1.04,1.1,1.2]));d.rectangle((xx,yy,min(s-1,xx+2),min(s-1,yy+2)),fill=shade)
    d.line((0,0,s-1,0),fill=tint(base,1.18));d.line((0,s-1,s-1,s-1),fill=tint(base,.67));d.line((s-1,0,s-1,s-1),fill=tint(base,.82))
    return im
def ground(im,rng,start,end,y,earth,grass,tile_size=18):
    d=ImageDraw.Draw(im)
    for x in range(start,end,tile_size):
        for yy in range(y,H,tile_size):im.paste(tile(earth,rng.randrange(24),tile_size),(x,yy))
        d.rectangle((x,y,min(end-1,x+tile_size-1),y+5),fill=grass)
        for xx in range(x,min(x+tile_size,end),3):
            d.rectangle((xx,y+4,xx+2,y+rng.randrange(5,10)),fill=tint(rgb(grass),rng.choice([.62,.8,.92,1.07])))
        if rng.random()<.30:
            d.rectangle((x+3,y-5,x+5,y),fill=tint(rgb(grass),.90));d.rectangle((x+6,y-9,x+8,y),fill=tint(rgb(grass),1.12))
def build_world(seed,profile_idx,width=360,gaps=()):
    name,sky,far,earth,grass,near,kind=PROFILES[profile_idx%len(PROFILES)]
    rng=random.Random(seed+profile_idx*991); bg=Image.new('RGB',(max(width,600),H));d=ImageDraw.Draw(bg);S=rgb(sky);F=rgb(far)
    for y in range(H):d.line((0,y,bg.width,y),fill=mix(S,F,min(.45,y/H*.38)))
    # quiet stepped clouds and distant layered terrain: game art, not copied textures
    if kind not in ('cave','mine','lava','moon'):
        d.ellipse((bg.width*.72,93,bg.width*.72+43,136),fill=tint(S,1.22))
        for x in range(-20,bg.width,85):
            yy=rng.randrange(85,190,8); col=mix(S,(245,239,214),.58)
            for bx,by,s in [(0,8,42),(10,0,33),(30,8,29),(13,14,35)]:d.rectangle((x+bx,yy+by,x+bx+s,yy+by+7),fill=col)
    else:
        for _ in range(bg.width//4):
            x=rng.randrange(bg.width);y=rng.randrange(58,330);d.rectangle((x,y,x+1+(rng.randrange(6)==0),y+1),fill=tint(S,1.7))
    for x in range(-30,bg.width+45,28):
        y=rng.randrange(234,362,7);d.rectangle((x,y,x+35,G),fill=mix(F,S,.38))
        d.rectangle((x,y,x+35,y+3),fill=mix(F,S,.51))
    for x in range(-20,bg.width+30,42):
        y=rng.randrange(310,402,6);d.rectangle((x,y,x+46,G),fill=mix(F,rgb(near),.28))
        d.rectangle((x,y,x+46,y+3),fill=tint(mix(F,rgb(near),.28),1.24))
    fore=Image.new('RGBA',(width,H),(0,0,0,0));d=ImageDraw.Draw(fore)
    def safe(x):return all(not(a-40<x<b+40) for a,b in gaps)
    blocksize=10
    # Each world type has original, semantically distinct scenic props.
    for x in range(18,width+40,71):
        x+=rng.randrange(-12,13)
        if not safe(x):continue
        if kind in ('trees','jungle','snow','sky','marsh'):
            h=rng.randrange(56,101,9);tr=rgb(earth);leaf=rgb(grass)
            for y in range(G-h,G,9):cube(d,x,y,9,tr)
            if kind=='snow':
                for k in range(5):
                    size= max(10,42-k*7);y=G-h+19-k*10
                    d.rectangle((x-size//2,y,x+9+size//2,y+11),fill=tint(rgb(near),.7+k*.06))
                    d.rectangle((x-size//2,y,x+9+size//2,y+2),fill='#edf5fa')
            else:
                top=G-h-38
                for j in range(5):
                    for k in range(5):
                        if (j-2)**2+(k-2)**2>7 or rng.random()<.08:continue
                        cube(d,x+(j-2)*blocksize,top+k*blocksize,blocksize,tint(leaf,rng.uniform(.7,1.15)))
                if kind=='jungle':
                    for j in range(0,50,7):d.rectangle((x-21,G-h+j,x-19,G-h+j+5),fill=tint(leaf,.72))
                if kind=='marsh':
                    d.rectangle((x+25,G-57,x+28,G),fill=tr);d.rectangle((x+19,G-62,x+34,G-48),fill='#e5c47a')
        elif kind in ('desert','mesa'):
            c=rgb(near);hh=rng.randrange(30,56,8)
            d.rectangle((x,G-hh,x+9,G),fill=c);d.rectangle((x-8,G-hh+12,x+9,G-hh+20),fill=tint(c,.93));d.rectangle((x-8,G-hh+4,x-1,G-hh+20),fill=tint(c,1.2))
            if kind=='mesa':
                for i in range(4):d.rectangle((x+23-i*6,G-14-i*9,x+38+i*6,G-5-i*9),fill=tint(rgb(earth),1+i*.07))
        elif kind in ('cave','lava','moon','mine'):
            c=rgb(grass);hh=rng.randrange(22,53,5)
            for j in range(3):
                h2=hh-rng.randrange(0,18);xx=x+j*8
                d.polygon([(xx,G),(xx,G-h2+8),(xx+4,G-h2),(xx+8,G-h2+8),(xx+8,G)],fill=tint(c,.8+j*.12))
            if kind=='mine':
                d.rectangle((x+26,G-48,x+31,G),fill=earth);d.rectangle((x+20,G-45,x+38,G-32),fill='#b99a70')
        elif kind=='mushroom':
            d.rectangle((x+4,G-39,x+10,G),fill='#c7b2ac')
            for j,k in [(0,1),(1,0),(1,1),(2,0),(2,1),(3,1)]:
                cube(d,x-9+j*9,G-58+k*9,9,tint(rgb(grass),.8+(j%3)*.12))
        elif kind=='coral':
            cc=rgb(grass)
            for j in range(4):d.rectangle((x+j*7,G-15-rng.randrange(10,35),x+j*7+4,G),fill=tint(cc,.7+j*.13))
        else:
            hh=rng.randrange(45,92,9)
            for y in range(G-hh,G,9):
                for j in range(3):cube(d,x+j*9,y,9,tint(rgb(earth),.8+j*.12))
            d.rectangle((x+10,G-hh+12,x+17,G-hh+37),fill=sky)
    # tile floor with precisely cut gaps; transparent gap bodies reveal background
    intervals=[];last=0
    for a,b in gaps:intervals.append((last,a));last=b
    intervals.append((last,width))
    for a,b in intervals:
        if b>a:ground(fore,rng,a,b,G,earth,grass)
    return name,bg,fore
def frame_world(bg,fore,cam=0):
    left=int(cam*.42);left=max(0,min(bg.width-W,left))
    im=bg.crop((left,0,left+W,H)); im.paste(fore,(-round(cam),0),fore)
    return im
