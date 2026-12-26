"""Original, code-native voxel supporting characters and props.

No imported game textures, sprites, logos, watermarked pictures, or audio.
Ground/pivot convention: x is centre, y is bottom of the sprite. All drawing is
Pillow ImageDraw primitives, with deterministic pixel pattern, lit tops,
shadowed sides, and optional idle/walk/fly motion. The original stick explorer
rig remains independent (v4_rig.actor).
"""
from __future__ import annotations

import math
import random

CREATURES = (
    "fox", "pig", "wolf", "cow", "sheep", "chicken", "bee", "horse",
    "rabbit", "llama", "spider", "golem", "shambler", "bone_guard",
    "moss_spark", "tall_watcher", "dragon", "slime", "bat", "squid",
    "block_explorer", "block_farmer", "merchant", "forest_mage", "armored_guard",
)
PROPS = (
    "grass_block", "dirt_block", "stone_block", "sand_block", "wood_block",
    "leaf_block", "water_block", "lava_block", "ice_block",
    "ore_copper", "ore_diamond", "ore_gold", "ore_iron", "ore_emerald", "ore_crystal",
    "gem_diamond", "gem_gold", "gem_iron", "gem_emerald", "gem_crystal",
    "chest", "crafting_bench", "furnace", "torch", "lantern", "bed",
    "pickaxe", "sword", "axe", "shovel", "bow", "fishing_rod",
    "bucket", "apple", "carrot", "flower", "log", "tree", "reeds",
    "portal", "spark_crate", "plank", "gate", "lever",
)
_ALIASES = {
    "dog": "wolf", "cattle": "cow", "bird": "chicken", "zombie": "shambler",
    "skeleton": "bone_guard", "ender": "tall_watcher", "creeper": "moss_spark",
    "hero": "block_explorer", "farmer": "block_farmer",
    "grass": "grass_block", "dirt": "dirt_block", "stone": "stone_block",
    "sand": "sand_block", "wood": "wood_block", "leaves": "leaf_block",
    "water": "water_block", "lava": "lava_block", "ice": "ice_block",
    "diamond": "gem_diamond", "gold": "gem_gold", "iron": "gem_iron",
    "emerald": "gem_emerald", "pick": "pickaxe", "bench": "crafting_bench",
}

def _rgb(c): return tuple(c)
def _tint(c, factor): return tuple(max(0, min(255, round(v*factor))) for v in c)

class Sprite:
    def __init__(self, d, x, y, s, face):
        self.d, self.x, self.y, self.s = d, x, y, max(.1, float(s))
        self.face = 1 if face >= 0 else -1
    def p(self, x, y):
        return self.x + x*self.s*self.face, self.y+y*self.s
    def poly(self, points, fill, outline=None, width=1):
        self.d.polygon([self.p(*pt) for pt in points], fill=fill, outline=outline, width=max(1,round(width*self.s)))
    def rect(self, x,y,w,h,c, outline=None, width=1):
        if w <= 0 or h <= 0:return
        a,b=self.p(x,y),self.p(x+w,y+h)
        self.d.rectangle((min(a[0],b[0]), min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])),
                         fill=c,outline=outline,width=max(1,round(width*self.s)))
    def line(self,points,c,w=2):
        self.d.line([self.p(*pt) for pt in points],fill=c,width=max(1,round(w*self.s)),joint="curve")
    def box(self, x,y,w,h,c,z=4,pattern=0):
        c=_rgb(c)
        if z:
            self.poly([(x,y),(x+z,y-z),(x+w+z,y-z),(x+w,y)],_tint(c,1.18),_tint(c,.58))
            self.poly([(x+w,y),(x+w+z,y-z),(x+w+z,y+h-z),(x+w,y+h)],_tint(c,.68),_tint(c,.49))
        self.rect(x,y,w,h,c,_tint(c,.52))
        if w>7 and h>7:
            # Local deterministic patches: no frame flicker, no external texture.
            if pattern:
                r=random.Random(pattern)
                for _ in range(min(15,max(3,int(w*h/120)))):
                    px=x+r.randint(2,max(2,int(w)-4))
                    py=y+r.randint(2,max(2,int(h)-4))
                    self.rect(px,py,min(r.randint(2,6),x+w-px-1),min(r.randint(2,5),y+h-py-1),
                              _tint(c,r.choice((.78,.90,1.08,1.19))))
            self.rect(x+2,y+2,max(1,w-4),1,_tint(c,1.20))
            self.rect(x+2,y+2,1,max(1,h-4),_tint(c,1.12))
    def eye(self, x,y, size=6, color=(255,243,206), pupil=(23,39,44)):
        self.rect(x,y,size,size,color,(38,48,48))
        self.rect(x+size*.45,y+size*.29,max(2,size*.36),max(2,size*.48),pupil)
    def face2(self,x,y,spacing=16,size=6,color=(250,241,209),pupil=(31,47,53)):
        self.eye(x,y,size,color,pupil); self.eye(x+spacing,y,size,color,pupil)
    def legs(self,t,xs,base_y=-15,length=15,width=10,col=(94,86,72),move=False,foot=None):
        for j,x in enumerate(xs):
            sway=4*math.sin(t*9+j*math.pi) if move else 0
            self.box(x+sway,base_y,width,length,col,2,12+j)
            if foot:self.box(x+sway,base_y+length-4,width+1,4,foot,1)
            
