"""One More! — original silent visual comedy. Local-only procedural animation."""
from pathlib import Path
import argparse, math, random, subprocess, tempfile
from PIL import Image, ImageDraw, ImageColor
import numpy as np
from render import pose, line, rgb, shade, lerp, smooth, segment, make_audio

W,H=360,640; G=485; DUR=28
C1='#ffc152'; C2='#65e0cb'
USE_IK=False
PRESS=[.35,4.55,5.25,6.07,7.15,7.55,7.95,8.35,8.75,9.15,26.9]
STOP=16.4
A=[[0,163,G,'reach',1],[.35,163,G,'reach',1],[.65,158,G,'surprise',1],[1.0,147,G,'crouch',-1],[1.7,110,G,'crouch',-1],[2.4,110,G,'hold',1],[3.0,110,G,'cheer',1],[3.6,115,G,'idle',1],[4.05,163,G,'walk',1],[4.35,163,G,'reach',1],[7.05,163,G,'reach',1],[9.22,163,G,'reach',1],[9.55,145,G,'surprise',1],[10.3,105,G,'run',-1],[11.1,75,G,'crouch',1],[12.2,68,G-8,'surprise',1],[13.3,56,G,'fall',1],[14.5,56,G,'fall',1],[15.3,83,G,'crouch',1],[16.4,90,G,'surprise',1],[17.3,116,G,'crouch',-1],[18.3,147,G,'crouch',-1],[19.1,121,G,'surprise',1],[20.2,126,G,'idle',1],[21.0,126,G,'cheer',1],[21.6,126,G,'surprise',1],[22.4,101,G,'jump',-1],[23,80,G,'crouch',1],[24,81,G,'surprise',1],[25.0,90,G,'idle',1],[25.7,123,G,'walk',1],[26.45,163,G,'reach',1],[27.0,163,G,'reach',1],[27.5,163,G,'surprise',1],[28,163,G,'reach',1]]
B=[[0,-30,G,'idle',1],[8,-30,G,'idle',1],[9.2,40,G,'walk',1],[10,56,G,'surprise',1],[11.2,49,G,'crouch',1],[12,42,G,'jump',1],[12.6,94,G-72,'jump',1],[13.3,135,G,'crouch',1],[14,141,G,'idle',1],[15.2,163,G,'walk',1],[15.75,163,G,'reach',1],[16.5,163,G,'reach',1],[17,162,G,'crouch',-1],[18.0,166,G,'crouch',-1],[19.1,163,G,'idle',-1],[20.2,169,G,'cheer',1],[21.2,169,G,'surprise',1],[22.1,148,G-50,'jump',-1],[22.6,56,G,'crouch',1],[23.7,50,G,'surprise',1],[24.7,50,G,'idle',1],[25.5,85,G,'walk',1],[26.2,118,G,'reach',1],[27.2,118,G,'surprise',1],[28,118,G,'surprise',1]]
# Friend pulls red emergency switch; proprietary characters are not used.
def kactor(track,t,color,accent,head,d,pressed=False,pull=False,phase_origin=0):
    a,b,u=segment(track,t); x=lerp(a[1],b[1],smooth(u) if abs(b[1]-a[1])<40 else u); y=lerp(a[2],b[2],u)
    p0,p1=pose(a[3],t),pose(b[3],t); w=min(.3,max(.04,b[0]-a[0])); q=smooth(max(0,min(1,(t-(b[0]-w))/w))) if b[0]!=a[0] else 0
    f=a[4] if u<.9 else b[4]
    pts=[(x+f*lerp(i[0],j[0],q)*1.1,y+lerp(i[1],j[1],q)*1.1) for i,j in zip(p0,p1)]
    hip,s,h,e1,hand1,e2,hand2,k1,f1,k2,f2=pts
    if USE_IK and a[3] in ('walk','run') and y>=G-1:
        stride=27 if a[3]=='walk' else 38
        phase=((x+phase_origin)*f/(2*stride))%1
        def foot(ph):
            ph=ph%1
            if ph<.5:return (x+f*(stride/2-2*stride*ph),G)
            u=(ph-.5)*2
            return (x+f*(-stride/2+stride*smooth(u)),G-math.sin(math.pi*u)*(9 if a[3]=='walk' else 14))
        def knee(ft):
            dx=ft[0]-hip[0];dy=ft[1]-hip[1];length=max(.1,math.hypot(dx,dy));distance=min(50,length)
            mid=(hip[0]+dx*.50,hip[1]+dy*.50); bend=math.sqrt(max(0,26*26-(distance*.5)**2))
            return (mid[0]+f*bend*dy/length,mid[1]-f*bend*dx/length)
        f1,f2=foot(phase),foot(phase+.5);k1,k2=knee(f1),knee(f2)
    if pressed:
        hand2=(210,428);e2=((s[0]+hand2[0])/2+5,(s[1]+hand2[1])/2-3)
    elif track is A and a[3]=='reach' and any(abs(t-p)<.35 for p in PRESS):
        dist=min(abs(t-p) for p in PRESS); retract=min(1,dist/.3)
        hand2=(210-19*retract,428+6*retract);e2=((s[0]+hand2[0])/2+4,(s[1]+hand2[1])/2-4)
    if pull:
        hand2=(206,452);e2=((s[0]+hand2[0])/2+4,(s[1]+hand2[1])/2)
    c=rgb(color); dark=shade(c,.52)
    d.ellipse((x-20,G-1,x+20,G+5),fill='#192331')
    for pp,cc,ww in [((hip,k1,f1),dark,8),((s,e1,hand1),dark,7),((hip,s),c,11),((hip,k2,f2),c,8),((s,e2,hand2),c,7)]:
        line(d,pp,cc,ww)
    for xx,yy in (f1,f2):
        d.rounded_rectangle((xx-6,yy-5,xx+7,yy+1),radius=2,fill=shade(c,.8))
    for xx,yy in (hand1,hand2): d.ellipse((xx-4,yy-4,xx+4,yy+4),fill='#f6f3d7')
    hx,hy=h
    if head=='diamond':
        d.polygon([(hx,hy-20),(hx+18,hy),(hx,hy+20),(hx-18,hy)],fill=c)
        d.line((hx-14,hy,hx,hy-16,hx+14,hy),fill=shade(c,1.2),width=2)
    else: d.rounded_rectangle((hx-17,hy-18,hx+17,hy+18),radius=10,fill=c)
    d.rounded_rectangle((hx-9,hy-5,hx+9,hy+5),radius=4,fill='#27394d')
    e=3 if a[3]=='surprise' else 2
    for ex in (-4,4):d.rounded_rectangle((hx+ex-1,hy-e,hx+ex+1,hy+e),radius=1,fill='#f8edb6')
    sx,sy=s; line(d,[(sx-6,sy-3),(sx+6,sy-3),(sx-6*f+3*math.sin(t*9),sy+12)],rgb(accent),5)
    return hand2

