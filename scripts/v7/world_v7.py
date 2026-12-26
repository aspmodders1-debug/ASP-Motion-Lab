"""Original 2D side-view stage library for ASP Motion Lab.

All visuals use Pillow geometry and procedurally painted textures, not stock or
game art. Exactly 640 x 1138 RGBA, the shared floor is y=812. Scenic objects
above that line are *background only*: the story renderer places interactive
objects/collision platforms itself. Dynamics are low-amplitude local accents.
"""
from __future__ import annotations
import math, random, argparse, json
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
try:
    import worldkit as _legacy
except ImportError:
    _legacy=None

W,H,F=640,1138,812
NEW_THEMES={
    "city_street":"City street",
    "classic_neighborhood":"Classic neighborhood",
    "classic_home":"Classic interior",
    "superhero_rooftop":"Superhero rooftop",
    "industrial_arena":"Industrial arena",
    "block_frontier":"Block frontier",
}
THEMES=dict(getattr(_legacy,"THEMES",{}))
THEMES.update(NEW_THEMES)
ALIASES={"city":"city_street","street":"city_street","classic":"classic_neighborhood",
    "neighborhood":"classic_neighborhood","interior":"classic_home","home":"classic_home",
    "superhero":"superhero_rooftop","rooftop":"superhero_rooftop","arena":"industrial_arena",
    "industrial":"industrial_arena","minecraft":"block_frontier","block":"block_frontier",
    "voxel":"block_frontier"}
def _color(c,m):
    if isinstance(c,str):
        c=tuple(int(c[i:i+2],16) for i in (1,3,5))
    return tuple(max(0,min(255,round(v*m))) for v in c[:3])
def _mix(a,b,u):return tuple(round(x+(y-x)*u) for x,y in zip(a,b))
def _p(d,points,fill,outline=None,width=1):
    d.polygon([(round(x),round(y)) for x,y in points],fill=fill,outline=outline,width=width)
def _r(d,x,y,w,h,c,o=None,width=1):
    d.rectangle((round(x),round(y),round(x+w),round(y+h)),fill=c,outline=o,width=width)
def _l(d,p,c,w=1):
    d.line([(round(x),round(y)) for x,y in p], fill=c,width=max(1,round(w)),joint="curve")
def _e(d,x,y,rx,ry,c,o=None,width=1):
    d.ellipse((round(x-rx),round(y-ry),round(x+rx),round(y+ry)),fill=c,outline=o,width=width)
def _rounded(d,x,y,w,h,c,o=None,r=8,width=1):
    d.rounded_rectangle((round(x),round(y),round(x+w),round(y+h)),radius=r,fill=c,outline=o,width=width)
def _gradient(im,top,bottom,until=F):
    d=ImageDraw.Draw(im)
    for y in range(0,H,3):_r(d,0,y,W,3,_mix(top,bottom,min(1,y/until)))
def _cloud(d,x,y,s,color):
    # Geometric, stepped cumulus with irregular scalloped rectangles.
    for xx,yy,w,h in [(-45,0,90,16),(-27,-12,64,20),(-7,-22,39,24),(-57,9,112,7)]:
        _r(d,x+xx*s,y+yy*s,w*s,h*s,color)
def _speckle(d,x,y,w,h,c,r,step=10,amount=.13):
    for _ in range(max(2,int(w*h/(step*step)*amount))):
        xx=r.uniform(x+3,x+w-4); yy=r.uniform(y+3,y+h-4)
        k=r.choice((.83,.91,1.07,1.13))
        _r(d,xx,yy,r.randint(2,5),r.randint(1,3),_color(c,k))
def _block(d,x,y,w,h,c,r,depth=5,texture=True):
    _r(d,x,y,w,h,c,_color(c,.62),1)
    if depth:
        _p(d,[(x,y),(x+depth,y-depth),(x+w+depth,y-depth),(x+w,y)],_color(c,1.15),_color(c,.65))
        _p(d,[(x+w,y),(x+w+depth,y-depth),(x+w+depth,y+h-depth),(x+w,y+h)],_color(c,.76),_color(c,.52))
    if texture:_speckle(d,x,y,w,h,c,r,step=9,amount=.45)
def _ridge(d,r,baseline,col,amplitude,dx):
    y=baseline;pts=[(-dx,H),(-dx,y)]
    for x in range(-dx,W+dx,dx):
        y=max(baseline-amplitude,min(baseline+amplitude,y+r.choice((-dx,0,0,dx))))
        pts.extend(((x,y),(x+dx,y)))
    pts.extend(((W+dx,H),));_p(d,pts,col)