def _animal(sp,t,kind,awake,moving):
    B=sp.box; R=sp.rect; P=sp.poly; E=sp.eye
    # Distinct shapes, not just palette-swaps. All bodies face right locally.
    if kind=="fox":
        c=(211,120,54); pale=(237,219,181); dark=(91,62,52)
        B(-56,-34,25,16,c,4,11);B(-68,-32,15,14,pale,3,10)
        B(-35,-43,57,31,c,6,13);B(-25,-26,45,13,pale,2,9)
        sp.legs(t,(-29,-13,5,18),-15,15,8,dark,moving)
        B(16,-58,34,34,c,5,19);B(20,-70,10,16,c,2);B(39,-68,11,14,c,2)
        R(23,-66,4,9,dark);R(42,-65,5,8,dark)
        B(34,-39,24,16,pale,3,17);R(54,-36,5,5,dark);E(30,-49,7)
    elif kind=="pig":
        c=(209,134,144); hi=(229,162,163); dark=(131,76,88)
        B(-40,-41,65,31,c,6,23)
        sp.legs(t,(-32,-16,7,21),-14,14,10,hi,moving,dark)
        B(18,-55,38,36,hi,5,24);B(23,-63,13,12,c,2);B(42,-63,13,12,c,2)
        R(26,-60,6,6,dark);R(45,-60,6,6,dark);E(29,-47,6)
        B(42,-35,24,16,(225,150,160),3,25);R(48,-30,4,5,dark);R(58,-30,4,5,dark)
        sp.line([(-40,-32),(-51,-35),(-52,-24),(-45,-24)],dark,3)
    elif kind=="wolf":
        c=(142,151,151); dark=(78,92,97); light=(207,214,205)
        B(-58,-54,25,9,dark,3,30);B(-36,-49,58,35,c,6,31);B(-20,-36,34,14,light,2,33)
        sp.legs(t,(-31,-16,5,19),-17,17,9,dark,moving,light)
        B(17,-67,37,38,c,5,32);B(20,-78,12,17,dark,2);B(42,-78,12,17,dark,2)
        R(23,-74,5,8,light);R(44,-74,5,8,light)
        B(35,-43,25,15,light,3,34);R(57,-40,5,5,(34,45,48));E(32,-57,7)
        R(16,-33,37,5,(67,141,143)); B(37,-27,8,8,(228,182,90),2)
    elif kind=="cow":
        c=(119,90,73); pale=(225,213,185); dark=(68,61,51)
        sp.legs(t,(-39,-20,9,26),-23,23,12,c,moving,dark)
        B(-44,-66,86,46,c,8,41)
        for x,y,w,h in [(-36,-57,17,18),(-9,-46,23,18),(17,-61,18,11)]:R(x,y,w,h,pale)
        B(29,-77,39,46,c,6,42)
        B(31,-84,10,12,pale,2);B(61,-84,10,12,pale,2)
        B(50,-52,29,20,(179,130,124),4,43);R(56,-46,5,6,dark);R(68,-46,5,6,dark);E(43,-67,7)
        R(-50,-61,6,31,dark)
    elif kind=="sheep":
        c=(214,216,199); hi=(236,229,207); dark=(86,92,86)
        sp.legs(t,(-32,-18,7,24),-17,17,9,dark,moving)
        B(-40,-54,78,40,c,7,45)
        for x,y in [(-41,-62),(-19,-66),(5,-62),(25,-54),(-25,-38),(-2,-45)]:
            B(x,y,19,18,hi,2,46+int(x)+int(y))
        B(28,-58,35,35,dark,4,49);B(29,-64,33,10,c,3);E(42,-49,7);R(53,-31,7,4,hi)
    elif kind=="chicken":
        c=(230,228,204); dark=(127,96,63); crest=(183,77,59)
        B(-27,-37,51,27,c,4,51);B(-36,-47,16,20,c,3,53);B(-17,-39,22,18,(194,200,178),3,54)
        sp.legs(t,(-11,12),-11,11,6,(205,148,62),moving,dark)
        B(11,-63,28,29,c,4,55);B(15,-70,16,8,crest,2);B(34,-45,16,10,(232,160,59),2);R(34,-33,8,9,crest);E(22,-55,6)
    elif kind=="rabbit":
        c=(166,141,105); hi=(219,198,155); dark=(91,75,58)
        B(-28,-30,49,23,c,4,61);B(-40,-25,13,12,hi,3,62)
        B(-18,-11,19,11,c,2);B(14,-12,18,12,c,2)
        B(12,-47,28,26,c,3,63);B(14,-73,10,28,c,2);B(30,-68,10,23,c,2)
        R(17,-68,4,19,(209,142,140));R(33,-63,4,14,(209,142,140))
        B(31,-31,16,11,hi,2);R(43,-28,4,4,dark);E(26,-40,6)
    elif kind in ("horse","llama"):
        c=(144,103,73) if kind=="horse" else (204,184,145)
        mane=(58,55,49) if kind=="horse" else (230,213,170)
        pale=(220,189,143); dark=(69,61,52)
        sp.legs(t,(-41,-22,15,32),-31,31,11,c,moving,dark)
        B(-49,-69,93,40,c,8,65)
        B(24,-110,25,51,c,6,66);B(43,-111,32,23,c,5,67);B(47,-96,28,15,pale,3,68)
        B(26,-121,9,15,mane,2);B(43,-121,10,15,mane,2)
        R(22,-105,8,44,mane);E(56,-105,6);R(69,-91,4,4,dark)
        B(-63,-66,15,26,mane,3,69);B(-64,-47,9,19,mane,2,70)
        if kind=="llama":
            B(-27,-64,42,27,(66,133,143),2,73)
            for x in (-25,-12,1):R(x,-60,8,16,(223,175,77))
        else:
            R(-18,-67,45,13,(93,66,52));B(0,-73,24,14,(162,106,62),3)
    else:
        raise ValueError(kind)