def backdrop():
    im=Image.new('RGB',(W,H)); d=ImageDraw.Draw(im);rng=random.Random(74)
    for y in range(H):
        u=y/H;d.line((0,y,W,y),fill=(int(18+12*u),int(31+21*u),int(58+25*u)))
    # subway workshop with distant architecture, recessed lighting and foliage.
    for x in range(-20,W+35,32):
        y0=252+rng.randrange(-28,25,4)
        d.rectangle((x,y0,x+30,G),fill=rng.choice(['#253d54','#2b4358','#2b3e56']))
        d.rectangle((x,y0,x+30,y0+4),fill='#3e5870')
        if x%3:
            d.rounded_rectangle((x+8,y0+20,x+23,y0+100),radius=4,fill='#142e47')
            d.rectangle((x+11,y0+28,x+20,y0+77),fill='#3d6074')
    for x in (26,120,316):
        d.rectangle((x,132,x+6,G-18),fill='#384d68')
        d.rectangle((x-4,134,x+10,139),fill='#6a7990')
        d.rectangle((x-5,282,x+11,289),fill='#bda276')
    d.rectangle((0,210,W,220),fill='#283e58')
    d.rectangle((0,221,W,223),fill='#486880')
    for x in range(4,W,44):
        d.rectangle((x,225,x+18,228),fill='#4e7c91')
    # Floor: varied pixel tiles, pipes and illuminated grating below action.
    for j in range(G,H,20):
        for x in range(0,W,20):
            c=rng.choice(['#263d51','#35465a','#3c5061','#2d4357']);d.rectangle((x,j,x+19,j+19),fill=c)
            d.line((x+1,j+1,x+18,j+1),fill=shade(rgb(c),1.24))
    d.rectangle((0,G,W,G+4),fill='#719ea0');d.rectangle((0,G+5,W,G+10),fill='#426b73')
    d.rectangle((0,G+45,W,G+50),fill='#6e655b')
    for x in range(6,W,28): d.rectangle((x,G+46,x+12,G+48),fill='#b9a16e')
    # top atmospheric stars / dust
    for _ in range(60):
        x=rng.randrange(W);y=rng.randrange(60,195);d.point((x,y),fill=rng.choice(['#5c8195','#406477','#8ca9a6']))
    return im
