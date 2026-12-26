"""Native portrait rig, carried objects and planted-foot tracking."""
import math
from render import pose,segment,smooth,lerp

def tint(c,s):return tuple(max(0,min(255,int(v*s))) for v in c)
def at(track,t):
 a,b,u=segment(track,t);return tuple(lerp(x,y,smooth(u)) for x,y in zip(a[1:],b[1:]))
def xy(tr,t):
 a,b,u=segment(tr,t);x=lerp(a[1],b[1],u if abs(a[1]-b[1])>38 else smooth(u));y=lerp(a[2],b[2],u)
 return x,y
def pixline(d,pts,fill,w):
 d.line(pts,fill=fill,width=w,joint='curve')
 for x,y in pts:d.ellipse((x-w/2,y-w/2,x+w/2,y+w/2),fill=fill)
def actor(d,tr,t,cam,color,accent,shape,hold=None):
 a,b,u=segment(tr,t);x,y=xy(tr,t);y-=cam
 state=a[3];face=a[4] if u<.91 else b[4]
 if state=='climb':
  q=math.sin(t*math.tau*1.25)
  p=[(0,-40),(0,-70),(0,-85),(-17,-77),(-24,-83-14*q),(17,-77),(24,-83+14*q),(-15,-22),(-20,-6+12*q),(15,-22),(20,-6-12*q)]
 else:
  p0=pose(state,t);p1=pose(b[3],t);w=min(.20,max(.04,b[0]-a[0]));f=smooth(max(0,min(1,(t-b[0]+w)/w)));p=[(lerp(q[0],r[0],f),lerp(q[1],r[1],f)) for q,r in zip(p0,p1)]
 # original slender limbs keep consistent lengths, with shadow edge and highlights.
 scale=1.10
 pts=[(x+xx*scale*(face if state!='climb' else 1),y+yy*scale) for xx,yy in p]
 hip,s,h,e1,h1,e2,h2,k1,f1,k2,f2=pts
 if state in ('walk','run') and a[2]==b[2]:
  stride=48 if state=='run' else 33
  phase=(x*face/stride)%1
  def foot(ph):
   ph%=1
   if ph<.5:return (x+face*(stride/2-2*stride*ph),y)
   q=(ph-.5)*2
   return (x+face*(-stride/2+stride*smooth(q)),y-math.sin(q*math.pi)*(11 if state=='run' else 8))
  f1,f2=foot(phase),foot(phase+.5)
  k1=((hip[0]+f1[0])/2+face*10,(hip[1]+f1[1])/2);k2=((hip[0]+f2[0])/2+face*10,(hip[1]+f2[1])/2)
 if hold is not None:
  h2=hold;e2=((s[0]+h2[0])/2-face*3,(s[1]+h2[1])/2-7)
 dark=tint(color,.55); outline='#16282e'
 if state!='climb':
  yy=y+2
  if abs(y+cam-460)<2 or abs(y+cam-850)<2 or abs(y+cam-1300)<2:d.ellipse((x-25,yy-3,x+25,yy+5),fill='#263238')
 for points,c,w in [((hip,k1,f1),dark,8),((s,e1,h1),dark,7),((hip,s),color,10),((hip,k2,f2),color,8),((s,e2,h2),color,8)]:
  pixline(d,points,outline,w+3);pixline(d,points,c,w)
 for xx,yy in (h1,h2):d.ellipse((xx-4,yy-4,xx+4,yy+4),fill=tint(color,1.22),outline=outline,width=1)
 # Fully original character head silhouettes; avoid recognizable game avatars.
 hx,hy=h;rad=16 if shape=='amber' else 15
 if shape=='amber':
  pp=[(hx-14,hy-11),(hx-5,hy-18),(hx+10,hy-15),(hx+17,hy),(hx+9,hy+15),(hx-10,hy+15),(hx-16,hy+4)]
  d.polygon(pp,fill=color,outline=outline,width=3);pixline(d,[(hx-10,hy-9),(hx-3,hy-14),(hx+8,hy-11)],tint(color,1.3),3)
 else:
  d.rounded_rectangle((hx-rad,hy-rad,hx+rad,hy+rad),radius=10,fill=color,outline=outline,width=3)
  d.arc((hx-rad+4,hy-rad+3,hx+rad-4,hy+rad-4),200,300,fill=tint(color,1.28),width=2)
 d.rounded_rectangle((hx-10,hy-5,hx+10,hy+5),radius=3,fill='#16313a')
 ey=4 if state=='surprise' else 3
 d.rectangle((hx-6,hy-ey,hx-3,hy+ey),fill='#f2ead3');d.rectangle((hx+3,hy-ey,hx+6,hy+ey),fill='#f2ead3')
 # Shoulder scarf distinguishes the two and trails movement.
 pixline(d,[(s[0]-6,s[1]+3),(s[0]+7,s[1]+3),(s[0]-face*(15+abs(math.sin(t*9))*5),s[1]+12)],accent,4)
 return h2