def _ground_panels(d,r,base,top,kind="concrete"):
    """A real shared floor line, plus foreground depth below it."""
    _r(d,0,F,W,H-F,base)
    if kind=="road":
        _r(d,0,F,W,12,top);_r(d,0,F+12,W,28,_color(base,1.06))
        _r(d,0,F+41,W,10,_color(base,.66))
        for x in range(-80,W+1,88):
            _l(d,[(x,F+14),(x+18,F+37)],_color(base,.76),2)
        for y in (F+98,F+204,F+290):
            _l(d,[(0,y),(W,y)],_color(base,1.03),1)
        for x in range(-35,W,114):
            _r(d,x,F+166,72,9,(184,164,118))
        _r(d,467,F+67,53,26,(43,55,66),(97,106,111),2)
        for x in range(474,515,7):_l(d,[(x,F+71),(x,F+88)],(106,115,117),2)
        _speckle(d,0,F+54,W,H-F-54,base,r,8,.32)
    elif kind=="wood":
        for y in range(F,H,34):
            for x in range(-80,W+100,116):
                xx=x+(54 if y//34%2 else 0)
                _r(d,xx,y,114,32,_color(base,r.uniform(.89,1.11)),_color(base,.67))
                _l(d,[(xx+8,y+9),(xx+90,y+9)],_color(base,1.12),1)
                _l(d,[(xx+29,y+20),(xx+110,y+20)],_color(base,.85),1)
        _r(d,0,F,W,5,top)
    elif kind=="metal":
        for y in range(F,H,56):
            for x in range(-20,W+80,90):
                xx=x+(44 if y//56%2 else 0)
                c=_color(base,r.uniform(.88,1.12))
                _r(d,xx,y,88,54,c,_color(base,.59),2)
                _l(d,[(xx+3,y+3),(xx+85,y+3)],_color(c,1.22),2)
                for lx,ly in ((5,8),(82,8),(5,47),(82,47)):_e(d,xx+lx,y+ly,2,2,_color(base,.48))
        _r(d,0,F,W,10,top)
        _r(d,0,F+17,W,12,(52,51,44))
        for x in range(-20,W,30):_p(d,[(x,F+17),(x+15,F+17),(x+6,F+29),(x-9,F+29)],(174,132,62))
    elif kind=="block":
        for y in range(F,H,42):
            for x in range(0,W,42):
                c=_color(base,r.uniform(.78,1.13))
                _block(d,x,y,41,41,c,r,0)
                if y>F+70 and r.random()<.22:
                    for k in range(3):
                        xx=x+r.randint(5,33); yy=y+r.randint(5,33)
                        _r(d,xx,yy,5,5,r.choice(((112,179,170),(193,158,105),(144,150,185))))
        _r(d,0,F,W,11,top)
        _r(d,0,F+11,W,5,_color(top,.66))
        for x in range(0,W,12):_r(d,x,F+12,r.randint(3,8),r.randint(1,6),_color(top,.83))
    else:
        for y in range(F,H,54):
            for x in range(-26,W+70,74):
                xx=x+(37 if y//54%2 else 0)
                c=_color(base,r.uniform(.9,1.1))
                _block(d,xx,y,72,52,c,r,0)
        _r(d,0,F,W,7,top)
        _r(d,0,F+7,W,5,_color(top,.72))

def _skyline(d,r,base,col,window_col,widths=(48,95),heights=(110,370),detailed=False):
    x=-30
    while x<W+35:
        w=r.randint(*widths); h=r.randint(*heights); y=base-h
        c=_color(col,r.uniform(.87,1.12));_r(d,x,y,w,h,c)
        _r(d,x+w-9,y,9,h,_color(c,.8))
        if r.random()<.35:_r(d,x+9,y-11,w-20,11,_color(c,.93))
        if detailed and r.random()<.28:
            _l(d,[(x+w*.7,y),(x+w*.7,y-27)],_color(c,.74),3)
            _l(d,[(x+w*.7-7,y-22),(x+w*.7+7,y-22)],_color(c,.74),2)
        dx=14 if detailed else 17;dy=23 if detailed else 28
        for yy in range(int(y+14),base-10,dy):
            for xx in range(x+8,x+w-11,dx):
                if r.random()<.65:
                    cc=_mix(window_col,_color(c,.8),r.random()*.65)
                    _r(d,xx,yy,6 if detailed else 4,10 if detailed else 7,cc)
        x+=w+r.randint(2,11)

def _facade(d,r,x,y,w,h,c,store,signcolor):
    _r(d,x,y,w,h,c,_color(c,.65),2)
    # Stone lintels, inset panes, reflected window glints.
    _r(d,x-4,y-8,w+8,11,_color(c,1.14),_color(c,.77))
    for xx in (x+7,x+w-12):_r(d,xx,y,5,h,_color(c,.8))
    for yy in range(y+21,y+h-125,65):
        for xx in range(x+18,x+w-18,42):
            _rounded(d,xx,yy,26,43,(59,79,100),_color(c,.55),3,2)
            _r(d,xx+3,yy+3,20,36,(131,169,188))
            _p(d,[(xx+3,yy+3),(xx+17,yy+3),(xx+3,yy+27)],(176,196,197))
            _l(d,[(xx+13,yy+3),(xx+13,yy+39)],(72,96,116),2)
            _l(d,[(xx+3,yy+23),(xx+23,yy+23)],(78,100,118),2)
        _l(d,[(x+8,yy+53),(x+w-8,yy+53)],_color(c,.91),2)
    y0=y+h-118
    _r(d,x+6,y0,w-12,118,_color(c,.8))
    if store:
        _rounded(d,x+10,y0+4,w-20,24,signcolor,_color(c,.58),4,2)
        # Sign symbols are fictional; no logos/text.
        if w>75:
            for xx in (x+25,x+w-26):_r(d,xx,y0+14,10,3,_color(signcolor,1.55))
            _e(d,x+w/2,y0+16,8,8,_color(signcolor,1.4))
        for xx in (x+12,x+w*.60):
            _r(d,xx,y0+42,w*.30,60,(65,96,112),_color(c,.57),2)
            _r(d,xx+4,y0+46,w*.30-8,38,(119,157,170))
        _p(d,[(x+7,y0+28),(x+w-7,y0+28),(x+w-18,y0+41),(x+17,y0+41)],_color(signcolor,1.18),_color(c,.6))
        for xx in range(x+15,x+w-17,19):_r(d,xx,y0+33,9,7,signcolor)
    else:
        _rounded(d,x+w*.37,y0+31,w*.28,87,(73,88,101),_color(c,.56),4,2)
        _e(d,x+w*.59,y0+78,3,3,(198,172,120))
    _r(d,x,y+h-7,w,7,_color(c,.58))

def _street(im,r):
    _gradient(im,(59,91,131),(191,169,143))
    d=ImageDraw.Draw(im)
    _cloud(d,89,155,1.2,(167,179,177));_cloud(d,430,198,.82,(173,185,182))
    _skyline(d,r,610,(97,124,148),(180,190,186),heights=(180,440))
    _skyline(d,r,704,(74,100,125),(173,176,161),widths=(55,110),heights=(165,340),detailed=True)
    # Mid-ground street row with recessed buildings and a side lane.
    _facade(d,r,-14,422,176,390,(118,115,116),True,(128,150,138))
    _facade(d,r,180,475,160,337,(128,141,141),False,(111,142,147))
    _facade(d,r,476,373,190,439,(105,120,136),True,(141,116,102))
    _p(d,[(340,812),(350,635),(465,635),(476,812)],(82,100,112))
    _l(d,[(351,813),(371,673)],(125,143,147),3);_l(d,[(463,813),(446,673)],(125,143,147),3)
    # Back sidewalk prop silhouettes, no overlap with cast.
    for x in (52,584):
        _r(d,x-4,563,8,246,(74,88,100))
        _l(d,[(x,568),(x,553),(x+27,553)],(74,88,100),6)
        _rounded(d,x+19,547,35,13,(97,105,107),(66,80,88),5,2)
        _r(d,x+23,556,27,3,(216,197,145))
    _r(d,380,658,56,5,(108,129,134))
    _r(d,384,663,5,50,(103,119,124));_r(d,426,663,5,50,(103,119,124))
    _rounded(d,382,687,50,15,(120,110,101),(76,85,91),3)
    _r(d,593,669,5,129,(64,76,87))
    _rounded(d,573,669,26,59,(55,65,70),(96,112,113),5,2)
    for i in range(3):_e(d,586,681+i*18,6,6,(98,111,114))
    _ground_panels(d,r,(82,96,107),(179,174,154),"road")

def _house(d,r,x,y,w,h,wall,roof,trim,porch=False):
    _r(d,x,y,w,h,wall,_color(wall,.75),2)
    for yy in range(y+11,y+h,16):_l(d,[(x+5,yy),(x+w-5,yy)],_color(wall,.92),1)
    # sloped, original stepped shingles.
    _p(d,[(x-12,y+3),(x+w*.5,y-h*.43),(x+w+12,y+3)],roof,_color(roof,.62),2)
    for k in range(5):
        fy=y-(h*.43)*(1-k/5);ww=(w+20)*k/5
        _l(d,[(x+w*.5-ww/2,fy),(x+w*.5+ww/2,fy)],_color(roof,.82),2)
    _r(d,x+w*.75,y-h*.45,21,h*.27,_color(wall,.81),_color(wall,.68))
    _r(d,x+w*.75-3,y-h*.45-4,28,6,_color(roof,.74))
    for xx in (x+17,x+w-48):
        _rounded(d,xx,y+23,33,40,trim,_color(trim,.74),3,1)
        _r(d,xx+4,y+27,25,32,(102,153,174))
        _p(d,[(xx+4,y+27),(xx+17,y+27),(xx+4,y+43)],(190,217,212))
        _l(d,[(xx+16,y+27),(xx+16,y+59)],trim,2);_l(d,[(xx+4,y+43),(xx+29,y+43)],trim,2)
    _rounded(d,x+w*.43,y+h-70,w*.24,71,_color(roof,.87),trim,4,3)
    _e(d,x+w*.62,y+h-34,3,3,(208,185,125))
    if porch:
        _r(d,x+w*.33,y+h-77,w*.43,7,trim)
        _r(d,x+w*.35,y+h-72,5,72,trim);_r(d,x+w*.74,y+h-72,5,72,trim)
        _r(d,x+w*.31,y+h-8,w*.47,8,_color(trim,.83))
def _roundtree(d,x,y,s,snow=False):
    c=(104,87,75);_r(d,x-7*s,y-112*s,14*s,112*s,c)
    _l(d,[(x,y-70*s),(x-21*s,y-103*s)],c,max(2,6*s))
    _l(d,[(x,y-82*s),(x+23*s,y-114*s)],c,max(2,5*s))
    greens=((91,140,111),(110,160,119),(134,174,125))
    for dx,dy,rx,ry,col in [(-27,-112,41,43,greens[0]),(23,-117,40,45,greens[1]),(0,-152,46,41,greens[2])]:
        _e(d,x+dx*s,y+dy*s,rx*s,ry*s,col)
    if snow:_e(d,x,y-171*s,31*s,8*s,(223,231,220))
def _neighborhood(im,r):
    _gradient(im,(101,155,187),(198,213,184));d=ImageDraw.Draw(im)
    for x,y,s in [(54,189,.9),(330,142,.8),(535,233,.75)]:_cloud(d,x,y,s,(219,229,214))
    _ridge(d,r,502,(141,182,151),76,34);_ridge(d,r,637,(107,160,120),57,24)
    _house(d,r,-15,604,183,199,(204,173,129),(160,106,95),(230,216,170),True)
    _house(d,r,199,570,210,233,(161,187,182),(117,135,154),(223,219,182),True)
    _house(d,r,455,613,200,190,(213,186,151),(160,116,121),(230,218,187),False)
    _roundtree(d,53,792,.8);_roundtree(d,421,793,1.16);_roundtree(d,626,797,.85)
    # Picket fence broken into segments; colorful little flowers/shrubs.
    for xa,xb in [(5,153),(474,641)]:
        for x in range(xa,xb,22):
            _p(d,[(x,799),(x,765),(x+6,757),(x+12,765),(x+12,799)],(205,211,184),(140,164,144))
        for y in (775,790):_r(d,xa,y,xb-xa,5,(191,202,174))
    for x in (173,195,445,462,592):
        _l(d,[(x,807),(x,793)],(98,150,94),2)
        _e(d,x,791,5,5,r.choice(((218,157,149),(220,205,133),(180,169,204))))
    _ground_panels(d,r,(126,113,90),(180,170,136),"concrete")
    # Sidewalk seam and border accent.
    _r(d,0,F+48,W,8,(97,135,103))
    for x in range(10,W,60):_r(d,x,F+57,32,6,(113,150,111))

def _home(im,r):
    _gradient(im,(158,177,170),(208,205,173));d=ImageDraw.Draw(im)
    # Soft wallpaper, wainscoting, wooden floor, big window.
    for x in range(-8,W,38):
        _r(d,x,0,7,716,(154,180,169));_r(d,x+15,0,1,712,(221,219,188))
    _r(d,0,707,W,105,(149,137,115))
    for x in range(0,W,78):
        _r(d,x+8,724,61,72,(161,150,125),(130,121,100),2)
    _r(d,0,701,W,9,(118,124,111));_r(d,0,808,W,5,(108,106,91))
    # Sunny window with curtains and framed distant hills.
    _rounded(d,215,315,205,246,(109,130,122),(96,112,107),7,3)
    _r(d,228,327,179,215,(139,186,199))
    _p(d,[(228,488),(269,437),(306,472),(357,419),(407,474),(407,542),(228,542)],(116,160,139))
    _l(d,[(317,328),(317,542)],(229,224,190),6);_l(d,[(228,433),(407,433)],(229,224,190),6)
    for x in (204,381):
        _p(d,[(x,311),(x+31,311),(x+17,408),(x+29,502),(x,525)],(156,112,104),(121,96,96),2)
        for xx in (5,12,19):_l(d,[(x+xx,313),(x+xx+3,381),(x+xx,465)],(179,131,116),2)
    # Left bookshelf background, colored book spines.
    _rounded(d,14,440,143,365,(126,99,80),(99,79,69),5,3)
    for j in range(4):
        yy=459+j*82
        _r(d,24,yy,123,69,(91,84,75))
        xx=30
        while xx<138:
            w=r.randint(9,18);h=r.randint(35,58);cc=r.choice(((139,153,126),(169,120,103),(121,152,166),(202,166,107)))
            _r(d,xx,yy+65-h,w,h,cc,_color(cc,.74))
            _r(d,xx+2,yy+62-h,w-4,3,_color(cc,1.22));xx+=w+3
        _r(d,20,yy+67,132,7,(154,123,90))
    # Clock and paintings on right. Lower silhouette of a sofa set away from centre.
    _e(d,522,395,38,38,(185,152,111),(113,100,83),5);_e(d,522,395,29,29,(218,208,173))
    for a in range(12):
        th=a*math.tau/12;_l(d,[(522+math.sin(th)*22,395+math.cos(th)*22),(522+math.sin(th)*26,395+math.cos(th)*26)],(97,99,87),2)
    _l(d,[(522,395),(510,376)],(98,89,79),4);_l(d,[(522,395),(538,401)],(98,89,79),3)
    _rounded(d,476,682,168,119,(132,145,128),(100,119,108),21,3)
    for x in (477,580):_rounded(d,x,694,58,105,(149,157,132),(105,123,103),12,2)
    _rounded(d,479,739,160,25,(162,167,138),(114,131,106),8,2)
    _r(d,485,795,12,16,(106,93,77))
    # Floorboards plus foreground rug, aligned exactly below shared floor.
    _ground_panels(d,r,(153,124,91),(185,156,112),"wood")
    _p(d,[(172,F+26),(507,F+26),(580,F+239),(102,F+239)],(158,115,107),(117,93,89),3)
    for inset in (18,37):
        _p(d,[(172+inset,F+26+inset),(507-inset,F+26+inset),(580-inset,F+239-inset),(102+inset,F+239-inset)],_color((158,115,107),1.12 if inset==18 else 1),_color((158,115,107),.75),2)
    for x in (238,340,443):
        _p(d,[(x,F+75),(x+38,F+130),(x,F+185),(x-38,F+130)],(188,151,121),(127,99,91),2)

def _rooftop(im,r):
    _gradient(im,(30,41,79),(116,84,124));d=ImageDraw.Draw(im)
    # Distant moon and sparse city haze, original night skyline.
    _e(d,500,151,43,43,(204,201,198));_e(d,489,141,39,35,(191,189,190))
    for x,y in ((35,107),(122,167),(210,97),(319,181),(412,73),(566,235),(614,115)):
        _r(d,x,y,2,2,(181,192,209))
    _skyline(d,r,700,(67,74,110),(168,143,162),widths=(28,65),heights=(195,465))
    _skyline(d,r,793,(51,62,91),(194,165,137),widths=(46,120),heights=(130,345),detailed=True)
    # Midground buildings have clearly distinct silhouettes.
    for x,y,w,h in [(18,502,158,276),(405,464,151,314)]:
        c=(65,77,104)
        _r(d,x,y,w,h,c,(39,51,75),2)
        _r(d,x,y-9,w+9,9,(81,92,121))
        for yy in range(y+23,y+h-12,35):
            for xx in range(x+13,x+w-12,29):
                cc=r.choice(((89,121,141),(145,128,148),(182,158,125),(66,82,112)))
                _r(d,xx,yy,17,18,cc)
                _r(d,xx+2,yy+2,13,3,_color(cc,1.19))
        if x>200:
            for xx in (x+8,x+w-8):_r(d,xx,y-31,3,24,(65,72,95))
            _l(d,[(x+w/2,y),(x+w/2,y-64)],(76,88,119),3)
    # Back parapet and water tank / silver satellite dish are world dressing.
    _r(d,0,779,W,32,(91,99,122),(55,68,90),2)
    _r(d,0,773,W,7,(116,118,139))
    for x in range(0,W,65):_r(d,x,785,3,24,(73,84,109))
    for x in (44,105):_l(d,[(x,765),(x+10,688),(x-8,765)],(85,97,117),5)
    _rounded(d,24,605,111,107,(110,122,136),(59,77,103),16,3)
    for y in (630,662,694):_l(d,[(31,y),(127,y)],(84,104,128),2)
    _p(d,[(19,616),(80,580),(141,616)],(131,132,147),(77,94,116),3)
    _l(d,[(575,775),(563,708),(570,682)],(111,119,139),5)
    _p(d,[(534,688),(552,660),(594,682),(590,705),(565,713)],(119,127,150),(78,91,124),2)
    _l(d,[(566,689),(610,663)],(135,145,162),2);_e(d,610,663,4,4,(164,154,166))
    _r(d,614,724,6,55,(87,100,122))
    for x in (225,335):
        _rounded(d,x,741,34,32,(104,113,132),(66,80,108),4,2)
        for y in range(747,768,5):_l(d,[(x+5,y),(x+29,y)],(75,91,116),1)
    _ground_panels(d,r,(81,91,115),(126,133,153),"metal")
    # Rooftop slab seam below floor.
    for x in (12,237,482):
        _r(d,x,F+183,116,42,(70,81,110),(48,60,87),2)
        for k in range(1,9):_l(d,[(x+k*13,F+190),(x+k*13,F+218)],(114,123,140),2)
def _arena(im,r):
    _gradient(im,(48,47,59),(106,89,74));d=ImageDraw.Draw(im)
    # Tall industrial hall with back canopy and distinct silhouettes.
    for x in (18,230,423):
        _r(d,x,170,186,640,(67,71,76),(47,51,61),3)
        for y in range(215,766,62):_l(d,[(x+4,y),(x+182,y)],(75,78,82),2)
        # Broken, dusty high windows.
        _r(d,x+43,235,100,151,(92,119,122),(56,74,78),3)
        _p(d,[(x+47,238),(x+94,238),(x+47,338)],(134,149,138))
        for xx in (x+77,x+110):_l(d,[(xx,235),(xx,386)],(61,79,82),4)
        for yy in (278,324,363):_l(d,[(x+43,yy),(x+143,yy)],(61,79,82),4)
    # Steel gantry, rails, bolts and cables, hanging crane hook.
    _r(d,0,134,W,27,(117,116,112),(47,52,62),3)
    for x in range(0,W,54):
        _p(d,[(x,135),(x+23,161),(x+50,135)],(83,88,93))
        _e(d,x+5,146,3,3,(151,153,147))
    for x in (62,310,560):
        _r(d,x-8,160,17,620,(105,106,103),(58,62,69),2)
        _r(d,x-5,164,3,611,(142,140,130))
    _l(d,[(312,163),(342,256),(342,389)],(53,61,67),5)
    _e(d,342,407,10,10,None,(124,123,112),3)
    for x in (117,505):
        _l(d,[(x,160),(x,215)],(59,63,71),3)
        _p(d,[(x-19,214),(x+19,214),(x+27,237),(x-27,237)],(117,115,98),(61,66,73),2)
        _r(d,x-17,233,34,5,(219,185,120))
    # Edge machinery: tanks, vents, storage crate silhouette and warning lights.
    for x in (22,519):
        _rounded(d,x,584,104,197,(102,110,108),(58,71,72),15,3)
        _r(d,x+8,613,88,8,(132,138,124))
        _r(d,x+8,750,88,9,(75,89,85))
        _rounded(d,x+22,615,58,62,(56,73,76),(138,137,120),5,3)
        _r(d,x+31,623,40,22,(89,138,130))
        _r(d,x+32,629,23,3,(165,200,174))
        for k in range(3):_e(d,x+35+k*13,663,4,4,(168,155,111))
        _l(d,[(x+45,584),(x+45,541),(x+74,541),(x+74,523)],(83,99,99),10)
        _r(d,x+6,779,93,15,(71,81,81))
    # Cage mesh inset, subdued not a foreground obstacle.
    _r(d,222,517,209,285,(78,81,82),(53,57,63),3)
    for x in range(225,430,17):_l(d,[(x,521),(x,798)],(92,94,91),1)
    for y in range(531,800,17):_l(d,[(226,y),(427,y)],(92,93,90),1)
    _r(d,216,514,221,9,(119,116,103));_r(d,216,795,221,7,(98,98,90))
    _ground_panels(d,r,(82,89,90),(127,133,126),"metal")
def _block_tree(d,r,x,y,s):
    # Original cubic tree geometry with two-depth canopies.
    _block(d,x-10*s,y-132*s,21*s,132*s,(112,86,58),r,max(2,round(5*s)))
    for yy in (y-127*s,y-97*s,y-67*s,y-37*s):_r(d,x-5*s,yy,4*s,21*s,(139,108,73))
    for xx,yy,w,h in [(-39,-164,78,50),(-27,-197,65,48),(-57,-145,115,35),(-16,-215,42,30)]:
        _block(d,x+xx*s,y+yy*s,w*s,h*s,_color((85,143,83),r.uniform(.86,1.13)),r,max(2,round(6*s)))
def _frontier(im,r):
    _gradient(im,(72,123,160),(174,207,178));d=ImageDraw.Draw(im)
    for x,y,s in [(56,147,1),(316,205,.78),(537,126,.9)]:_cloud(d,x,y,s,(214,228,210))
    _ridge(d,r,430,(128,173,146),120,40);_ridge(d,r,579,(105,153,119),75,30)
    # Mid layers are cubic outcrops with grass cap, wood and ore visible.
    for x,y,w,h in [(-25,631,175,181),(176,681,157,131),(402,618,261,194)]:
        c=(112,125,114)
        for yy in range(y,y+h,35):
            for xx in range(x,x+w,40):
                cc=_color(c,r.uniform(.84,1.14));_block(d,xx,yy,39,34,cc,r,3)
                if r.random()<.10:_r(d,xx+10,yy+12,9,6,(139,170,163))
        _r(d,x,y,w,10,(114,162,88));_r(d,x,y+10,w,4,(84,126,85))
    for x,y,s in [(34,812,1.05),(168,812,.87),(433,812,1.13),(625,812,1)]:
        _block_tree(d,r,x,y,s)
    # Distant floating island and little grass tufts.
    for x,y,s in [(281,402,.65),(535,345,.4)]:
        _p(d,[(x-90*s,y),(x+90*s,y),(x+52*s,y+50*s),(x+22*s,y+80*s),(x-39*s,y+64*s)],(99,127,115),(92,121,112),1)
        for k in range(4):_r(d,x-72*s+k*34*s,y+8*s+k*4*s,20*s,12*s,(126,148,125))
        _r(d,x-90*s,y-9*s,180*s,11*s,(115,166,91))
    for x in range(11,W,44):
        if r.random()<.75:
            _r(d,x,F-8,3,8,(89,145,78));_r(d,x+4,F-13,3,11,(117,166,90))
    _ground_panels(d,r,(123,94,73),(111,164,81),"block")

_BUILDERS={
    "city_street":_street,"classic_neighborhood":_neighborhood,
    "classic_home":_home,"superhero_rooftop":_rooftop,
    "industrial_arena":_arena,"block_frontier":_frontier,
}
@lru_cache(maxsize=48)
def _static(theme,seed):
    im=Image.new("RGB",(W,H))
    r=random.Random(seed*19571+sum(map(ord,theme)))
    _BUILDERS[theme](im,r)
    return im.convert("RGBA")

def _animate(im,theme,t,seed):
    """Local disjoint motion. No high-energy flicker or actors hidden by scenery."""
    d=ImageDraw.Draw(im)
    r=random.Random(seed*659+sum(map(ord,theme)))
    if theme=="city_street":
        # Light only changes at a slow pace, background lane.
        k=int(max(0,t)//5)%3
        for j,base in enumerate(((176,113,103),(197,165,111),(107,172,132))):
            _e(d,586,681+j*18,6,6,base if j==k else (98,111,114))
        # Soft tiny ground reflection from lamps; no traffic crossings at actor feet.
        for i in range(5):
            x=(i*135+20+t*8)%(W+35)-17; y=F+225+(i%2)*21
            _r(d,x,y,14+(i%3)*6,1,(117,130,134))
    elif theme=="classic_neighborhood":
        for i in range(9):
            x=r.randrange(W);y=r.randrange(422,648);phase=i*.88+t*1.5
            xx=(x+t*4+7*math.sin(phase))%W;yy=y+4*math.cos(phase)
            _p(d,[(xx-2,yy),(xx,yy-2),(xx+2,yy),(xx,yy+2)],(173,193,145))
    elif theme=="classic_home":
        # Clock hands move subtly, and dust motes drift in the window beam.
        theta=(t/20)*math.tau
        _e(d,522,395,3,3,(98,89,79))
        _l(d,[(522,395),(522+math.sin(theta)*21,395-math.cos(theta)*21)],(98,89,79),2)
        for i in range(6):
            x=r.randrange(250,410);y=r.randrange(350,540)
            _r(d,x+math.sin(t*.9+i)*7,y+3*math.cos(t+i),2,2,(211,218,185))
    elif theme=="superhero_rooftop":
        # Distant aircraft silhouette and muted navigation light.
        x=(35+t*13)%(W+47)-25;y=232+13*math.sin(t*.4)
        _l(d,[(x-14,y),(x+14,y)],(158,153,174),2)
        _l(d,[(x-6,y+2),(x-12,y+7)],(158,153,174),2)
        _e(d,x+13,y,2,2,(200,164,157))
        _e(d,617,724,4,4,_mix((143,113,135),(190,140,135),.5+.5*math.sin(t*1.5)))
    elif theme=="industrial_arena":
        # Steam inside machine silhouette and faint local warning indicator.
        for i in range(9):
            x=100+r.uniform(-9,9);y=539-r.uniform(0,42)
            yy=530-((530-y+t*12)%70)
            _e(d,x+math.sin(t+i)*3,yy,2,2,(154,155,132))
        for x in (57,554):
            _e(d,x,663,3,3,_mix((145,142,113),(182,164,105),.5+.5*math.sin(t*1.1+x)))
    elif theme=="block_frontier":
        for i in range(18):
            x=r.randrange(W);y=r.randrange(180,F-40)
            xx=(x+t*(2+i%3)+math.sin(i+t)*6)%W;yy=y+2*math.cos(i+t)
            _r(d,xx,yy,2,2,(166,194,149))
    return im

def world_frame(theme,t,seed=1):
    """RGBA frame. Legacy worldkit themes remain supported when importable."""
    theme=ALIASES.get(str(theme).lower(),str(theme).lower())
    t=float(t);seed=int(seed)
    if not math.isfinite(t):raise ValueError("t must be finite")
    if theme in _BUILDERS:
        return _animate(_static(theme,seed).copy(),theme,t,seed)
    if _legacy is not None and theme in _legacy.THEMES:
        return _legacy.world_frame(theme,t,seed)
    raise ValueError(f"Unknown stage {theme!r}; select one of {sorted(THEMES)}")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--preview",type=Path)
    p.add_argument("--theme",choices=list(NEW_THEMES))
    p.add_argument("--seconds",type=float,default=1.5)
    a=p.parse_args()
    if a.preview:
        if a.theme:world_frame(a.theme,a.seconds,7).convert("RGB").save(a.preview)
        else:
            sheet=Image.new("RGB",(224*3,418*2),(26,39,49));d=ImageDraw.Draw(sheet)
            for i,k in enumerate(NEW_THEMES):
                x=i%3*224;y=i//3*418
                im=world_frame(k,a.seconds,7).convert("RGB").resize((224,398),Image.Resampling.LANCZOS)
                sheet.paste(im,(x,y+20));d.text((x+7,y+5),k,fill="white")
            sheet.save(a.preview,quality=92)
    else:
        print(json.dumps({"dimensions":[W,H],"floor":F,"themes":list(THEMES),"aliases":ALIASES},indent=2))
if __name__=="__main__":main()