BG=backdrop()
def orb(d,x,y,r,t,ang=0):
    # glowing faceted candy; pixel specular highlights
    r=max(2,r);d.ellipse((x-r-3,y-r-3,x+r+3,y+r+3),fill='#5f6576')
    d.ellipse((x-r,y-r,x+r,y+r),fill='#df8f50')
    points=[(x+math.cos(ang+i*math.pi/3)*r*.94,y+math.sin(ang+i*math.pi/3)*r*.94) for i in range(6)]
    d.polygon(points,fill='#ffc05c',outline='#f8df91')
    d.polygon([(x-r*.55,y-r*.45),(x+r*.25,y-r*.7),(x+r*.45,y-r*.25),(x-r*.1,y-r*.03)],fill='#fff0ae')
    if r>=8:d.rectangle((x-2,y-2,x+1,y+1),fill='#fffbd4')
def getballs():
    rng=random.Random(7);lst=[]
    # deliberate increasing rhythm; many orbs burst and stack across floor.
    for j,st in enumerate([.68,4.85,5.55,6.37,7.45,7.85,8.25,8.65,9.05]+[9.6+i*.13 for i in range(28)]):
        r=rng.uniform(6,10); vx=rng.uniform(45,135);level=0 if j<12 else rng.randrange(0,4)
        target=max(r+4,201-vx*1.4);yt=G-r-level*r*1.45
        lst.append((st,r,target,yt,rng.uniform(19,45),rng.random()*math.tau,j))
    return lst
BALLS=getballs()
def ball_pos(ball,t):
    st,r,tx,ty,amp,phase,j=ball
    dt=t-st
    if dt<0:return None
    # first object captured by amber hero after a clear bounce.
    if j==0:
        if t<1.65:
            u=min(1,dt/.97);return (lerp(210,110,smooth(u)),lerp(456,G-r,u)-math.sin(u*math.pi*2.3)**2*25*(1-u),r)
        if t<3.2:
            return (132,431-12*math.sin(max(0,t-1.65)*math.pi/2),r)
        if t<STOP:return (124,G-r,r)
    if t>=STOP:
        startx,starty=(124,G-r) if j==0 else (tx,ty)
        u=max(0,min(1,(t-STOP-j*.023)/1.5))
        if u>=1:return None
        return (lerp(startx,210,smooth(u)),lerp(starty,455,smooth(u))-22*math.sin(u*math.pi),r*(1-.45*u))
    u=min(1,dt/1.45)
    x=lerp(210,tx,smooth(u));y=lerp(455,ty,u)-abs(math.sin(u*math.pi*3))*amp*(1-u)
    return x,y,r

