#!/usr/bin/env python3
"""Original local keyframe renderer, no network/API. Python, Pillow, NumPy, ffmpeg."""
import argparse, json, math, random, shutil, subprocess, tempfile, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor
import numpy as np

W,H=360,640
FLOOR=418
def rgb(c):
    return ImageColor.getrgb(c)
def shade(c,k): return tuple(min(255,max(0,round(x*k))) for x in c)
def lerp(a,b,u): return a+(b-a)*u
def smooth(u): return u*u*(3-2*u)
def segment(track,t):
    if t<=track[0][0]: return track[0],track[0],0
    for a,b in zip(track,track[1:]):
        if t<=b[0]:
            return a,b,(t-a[0])/(b[0]-a[0])
    return track[-1],track[-1],0
def at(track,t,sm=False):
    a,b,u=segment(track,t)
    if sm: u=smooth(u)
    return [lerp(x,y,u) for x,y in zip(a[1:],b[1:])]

# Each point relative to a ground root, right-facing. Torso, limbs and head share pivots.
# Pelvis, shoulder, head, rear elbow/hand, front elbow/hand, rear knee/foot, front knee/foot
def pose(p,t):
    base=[(0,-40),(0,-70),(0,-85),(-12,-58),(-13,-42),(12,-58),(13,-42),(-10,-20),(-13,0),(10,-20),(13,0)]
    def make(values):
        return [values.get(i,v) for i,v in enumerate(base)]
    if p in ('walk','run'):
        speed=1.8 if p=='walk' else 2.5
        a=math.sin(t*2*math.pi*speed); b=math.cos(t*2*math.pi*speed)
        q=19 if p=='walk' else 27; lean=6 if p=='walk' else 13
        # approximate cyclic stance: floor-clamped planted half, swing half raised
        return make({0:(0,-39-abs(b)*2),1:(lean,-68-abs(b)*2),2:(lean+2,-82-abs(b)*2),3:(lean-9-9*a,-55),4:(lean-10-18*a,-43+5*abs(a)),5:(lean+9+9*a,-55),6:(lean+10+18*a,-43+5*abs(a)),7:(-a*q*.55,-22),8:(-a*q,-max(0,-b)*12),9:(a*q*.55,-22),10:(a*q,-max(0,b)*12)})
    if p=='reach': return make({1:(8,-68),2:(12,-82),3:(-7,-54),4:(-15,-38),5:(24,-64),6:(42,-49),9:(14,-21),10:(20,0)})
    if p=='hold': return make({1:(4,-69),2:(7,-84),3:(-7,-52),4:(19,-50),5:(17,-56),6:(24,-49)})
    if p=='crouch': return make({0:(-4,-26),1:(8,-55),2:(13,-69),3:(-12,-39),4:(-19,-28),5:(18,-42),6:(22,-29),7:(-17,-16),8:(-18,0),9:(20,-17),10:(23,0)})
    if p=='jump': return make({0:(1,-43),1:(13,-75),2:(16,-89),3:(-7,-77),4:(-18,-85),5:(23,-87),6:(31,-102),7:(-14,-19),8:(-29,-8),9:(20,-23),10:(22,-4)})
    if p=='surprise': return make({0:(-4,-40),1:(-10,-69),2:(-13,-84),3:(-22,-59),4:(-27,-76),5:(10,-61),6:(25,-73),7:(-15,-18),8:(-19,0),9:(9,-21),10:(17,0)})
    if p=='cheer': return make({3:(-15,-83),4:(-25,-101),5:(18,-83),6:(26,-101),2:(0,-87)})
    if p=='fall':return [(0,-11),(-28,-15),(-44,-15),(-31,-30),(-40,-40),(-19,-3),(-31,0),(14,-10),(30,0),(11,-22),(27,-24)]
    return base