def draw_creature(d,x,y,t,kind,scale=1,face=1,awake=True,moving=False):
    """Draw one catalog character; x centre, y feet/bottom, t seconds."""
    key=_ALIASES.get(str(kind),str(kind))
    if key not in CREATURES:raise KeyError(f"Unknown creature {kind!r}")
    t=float(t)
    fly=key in ("bee","bat","dragon","squid")
    bob=(math.sin(t*4)*3 if fly and awake else 0)
    sp=Sprite(d,x,y+bob*scale,scale,face);B=sp.box;R=sp.rect;P=sp.poly;E=sp.eye
    if key in ("fox","pig","wolf","cow","sheep","chicken","rabbit","horse","llama"):
        _animal(sp,t,key,awake,moving)
    elif key=="bee":
        c=(230,180,72); dark=(79,65,45); wing=(204,231,221)
        flutter=math.sin(t*17)*10 if awake else 0
        for off in (-22,11):
            P([(off,-53),(off-20,-73-flutter),(off+3,-76-flutter),(off+16,-52)],wing,(118,165,166),1)
            sp.line([(off+4,-56),(off-4,-65-flutter),(off-11,-70-flutter)],(150,193,191),1)
        B(-34,-49,68,35,c,5,81)
        for off in (-23,1): R(off,-47,10,31,dark)
        B(24,-51,25,29,c,3,82);E(34,-41,7);R(47,-30,2,6,dark)
        B(-43,-37,10,6,dark,1)
        for i in range(3):sp.line([(-23+i*17,-13),(-26+i*17,-7)],dark,3)
        B(28,-60,4,11,dark,1);B(42,-60,4,11,dark,1)
    elif key=="spider":
        c=(88,73,91); dark=(48,48,60); red=(216,112,92)
        for f in (-1,1):
            for j in range(4):
                phase=(math.sin(t*8+j*1.4)*5 if moving else 0)
                sp.line([(f*(10+j*6),-23-j*4),(f*(45+j*6),-33+j*5+phase),
                         (f*(55+j*10),-3)],dark,7)
                sp.line([(f*(10+j*6),-25-j*4),(f*(45+j*6),-35+j*5+phase)],c,3)
        B(-31,-58,60,41,c,7,87);B(20,-39,36,30,dark,5,88)
        for xx,yy in ((27,-31),(36,-31),(44,-30),(32,-24),(41,-24)): R(xx,yy,5,5,red)
    elif key=="golem":
        c=(174,183,168); dark=(99,114,105); moss=(93,142,83)
        sp.legs(t,(-31,7),-32,32,24,dark,moving)
        B(-35,-114,70,81,c,8,93);B(-27,-150,53,42,c,6,94)
        sp.face2(-14,-136,23,7,(239,222,167),(92,119,86));B(-3,-128,10,15,dark,2)
        R(-14,-115,28,4,dark); B(-52,-109,18,74,c,5,95);B(37,-109,20,72,c,5,96)
        for xx,yy in [(-32,-110),(-25,-101),(10,-52),(17,-44),(39,-102),(-49,-47)]:
            R(xx,yy,12,8,moss)
            R(xx+1,yy,4,4,(130,158,82))
        B(-48,-30,17,16,c,3,97); B(39,-31,17,17,c,3,98)
    elif key in ("shambler","bone_guard","moss_spark","tall_watcher"):
        if key=="shambler":
            skin=(121,161,117); shirt=(127,123,91); pants=(95,117,136)
            sp.legs(t,(-21,3),-35,35,19,pants,moving)
            B(-25,-80,50,46,shirt,6,104);R(-16,-50,8,15,(95,91,66))
            B(-22,-120,45,41,skin,5,105);sp.face2(-12,-106,20,7,(230,198,138),(62,73,65))
            R(-7,-92,18,5,(79,103,75));B(24,-78,42,14,skin,3,106);B(19,-62,42,13,skin,2,107)
        elif key=="bone_guard":
            c=(210,216,195); dark=(88,102,101)
            sp.legs(t,(-13,6),-36,36,9,c,moving)
            B(-18,-87,37,47,dark,4)
            for yy in (-80,-69,-58,-48): B(-22,yy,45,7,c,2)
            B(-3,-85,7,48,c,1);B(-24,-121,48,43,c,5,109)
            sp.face2(-14,-108,20,8,dark,(33,57,62));R(-2,-93,6,5,dark);R(-9,-82,21,4,dark)
            for f in (-1,1):
                B(f*26-4,-84,8,28,c,2);B(f*30-4,-56,8,21,c,2)
        elif key=="moss_spark":
            c=(109,159,101); hi=(153,190,106); dark=(54,94,86)
            sp.legs(t,(-25,-14,10,21),-22,22,12,dark,moving)
            B(-21,-90,43,72,c,6,112);B(-25,-136,50,47,c,6,113)
            # Four luminous eye islands and a distinct V-shaped voice panel.
            sp.face2(-15,-124,23,8,(221,227,148),(39,73,74));R(-6,-109,13,5,dark)
            P([(-11,-102),(0,-95),(11,-102),(8,-92),(0,-87),(-8,-92)],dark)
            for xx,yy in [(-14,-78),(7,-65),(-2,-42),(12,-23)]:R(xx,yy,10,9,hi)
        else:
            c=(56,67,86); hi=(105,128,153); eye=(224,183,239)
            sp.legs(t,(-17,5),-65,65,12,c,moving)
            B(-20,-130,40,64,c,6,116);B(-28,-179,54,49,c,6,117)
            R(-17,-162,13,7,eye);R(5,-162,13,7,eye); R(-4,-145,9,3,hi)
            B(-38,-126,11,75,c,4,118);B(27,-126,11,75,c,3,119)
            for j in range(6):
                dy=((t*19+j*13)%108);px=(-1 if j%2 else 1)*(46+(j%3)*9)
                R(px,-30-dy,3,3,eye)
    elif key in ("slime","bat","dragon","squid"):
        if key=="slime":
            c=(117,188,135); hi=(180,221,155)
            bounce=round((1-abs(math.sin(t*3.5)))*9) if awake else 0
            B(-34,-53+bounce,68,53-bounce,c,8,121)
            R(-27,-47+bounce,54,42-bounce,hi,(78,145,110))
            R(-15,-35+bounce,8,8,(53,86,72));R(12,-35+bounce,8,8,(53,86,72))
            R(-6,-19+bounce,15,4,(53,86,72))
        elif key=="bat":
            c=(93,83,121); wing=(137,118,157); dark=(57,49,80)
            angle=math.sin(t*17)*18 if awake else 0
            for f in (-1,1):
                P([(0,-47),(f*28,-61-angle),(f*62,-38-angle),(f*44,-33),(f*24,-17)],wing,dark,2)
                sp.line([(0,-45),(f*28,-61-angle),(f*24,-17)],dark,2)
            B(-18,-57,36,41,c,4,122);B(-18,-73,11,20,dark,2);B(8,-72,12,20,dark,2)
            sp.face2(-11,-48,15,6,(232,199,138),(50,39,70));R(-3,-38,6,5,(206,174,160))
        elif key=="dragon":
            c=(83,119,139); hi=(149,185,183); dark=(52,73,92)
            flap=math.sin(t*9)*18 if awake else 0
            P([(-10,-55),(-44,-107-flap),(-82,-110-flap),(-57,-79),(-40,-38)],(95,121,153),dark,2)
            P([(4,-58),(29,-100-flap),(67,-99-flap),(42,-67),(23,-33)],(119,147,160),dark,2)
            for j in range(5):B(-45-j*11,-37+j*4,15,12,_tint(c,1-j*.07),3,125+j)
            B(-41,-65,83,36,c,8,130);B(30,-83,35,36,c,5,131);B(48,-65,24,16,hi,3,132)
            B(33,-97,9,16,hi,2);B(52,-94,9,12,hi,2);E(44,-75,7,(240,214,143))
            R(67,-59,3,4,dark)
            for j in range(5):B(-28+j*11,-72,7,9,hi,2)
            for xx in (-26,15):B(xx,-34,13,21,dark,3)
        else:
            c=(89,136,158); hi=(163,204,207); dark=(60,87,113)
            for j in range(6):
                off=-27+j*11;curve=math.sin(t*6+j)*10 if awake else 0
                sp.line([(off,-38),(off+curve,-20),(off+curve*.4,-2)],dark,7)
                sp.line([(off,-38),(off+curve,-20)],hi,2)
            B(-35,-100,69,66,c,7,133)
            R(-28,-89,54,6,hi);sp.face2(-16,-76,24,10,(232,245,231),(45,69,91))
    else:
        styles={
            "block_explorer": ((193,144,106),(108,146,183),(75,89,119),(75,55,45)),
            "block_farmer": ((217,169,128),(109,144,102),(122,92,64),(178,141,71)),
            "merchant": ((185,136,101),(160,93,85),(98,96,110),(82,65,50)),
            "forest_mage": ((181,146,122),(112,102,159),(77,85,125),(73,67,100)),
            "armored_guard": ((190,150,120),(134,161,173),(92,115,129),(84,103,116))
        }
        skin,shirt,pants,hair=styles[key]
        for j,xx in enumerate((-25,1)):
            sway=math.sin(t*8+j*math.pi)*4 if moving else 0
            B(xx+sway,-39,23,39,pants,3,140+j);B(xx+sway,-9,23,9,(65,70,73),2)
        B(-28,-88,55,49,shirt,5,142);R(-22,-62,43,5,_tint(shirt,.72))
        B(-43,-85,15,39,shirt,3,143);B(28,-85,15,39,shirt,3,144)
        B(-43,-48,15,13,skin,2);B(28,-48,15,13,skin,2)
        B(-25,-139,50,51,skin,6,145);R(-25,-139,50,15,hair);R(-25,-127,7,19,hair)
        sp.face2(-14,-114,22,7,(238,230,206),(47,70,78));R(-4,-101,10,3,_tint(skin,.69))
        if key=="block_explorer":
            B(-27,-147,54,10,(80,112,148),3);R(-23,-140,47,4,(225,170,79))
        elif key=="block_farmer":
            B(-37,-148,74,7,(200,164,87),3);B(-22,-162,44,15,(180,145,78),4);R(-25,-150,50,4,(89,99,64))
            R(-11,-86,7,42,(181,137,72));R(10,-86,7,42,(181,137,72))
        elif key=="merchant":
            B(-29,-151,58,11,(118,77,62),3);R(-24,-143,47,4,(224,185,104))
            R(-3,-87,8,42,(226,184,112))
        elif key=="forest_mage":
            B(-36,-147,72,9,(91,79,141),3);B(-18,-165,36,18,(109,91,160),4)
            B(41,-93,6,75,(139,106,67),2);B(35,-108,18,17,(111,191,175),3)
        else:
            B(-29,-147,58,12,(144,168,179),5);R(-25,-136,50,12,(127,152,164));R(-27,-119,6,29,(107,134,149))
            B(-31,-90,18,14,(180,198,198),3);B(14,-90,18,14,(180,198,198),3)
            R(-13,-82,26,24,(180,196,196))
    return key