def machine(d,t):
    busy=9.4<t<13.3
    pulse=sum(math.exp(-abs(t-p)*13) for p in PRESS)
    shake=math.sin(t*65)*2.4 if busy else 0
    x=205+shake;dy=-1.5*math.sin(t*35) if busy else 0
    swell=1+(.05*math.sin(t*12) if 21.2<t<22.2 else 0)
    def box(coords,c,outline=None,r=0):
        a,b,cc,dd=coords;xx=(a+x,b+dy,cc+x,dd+dy)
        if r:d.rounded_rectangle(xx,radius=r,fill=c,outline=outline,width=2)
        else:d.rectangle(xx,fill=c,outline=outline,width=1)
    # large retro machine with visible glass reservoir, pipes, button and chute.
    box((8,309,117,485),'#142536',r=12)
    box((0,301,109,477),'#40536d','#94aab0',8)
    box((8,309,101,366),'#1c354c','#759397',7)
    box((15,315,94,360),'#344f64',r=4)
    # transparent storage chamber feedback (orbs grow, emergency shrinks)
    amount=1 if t<4.5 else min(10,int((t-4.5)*2.2)+1) if t<STOP else max(0,int(10-(t-STOP)*8))
    for j in range(amount):
        ox=x+24+(j%4)*17;oy=352-(j//4)*13
        orb(d,ox,oy,5,t,.24*j)
    # progress LEDs and little warning display (icons, no text)
    box((12,373,97,393),'#192c42',r=3)
    for j in range(7):
        fill='#ffb35b' if busy or j<min(7,amount) else '#405768'
        box((17+j*11,379,24+j*11,387),fill,r=1)
    box((12,399,97,472),'#2c4059',r=5)
    # chute oriented to the left. Dark opening and bright rim.
    box((1,442,52,473),'#bb9368','#e9c28b',4)
    box((1,447,44,467),'#102837',r=2)
    d.rectangle((x-6,447+dy,x+7,468+dy),fill='#102837')
    # big button external with compression at exact press cue.
    d.ellipse((x-8,415+dy,x+18,441+dy),fill='#203346',outline='#d1b18b',width=2)
    r=8-min(3,pulse*2);c='#ffd18a' if pulse>.25 else '#ef805a'
    d.ellipse((x+5-r,428+dy-r,x+5+r,428+dy+r),fill=c,outline='#f9d895',width=1)
    # emergency switch below button at right edge of chute
    box((0,479,104,484),'#af8870')
    # emergency handle on front-left
    d.line((x+4,458,x-1 if t>=STOP and t<20 else x+1,451 if t<STOP or t>=20 else 464),fill='#f37b76',width=4)
    d.ellipse((x-6,447 if t<STOP or t>=20 else 459,x+4,455 if t<STOP or t>=20 else 467),fill='#e85d78')
    # side panel bolts
    for i,j in [(15,307),(96,307),(15,474),(96,474)]:d.rectangle((x+i,j,x+i+3,j+3),fill='#9eafb3')

def frame(t):
    im=BG.copy();d=ImageDraw.Draw(im)
    machine(d,t)
    # zoom composition not intrusive. Characters run in safe middle zone.
    press=any(abs(t-p)<.13 for p in PRESS)
    ha=kactor(A,t,C1,'#ed7688','diamond',d,pressed=press)
    hb=kactor(B,t,C2,'#759fe5','round',d,pull=16.15<t<16.72)
    for ball in BALLS:
        p=ball_pos(ball,t)
        if p is None:continue
        x,y,r=p
        if ball[-1]==0 and 1.72<t<3.05:
            x,y=ha
        orb(d,x,y,r,t,(t-ball[0])*4)
    # active suction streaks and machine tremor
    if STOP<t<19.0:
        for i in range(9):
            u=(t*1.7+i/9)%1
            x=32+u*176; y=459+math.sin(i*1.8+t*7)*(1-u)*34
            d.line((x-14*(1-u),y,x,y-2),fill='#88d8d2',width=2)
    # after relief, over-sized orb bounces out, causing funny payoff
    if 21.75<t<25.55:
        u=max(0,min(1,(t-21.75)/1.25)); x=lerp(238,136,smooth(u));y=lerp(414,449,u)-math.sin(u*math.pi)*102
        if t>=23:
            q=min(1,(t-23)/1.5);x=lerp(136,10,q);y=449-abs(math.sin(q*2*math.pi))*27*(1-q)
        r=lerp(9,37,smooth(min(1,(t-21.75)/.4)));orb(d,x,y,r,t,t*5)
    # small spark and action emphasis on selected exact events
    for st,x,y,kind in [(p,210,428,'tap') for p in PRESS]+[(9.6,210,452,'flash'),(13.2,72,G-25,'pop'),(16.4,206,452,'flash'),(19,210,450,'pop'),(22.3,213,394,'flash'),(23,136,449,'pop')]:
        dt=t-st
        if 0<=dt<.27:
            rr=5+dt*(110 if kind=='flash' else 52)
            for j in range(6):
                ang=(j/6)*math.tau; xx=x+math.cos(ang)*rr; yy=y+math.sin(ang)*rr
                d.line((xx,yy,xx+math.cos(ang)*5,yy+math.sin(ang)*5),fill='#ffe9a1',width=2)
    # Visual punctuation: alert icon above machine while activated (without words).
    if 9.55<t<12.7:
        col='#f49a75' if int(t*5)%2 else '#ffe4a0'
        d.polygon([(258,267),(270,287),(246,287)],fill=col)
        d.rectangle((257,273,259,280),fill='#283c4f');d.rectangle((257,283,259,284),fill='#283c4f')
    # Subtle push-in around escalating surprise; maintain both subjects in frame.
    zoom=1+0.05*math.sin(math.pi*max(0,min(1,(t-9)/4))) if 9<t<13 else 1
    if zoom>1:
        zw,zh=int(W/zoom),int(H/zoom);left=(W-zw)//2;top=int((H-zh)*.57)
        im=im.crop((left,top,left+zw,top+zh)).resize((W,H),Image.Resampling.NEAREST)
    return im

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--fps',type=int,default=30,choices=[24,30]);args=ap.parse_args()
    sounds=[[x,'tap'] for x in PRESS]+[[.68,'pop'],[1.65,'catch'],[3.0,'chime'],[4.85,'pop'],[5.55,'pop'],[6.37,'pop'],[7.45,'pop'],[7.85,'pop'],[8.25,'pop'],[8.65,'pop'],[9.05,'pop'],[9.6,'buzz']]+[[9.6+i*.26,'pop'] for i in range(14)]+[[13.3,'thunk'],[16.4,'catch'],[17,'whoosh'],[18,'whoosh'],[19,'chime'],[21.6,'buzz'],[21.9,'jump'],[22.65,'thunk'],[23.1,'pop'],[26.9,'tap'],[27.5,'buzz']]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav=Path(tmp)/'score.wav';make_audio({'sounds':sounds},DUR,wav)
        cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-r',str(args.fps),'-i','pipe:0','-i',str(wav),'-vf','scale=720:1280:flags=neighbor','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-shortest','-movflags','+faststart',str(args.output)]
        enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(DUR*args.fps):enc.stdin.write(frame(i/args.fps).tobytes())
            enc.stdin.close()
            if enc.wait()!=0:raise RuntimeError('encode failed')
        except BaseException: enc.kill();enc.wait();raise
if __name__=='__main__':main()