def actor_at(actor,t):
    a,b,u=segment(actor['track'],t)
    x,y=lerp(a[1],b[1],u),lerp(a[2],b[2],u)
    # pose transitions occupy last portion of a key interval, not entire action
    blend=smooth(max(0,min(1,(t-(b[0]-min(.28,max(.01,b[0]-a[0]))))/min(.28,max(.01,b[0]-a[0]))))) if b[0]!=a[0] else 0
    ps1,ps2=pose(a[3],t),pose(b[3],t)
    pts=[(lerp(p[0],q[0],blend),lerp(p[1],q[1],blend)) for p,q in zip(ps1,ps2)]
    facing=a[4] if u<.93 else b[4]
    return x,y,[(x+px*facing,y+py) for px,py in pts]

def tile_field():
    # All colors/textures are procedural and original, not copied game assets.
    rng=random.Random(889)
    bg=Image.new('RGB',(1100,H)); d=ImageDraw.Draw(bg)
    for y in range(H):
        u=y/H; d.line((0,y,1100,y),fill=(int(25+18*u),int(37+36*u),int(69+35*u)))
    for i in range(45):
        x=rng.randrange(1100); y=rng.randrange(55,280)
        d.rectangle((x,y,x+rng.choice([8,16,30]),y+2),fill='#54748d')
    # distant giant stepped cliffs, quiet color
    for x in range(-40,1100,44):
        top=rng.randrange(245,337,11)
        d.rectangle((x,top,x+48,420),fill='#314d67')
        d.rectangle((x,top,x+48,top+5),fill='#42647c')
        for y in range(top+20,416,20):
            d.line((x,y,x+44,y),fill='#36556b',width=1)
    return bg

def stage():
    rng=random.Random(44)
    im=Image.new('RGBA',(1300,H),(0,0,0,0));d=ImageDraw.Draw(im)
    # tall ancient constructions with stepped pixel architecture
    for x,y in [(82,320),(335,280),(590,326),(875,280),(1100,310)]:
        for j in range(0,70,14):
            for k in range(y,418,14):
                c=rng.choice(['#33415c','#404c69','#475774'])
                d.rectangle((x+j,k,x+j+13,k+13),fill=c)
                d.line((x+j,k,x+j+12,k),fill='#5a6883')
        d.rectangle((x-10,y-9,x+82,y-1),fill='#52637d')
        d.rectangle((x+26,y+15,x+42, min(y+66,410)),fill='#20354f')
        d.rectangle((x+30,y+17,x+38,min(y+61,410)),fill='#739fa5')
    # main ground texture and strips
    for x in range(0,1300,18):
        for y in range(418,H,18):
            c=rng.choice(['#3a3551','#4a405d','#423a56','#51445e'])
            d.rectangle((x,y,x+17,y+17),fill=c)
            d.line((x+1,y+2,x+16,y+2),fill=shade(rgb(c),1.23),width=1)
            d.rectangle((x+rng.randint(2,11),y+rng.randint(4,11),x+rng.randint(12,16),y+15),fill=shade(rgb(c),.91))
        d.rectangle((x,418,x+17,425),fill=rng.choice(['#477d78','#5c9690','#50908b']))
        if rng.random()<.46:
            d.rectangle((x+5,414,x+7,418),fill='#73b4a4')
            d.rectangle((x+8,411,x+10,418),fill='#528e85')
    # pedestal markers and two original machinery fixtures; clear in foreground
    for x in (48,784):
        d.rectangle((x,394,x+52,418),fill='#61536e')
        d.rectangle((x-3,391,x+55,397),fill='#d09669')
        d.rectangle((x+7,405,x+44,409),fill='#b17969')
    for x in range(18,1300,160):
        d.rectangle((x,430,x+14,434),fill='#906b70')
    return im

BG=tile_field(); STAGE=stage()

def line(d,pts,color,width):
    pts=[(round(x),round(y)) for x,y in pts]
    d.line(pts,fill=color,width=width,joint='curve')
    r=width/2
    for x,y in pts:
        d.ellipse((int(x-r),int(y-r),int(x+r),int(y+r)),fill=color)

