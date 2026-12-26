"""Readable 9:16 camera. Fit the visually relevant cast, not the whole empty stage."""
from dataclasses import dataclass
import math
@dataclass(frozen=True)
class Box:
 x0:float;y0:float;x1:float;y1:float
 def w(self):return self.x1-self.x0
 def h(self):return self.y1-self.y0
def clamp(v,a,b):return min(b,max(a,v))
def frame(boxes,world_w=640,world_h=1138,preferred_width=430,margin=18,ratio=9/16,center_hint=None):
 """Return integer crop and explicit fit result. Caller may designate a detail
 shot with one relevant object only; never silently clip named group members."""
 if not boxes:raise ValueError('Name a subject before framing')
 x0=min(b.x0 for b in boxes);x1=max(b.x1 for b in boxes);y0=min(b.y0 for b in boxes);y1=max(b.y1 for b in boxes)
 if x0<0 or y0<0 or x1>world_w or y1>world_h:raise ValueError('Subject outside the authored stage')
 maxw=min(world_w,world_h*ratio)
 width=min(maxw,max(preferred_width,x1-x0+2*margin,(y1-y0+margin*2)*ratio))
 h=width/ratio
 mx,my=(center_hint if center_hint is not None else ((x0+x1)/2,(y0+y1)/2))
 # keep every subject and target in view; prioritize containment over crop suggestion
 left_min=max(0,x1+margin-width);left_max=min(world_w-width,x0-margin)
 if left_min<=left_max:left=clamp(mx-width/2,left_min,left_max)
 else:left=clamp((x0+x1-width)/2,0,world_w-width)
 top_min=max(0,y1+margin-h);top_max=min(world_h-h,y0-margin)
 if top_min<=top_max:top=clamp(my-h/2,top_min,top_max)
 else:top=clamp((y0+y1-h)/2,0,world_h-h)
 crop=(math.floor(left),math.floor(top),min(world_w,math.ceil(left+width)),min(world_h,math.ceil(top+h)))
 fit=all(crop[0]<=b.x0 and crop[1]<=b.y0 and crop[2]>=b.x1 and crop[3]>=b.y1 for b in boxes)
 return crop,fit
def apply(im,boxes,preferred_width=430,margin=18,center_hint=None,out=(720,1280)):
 crop,ok=frame(boxes,*im.size,preferred_width=preferred_width,margin=margin,center_hint=center_hint)
 if not ok:raise ValueError('Cannot fit required subjects; restage instead of cropping one out')
 from PIL import Image
 return im.crop(crop).resize(out,Image.Resampling.LANCZOS)