_BLOCKS={
    "grass_block":(128,99,69),"dirt_block":(137,100,73),"stone_block":(114,127,126),
    "sand_block":(202,178,125),"wood_block":(130,95,65),"leaf_block":(111,161,89),
    "water_block":(75,154,180),"lava_block":(209,108,56),"ice_block":(143,202,216),
}
_ORES={"ore_copper":(199,137,92),"ore_diamond":(89,201,191),"ore_gold":(229,189,91),
       "ore_iron":(205,189,173),"ore_emerald":(100,197,121),"ore_crystal":(183,147,207)}
_GEMS={k.replace("ore_","gem_"):v for k,v in _ORES.items() if k!="ore_copper"}

def draw_prop(d,x,y,t,kind,scale=1,state=False,face=1):
    """Draw one project prop; centre/ground convention. state opens/activates."""
    key=_ALIASES.get(str(kind),str(kind))
    if key not in PROPS:raise KeyError(f"Unknown prop {kind!r}")
    sp=Sprite(d,x,y,scale,face);B=sp.box;R=sp.rect;P=sp.poly;t=float(t)
    if key in _BLOCKS or key in _ORES:
        c=_BLOCKS.get(key,(111,122,123));top=c
        B(-27,-55,54,54,c,14,160)
        if key=="grass_block":
            P([(-27,-55),(-13,-69),(41,-69),(27,-55)],(128,174,91),(57,95,66))
            R(-26,-54,53,9,(125,166,85))
            for j in range(10):R(-23+j*5,-45,4,4+(j%3)*2,(103,143,76))
        elif key=="wood_block":
            P([(-27,-55),(-13,-69),(41,-69),(27,-55)],(190,143,88),(80,64,46))
            P([(-13,-58),(-5,-65),(31,-65),(23,-58)],(146,101,61))
            for i in range(5):R(-21+i*9,-49,3,46,(94,73,54))
        elif key in ("water_block","lava_block","ice_block"):
            hi=(151,216,226) if key!="lava_block" else (255,192,75)
            for j in range(4):
                xx=-24+((j*21+t*6)%40);R(xx,-46+j*10,10,3,hi)
        elif key in _ORES:
            c=_ORES[key]
            for xx,yy in [(-20,-46),(-6,-29),(11,-46),(16,-13),(-18,-9)]:
                R(xx,yy,10,8,_tint(c,.85));R(xx+1,yy,7,3,_tint(c,1.22))
    elif key in _GEMS:
        c=_GEMS[key]
        if key in ("gem_gold","gem_iron"):
            P([(-28,-11),(-19,-29),(24,-29),(34,-11),(25,0),(-28,0)],c,_tint(c,.51),2)
            P([(-19,-29),(24,-29),(34,-11),(-11,-11)],_tint(c,1.19))
            P([(-28,0),(25,0),(34,-11),(-11,-11)],_tint(c,.71))
        else:
            P([(-23,-27),(-10,-41),(14,-41),(27,-27),(18,-7),(0,0),(-18,-7)],c,_tint(c,.49),2)
            P([(-23,-27),(-10,-41),(0,-25),(-14,-7)],_tint(c,1.35))
            P([(14,-41),(27,-27),(18,-7),(0,0),(10,-27)],_tint(c,.72))
    elif key in ("chest","crafting_bench","furnace"):
        if key=="furnace":
            c=(118,132,134);B(-33,-65,66,65,c,10,163);B(-22,-57,44,21,(75,87,88),3)
            R(-26,-31,52,27,(53,63,64));R(-18,-27,36,20,(38,49,50))
            if state:
                P([(-12,-10),(-17,-22),(-8,-18),(0,-31),(9,-20),(17,-9)],(222,120,54))
                R(-4,-15,10,6,(255,202,93))
        else:
            c=(171,116,65);B(-39,-45,78,45,c,10,164)
            for j in range(4):R(-35,-34+j*9,70,2,(109,75,48))
            for xx in (-36,27):R(xx,-42,7,39,(117,84,56))
            if key=="crafting_bench":
                P([(-39,-45),(-29,-55),(49,-55),(39,-45)],(202,157,96),(80,68,48))
                for j in range(5):sp.line([(-30+j*12,-53),(-38+j*12,-45)],(113,89,61),1)
                R(-22,-33,11,24,(224,184,116));R(0,-24,16,7,(224,184,116));R(0,-33,7,22,(224,184,116))
            else:
                if state:
                    P([(-39,-45),(-34,-78),(42,-78),(39,-45)],(183,139,81),(104,74,47),2)
                    R(-30,-71,62,19,(124,89,50));R(-31,-43,62,7,(70,57,39))
                else:B(-39,-53,78,13,(190,143,85),10,165)
                B(-8,-39,16,17,(220,188,115),2);R(-2,-34,4,8,(67,61,48))
    elif key in ("torch","lantern"):
        if key=="torch":
            B(-5,-49,10,49,(141,104,63),2,168);R(-8,-53,16,10,(198,143,72))
            h=int(3*math.sin(t*11)) if state else 0
            P([(-8,-55),(-12,-66),(0,-80-h),(10,-67),(8,-55)],(247,170,65))
            P([(-4,-56),(-6,-65),(0,-72-h),(6,-56)],(255,236,141))
        else:
            B(-17,-41,34,41,(93,112,107),5);R(-11,-34,22,25,(244,205,113))
            R(-1,-34,3,25,(102,108,83));B(-9,-50,18,9,(104,125,121),3)
    elif key=="bed":
        B(-52,-10,11,10,(122,93,62),2);B(36,-10,11,10,(122,93,62),2)
        B(-60,-26,108,18,(163,119,72),11,169);B(-55,-41,96,17,(150,100,124),11,170)
        P([(-55,-41),(-44,-52),(52,-52),(41,-41)],(181,131,154))
        B(-55,-44,28,13,(229,225,210),7)
    elif key in ("pickaxe","sword","axe","shovel"):
        wood=(154,114,76); metal=(116,183,182)
        sp.poly([(-5,-4),(4,0),(45,-59),(37,-65)],wood,(79,65,50),2)
        sp.line([(-1,-2),(40,-60)],(201,154,92),2)
        if key=="pickaxe":P([(3,-47),(0,-54),(14,-66),(37,-75),(52,-69),(55,-59),(46,-62),(34,-64),(15,-53)],metal,(59,95,103),2)
        elif key=="axe":P([(23,-55),(16,-73),(29,-79),(49,-65),(39,-45),(31,-48)],metal,(59,95,103),2)
        elif key=="shovel":P([(22,-50),(23,-69),(39,-85),(52,-72),(47,-55),(35,-46)],metal,(59,95,103),2)
        else:
            P([(6,-18),(18,-8),(24,-14),(13,-24)],(123,135,130),(72,86,88),2)
            P([(13,-20),(25,-13),(59,-69),(59,-82),(47,-77)],metal,(59,95,103),2)
            sp.line([(22,-21),(54,-72)],(196,226,210),3)
    elif key=="bow":
        sp.line([(-16,-4),(3,-23),(9,-44),(5,-66),(-16,-87)],(103,76,48),8)
        sp.line([(-13,-5),(-13,-85)],(218,209,169),2)
        sp.line([(-24,-45),(20,-45)],(153,125,89),3)
        P([(20,-45),(12,-51),(12,-39)],(151,179,178))
    elif key=="fishing_rod":
        sp.line([(-36,0),(17,-72),(40,-78)],(149,109,75),7)
        sp.line([(41,-78),(48,-23)],(209,222,206),1)
        B(43,-24,10,11,(217,104,91),2);R(46,-24,4,7,(230,218,195))
    elif key=="bucket":
        P([(-30,-38),(30,-38),(22,0),(-22,0)],(153,177,179),(67,97,106),2)
        P([(-26,-37),(26,-37),(18,-29),(-18,-29)],(75,107,113))
        if state:R(-19,-35,39,6,(99,177,198))
        sp.line([(-30,-32),(-40,-47),(-21,-60),(19,-60),(39,-45),(28,-32)],(122,145,147),3)
    elif key=="apple":
        B(-19,-32,38,32,(209,100,85),4,173);R(-16,-27,12,5,(242,150,116))
        B(-3,-40,7,10,(108,88,56),1);P([(3,-39),(17,-45),(16,-34)],(115,171,92))
    elif key=="carrot":
        P([(-16,-42),(17,-42),(5,-4),(-4,0)],(223,142,72),(129,83,53),2)
        P([(-3,-40),(-17,-62),(-7,-61),(1,-49),(5,-66),(15,-62),(9,-42)],(112,157,78))
        R(-11,-29,14,3,(192,110,51))
    elif key in ("flower","reeds"):
        if key=="flower":
            sp.line([(0,0),(0,-44)],(93,151,86),5);P([(0,-17),(-18,-27),(-6,-9)],(120,179,96))
            for xx,yy in [(-16,-51),(1,-51),(-8,-64),(-8,-38)]:B(xx,yy,15,14,(207,128,153),2)
            B(-6,-50,11,11,(240,193,87),2)
        else:
            for j,xx in enumerate((-14,-4,8)):B(xx,-73-j*6,7,73+j*6,(115,171,90),2,177+j)
    elif key in ("log","plank","tree"):
        if key=="plank":
            B(-45,-18,90,18,(177,133,86),8,178);R(-41,-9,78,2,(128,94,59))
        elif key=="log":
            B(-24,-45,48,45,(127,95,69),9,179)
            P([(-24,-45),(-15,-54),(33,-54),(24,-45)],(202,160,102),(105,83,49))
        else:
            B(-12,-105,24,105,(130,96,61),6,180)
            for xx,yy,siz in [(-58,-118,52),(-11,-118,63),(39,-106,46),(-32,-155,52),(12,-165,51),(26,-145,54),(-42,-131,48)]:
                B(xx,yy,siz,siz,(110,157,86),12,181+int(xx))
    elif key=="portal":
        for yy in range(-154,0,28):
            B(-47,yy,24,min(28,-yy),(79,91,115),6,188+int(yy))
            B(25,yy,24,min(28,-yy),(79,91,115),6,189+int(yy))
        for xx in (-23,1):B(xx,-154,24,24,(79,91,115),6,190+xx);B(xx,-25,24,25,(79,91,115),6,191+xx)
        R(-23,-130,48,104,(102,92,150) if state else (35,49,67))
        if state:
            for j in range(10):
                yy=-127+((j*17+t*35)%99);xx=-18+((j*9+round(t*7))%36)
                R(xx,yy,4,5,(181,159,214))
    elif key=="spark_crate":
        B(-32,-65,64,65,(168,104,72),9,197)
        for yy in (-55,-17):R(-32,yy,64,8,(75,99,97))
        P([(-12,-44),(0,-56),(12,-44),(0,-24)],(233,191,87),(90,84,60),2)
        R(-2,-42,4,8,(76,89,81))
    elif key=="gate":
        for xx in (-43,37): B(xx,-116,13,116,(101,123,123),4,198+xx)
        B(-43,-116,93,12,(144,161,154),5)
        drop=75 if state else 0
        for xx in (-24,-6,12,30): B(xx,-102+drop,6,96-drop,(117,145,137),2)
    elif key=="lever":
        B(-22,-12,44,12,(105,124,119),3,199)
        end=(-18,-57) if state else (18,-57)
        sp.line([(0,-11),end],(145,167,158),8);B(end[0]-7,end[1]-7,14,14,(224,161,82),3)
    return key