def draw_actor(d,a,t,cam):
    x,y,p=actor_at(a,t); p=[(px-cam,py) for px,py in p]; x-=cam
    c=rgb(a['color']); accent=rgb(a['accent']); dark=shade(c,.48)
    pelvis,shoulder,head,el1,h1,el2,h2,k1,f1,k2,f2=p
    # fixed depth shadow and layered joint silhouettes
    gap=max(0,FLOOR-y); sw=max(8,22-gap*.16)
    d.ellipse((round(x-sw),FLOOR-3,round(x+sw),FLOOR+4),fill='#26354b')
    for pts,col,wid in [( (pelvis,k1,f1),dark,7),((shoulder,el1,h1),dark,6),((pelvis,shoulder),c,9),((pelvis,k2,f2),c,7),((shoulder,el2,h2),c,6)]:
        line(d,pts,col,wid)
    for hx,hy in [h1,h2]:
        d.ellipse((hx-4,hy-4,hx+4,hy+4),fill='#e9e7cb')
    for fx,fy in [f1,f2]:
        d.rounded_rectangle((fx-4,fy-4,fx+6,fy+1),radius=2,fill=shade(c,.78))
    hx,hy=head
    # original face/mask shapes and a single luminous slit
    if a['head']=='diamond':
        d.polygon([(hx,hy-17),(hx+15,hy),(hx,hy+17),(hx-15,hy)],fill=c)
        d.line([(hx-12,hy),(hx,hy-13),(hx+12,hy)],fill=shade(c,1.25),width=2)
    else:
        d.rounded_rectangle((hx-14,hy-15,hx+14,hy+15),radius=8,fill=c)
        d.rounded_rectangle((hx-10,hy-9,hx+10,hy+6),radius=4,fill=shade(c,.8))
    d.rounded_rectangle((hx-6,hy-2,hx+6,hy+1),radius=1,fill='#273d55')
    d.rectangle((hx-4,hy-2,hx+4,hy),fill='#f8f0c8')
    sx,sy=shoulder
    line(d,[(sx-6,sy-2),(sx+5,sy-2),(sx-5+math.sin(t*6)*2,sy+10)],accent,4)

def render_frame(plan,t):
    cx=at(plan['camera'],t,True)[0]; cam=cx-W/2
    bgx=int(max(0,min(740,cam*.42+30)))
    im=BG.crop((bgx,0,bgx+W,H)); tx=int(cam)+20
    if tx>=0: im.paste(STAGE,(-int(cam),0),STAGE)
    else: im.paste(STAGE,(-int(cam),0),STAGE)
    d=ImageDraw.Draw(im)
    for actor in plan['actors']:draw_actor(d,actor,t,cam)
    x,y,a=at(plan['object'],t); x-=cam
    # luminous diamond crystal; rotate consistently using keyframes.
    for r,col in [(16,'#71586b'),(12,'#a16975'),(9,'#fcad65')]:
        d.ellipse((x-r,y-r,x+r,y+r),fill=col)
    v=[]
    for i in range(4):
        ang=math.radians(a+i*90);v.append((x+math.cos(ang)*10,y+math.sin(ang)*10))
    d.polygon(v,fill='#fff19d',outline='#ffb34e')
    d.ellipse((x-3,y-3,x+3,y+3),fill='#ffffff')
    for st,kind,wx,wy in plan.get('effects',[]):
        dt=t-st
        if dt<0 or dt>.55:continue
        px=wx-cam
        if kind=='ring':
            rr=4+dt*42;d.ellipse((px-rr,wy-rr,px+rr,wy+rr),outline='#f4d991',width=2)
        else:
            rr=8+dt*44; color='#e8b78a' if kind=='dust' else '#ffd877'
            for k in range(7):
                ang=k*2*math.pi/7+.3;xx=px+math.cos(ang)*rr; yy=wy+math.sin(ang)*rr*.6-5*dt
                d.rectangle((xx-1,yy-1,xx+2,yy+2),fill=color)
    return im

