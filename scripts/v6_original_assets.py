"""Small original voxel story props, drawn entirely from geometry.
These are custom block silhouettes, not copied reference sprites or game textures.
"""
import math
from v4_assets import cube,tint
def apple(d,x,y,s=1):
    c=(221,94,76);r=9*s
    d.polygon([(x-r,y-r*.6),(x-r*.6,y-r),(x+r*.6,y-r),(x+r,y-r*.5),(x+r*.8,y+r*.65),(x,y+r),(x-r*.8,y+r*.6)],fill=c,outline='#833e39',width=max(1,round(2*s)))
    d.polygon([(x,y-r),(x+r*.6,y-r),(x+r,y-r*.5),(x+r*.8,y+r*.65),(x,y+r)],fill='#b94c41')
    d.rectangle((x-r*.6,y-r*.5,x-r*.3,y-r*.2),fill='#ffc6a2');d.line((x,y-r,x+2*s,y-r-5*s),fill='#785440',width=max(1,round(2*s)))
    d.polygon([(x,y-r-3*s),(x+9*s,y-r-7*s),(x+7*s,y-r+1*s)],fill='#7bae67')

def plank(d,x,y,w=146,h=12):
    d.polygon([(x-w/2,y),(x-w/2+10,y-7),(x+w/2+10,y-7),(x+w/2,y)],fill='#d6a36d',outline='#70503e',width=2)
    d.rectangle((x-w/2,y,x+w/2,y+h),fill='#a77448',outline='#664633',width=2)
    for i in range(4):d.line((x-w/2+5,y+3+i*2,x+w/2-5,y+3+i*2),fill='#875837',width=1)
    for xx in (x-w/2+9,x+w/2-8):d.ellipse((xx-2,y+4,xx+3,y+8),fill='#d9bea2')

def block_crate(d,x,y,s=48,c=(170,134,87),depth=11):
    cube(d,x-s/2,y-s,s,c,depth)
    d.line((x-s/2+6,y-s+6,x+s/2-6,y-6),fill=tint(c,.72),width=4)
    d.line((x+s/2-6,y-s+6,x-s/2+6,y-6),fill=tint(c,1.18),width=3)
    for xx in (x-s/2+6,x+s/2-6):
        for yy in (y-s+6,y-6):d.rectangle((xx-2,yy-2,xx+2,yy+2),fill='#e6c59b')