def make_audio(plan,dur,path):
    sr=44100; n=round(dur*sr); a=np.zeros(n,dtype=np.float32)
    rng=np.random.default_rng(941)
    def add(start,sig,vol):
        i=int(start*sr)
        if i>=n or i<0:return
        end=min(n,i+len(sig));a[i:end]+=sig[:end-i]*vol
    # original pentatonic motif, small percussion. No external tracks.
    beat=.41; notes=[52,55,59,62,59,55,50,54,57,59,57,54,52,55,59,64]
    def tone(freq,seconds,decay=5):
        x=np.arange(round(seconds*sr))/sr; env=np.minimum(x/.008,1)*np.exp(-decay*x)
        return (np.sin(2*np.pi*freq*x)+.22*np.sin(2*np.pi*2*freq*x))*env
    for b in range(math.ceil(dur/beat)):
        hz=440*2**((notes[b%len(notes)]-69)/12)
        add(b*beat,tone(hz,.36),.075)
        if b%2==0: add(b*beat,tone(hz/2,.30,9),.07)
        if b%4 in (1,3):
            x=np.arange(round(.065*sr))/sr
            add(b*beat,rng.normal(0,1,len(x))*np.exp(-70*x),.014)
    for st,kind in plan.get('sounds',[]):
        x=np.arange(round(.23*sr))/sr
        env=np.minimum(x/.006,1)*np.exp(-20*x)
        if kind in ('jump','whoosh','buzz'):
            f0,f1=(190,640) if kind=='jump' else ((650,150) if kind=='whoosh' else (150,230))
            phase=2*np.pi*(f0*x+(f1-f0)*x*x/(2*.23)); sig=np.sin(phase)*env
        elif kind in ('tap','thunk','pop'):
            sig=(.62*np.sin(2*np.pi*(85 if kind=='thunk' else 160)*x)+.30*rng.normal(0,1,len(x)))*env
        else: sig=(np.sin(2*np.pi*740*x)+.45*np.sin(2*np.pi*1110*x))*env
        add(st,sig,.24)
    fade=min(int(.08*sr),n//2)
    if fade: a[:fade]*=np.linspace(0,1,fade);a[-fade:]*=np.linspace(1,0,fade)
    a=np.tanh(a*1.8).astype(np.float32)
    stereo=np.stack([a,a],axis=1)
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(sr);f.writeframes((stereo*32767).astype('<i2').tobytes())

def validate(plan):
    dur=plan['duration']
    if not isinstance(dur,(int,float)) or not 0<dur<=900:raise ValueError('duration must be 0–900 seconds')
    tracks=[plan['camera'],plan['object']]+[a['track'] for a in plan['actors']]
    for track in tracks:
        if len(track)<2 or track[0][0]!=0 or track[-1][0]<dur or any(b[0]<=a[0] for a,b in zip(track,track[1:])):
            raise ValueError('each track must cover full duration, start at 0, and have increasing times')
    for a in plan['actors']:
        for k in a['track']:
            if k[3] not in ('idle','walk','run','reach','hold','crouch','jump','surprise','cheer','fall') or k[4] not in (-1,1):raise ValueError('invalid actor keyframe')
    return dur

def main():
    ap=argparse.ArgumentParser();ap.add_argument('story',type=Path);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--fps',type=int,choices=(24,30,60),default=24);ap.add_argument('--scale',type=int,choices=(1,2,3),default=2);ap.add_argument('--preview-seconds',type=float)
    args=ap.parse_args()
    if not shutil.which('ffmpeg'):raise SystemExit('ffmpeg missing')
    plan=json.loads(args.story.read_text());dur=validate(plan)
    if args.preview_seconds:dur=min(dur,args.preview_seconds)
    if dur<=0:raise ValueError('preview must be positive')
    frames=round(dur*args.fps);dur=frames/args.fps
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'music.wav';make_audio(plan,dur,wav)
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(args.fps),'-i','pipe:0','-i',str(wav),'-vf',f'scale={W*args.scale}:{H*args.scale}:flags=neighbor','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(args.output)]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(frames):
                p.stdin.write(render_frame(plan,i/args.fps).tobytes())
                if i%max(1,args.fps*5)==0:print(f'{i}/{frames}',flush=True)
            p.stdin.close()
            if p.wait()!=0:raise RuntimeError('ffmpeg render failed')
        except BaseException:
            p.kill();p.wait();raise
    print(f'Created {args.output} ({frames} frames, {dur:.2f}s)')
if __name__=='__main__': main()

