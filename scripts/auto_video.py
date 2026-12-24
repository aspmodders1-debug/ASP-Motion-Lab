"""No-prompt original short generator. Seeded story grammar + local renderer; no AI APIs."""
import argparse, json, math, random, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageColor
import numpy as np
import one_more as om
import block_adventure as adventure
import story_library as library
from voxel_world import PROFILES, build_world, frame_world
from render import lerp, smooth, segment, rgb, shade, pose
W,H,G=360,640,485
FPS=30
LEGACY_MODES=('block-adventure','portal','lift','machine','chase')
MODES=LEGACY_MODES+library.MECHANICS
WORLDS=('moon garden','copper ruins','ice cavern','neon workshop','forest shrine','coral station')
PALETTES=[
 ('#172538','#334c63','#557c84','#83c6ac','#ffba59','#6ce3d3'),
 ('#211b3c','#483b63','#665878','#c093b8','#f8d074','#a5d8f2'),
 ('#12334a','#24566b','#6a9eaf','#b4eff2','#ff9a67','#e4d474'),
 ('#12251f','#244a42','#3f6e58','#87b779','#f5c66b','#79d4de'),
 ('#292033','#5b3e4c','#8c6263','#e0ab85','#ffe18d','#a8d5c5'),
 ('#1e233c','#354967','#5d6a8b','#947abd','#e6d56d','#83caff')]
FOREGROUNDS=['#dbe8e1','#f6e1bb','#d0f4fd']
def scene_world(seed,world,pal):
    r=random.Random(seed);base,wall,edge,accent,*_=pal; b=rgb(base);w=rgb(wall);im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
    for y in range(H):
        k=y/H*.16;d.line((0,y,W,y),fill=tuple(round(lerp(c,z,k)) for c,z in zip(b,w)))
    # Distinct procedural silhouettes per world, each seeded layout.
    if world=='moon garden':
        d.ellipse((225,77,290,142),fill=shade(rgb(edge),.8))
        for _ in range(80):
            x=r.randrange(W);y=r.randrange(60,300);d.rectangle((x,y,x+r.choice([0,1]),y),fill=shade(rgb(accent),.68))
        for x in range(-10,390,35):
            y=r.randrange(245,345,9);d.polygon([(x,G),(x+11,y),(x+25,y+35),(x+47,G)],fill=wall)
    elif world=='forest shrine':
        for x in range(-30,390,54):
            h=r.randrange(110,210);top=G-h;d.rectangle((x+20,top,x+29,G),fill=wall)
            for j in range(4):
                d.polygon([(x+24,top-30-j*13),(x-2-j*4,top+26-j*8),(x+52+j*3,top+26-j*8)],fill=shade(rgb(edge),.65+j*.05))
        d.rectangle((0,333,W,339),fill=shade(rgb(wall),.9))
    elif world=='ice cavern':
        for x in range(-15,390,25):
            h=r.randrange(45,130);d.polygon([(x,132),(x+24,132),(x+13,132+h)],fill=shade(rgb(edge),.62))
            d.polygon([(x,G),(x+16,G-h),(x+28,G)],fill=wall)
    elif world=='coral station':
        for x in range(-15,390,50):
            top=r.randrange(250,390);d.rectangle((x+18,top,x+25,G),fill=wall);d.ellipse((x+4,top-17,x+39,top+13),fill=shade(rgb(edge),.8))
        for _ in range(24):
            x=r.randrange(W);y=r.randrange(90,440);rr=r.randrange(2,8);d.ellipse((x-rr,y-rr,x+rr,y+rr),outline=shade(rgb(accent),.7))
    else:
        for x in range(-24,390,34):
            top=230+r.randrange(0,110,9);d.rectangle((x,top,x+30,G),fill=wall);d.rectangle((x+3,top+2,x+26,top+7),fill=edge)
            d.rectangle((x+10,top+17,x+20,top+65),fill=shade(rgb(base),.9))
            if world=='neon workshop':d.rectangle((x+9,top+21,x+21,top+23),fill=accent)
        if world=='copper ruins':
            for x in range(20,360,100):d.rectangle((x,245,x+4,G),fill=edge)
        else:
            d.rectangle((0,212,W,219),fill=wall);d.rectangle((0,219,W,221),fill=edge)
    for y in range(G,H,18):
        for x in range(0,W,18):
            c=shade(rgb(wall),r.uniform(.73,1.2));d.rectangle((x,y,x+17,y+17),fill=c);d.line((x+1,y+1,x+16,y+1),fill=shade(c,1.24))
    d.rectangle((0,G,W,G+5),fill=edge);d.rectangle((0,G+6,W,G+8),fill=accent)
    for x in range(8,W,36):d.rectangle((x,G+28,x+15,G+32),fill=shade(rgb(accent),.65))
    return im

def track_pos(tr,t):
    a,b,u=segment(tr,t);return lerp(a[1],b[1],u),lerp(a[2],b[2],u)
def prop_track(tr,t):
    a,b,u=segment(tr,t);return lerp(a[1],b[1],smooth(u)),lerp(a[2],b[2],smooth(u))
def stars(d,events,t,color):
    for st,x,y in events:
        dt=t-st
        if 0<=dt<.4:
            R=5+dt*82
            for k in range(8):
                a=k*math.pi/4+t*.3;x1=x+math.cos(a)*R;y1=y+math.sin(a)*R
                d.line((x1,y1,x1+4*math.cos(a),y1+4*math.sin(a)),fill=color,width=2)
def portal_shape(d,x,y,t,col,active=True):
    d.rounded_rectangle((x-14,y-103,x+14,y+4),radius=12,fill='#27364d',outline=col,width=3)
    if active:
        for i in range(13):
            a=t*7+i*math.tau/13
            xx=x+math.cos(a)*9;yy=y-49+math.sin(a)*44
            d.ellipse((xx-2,yy-3,xx+2,yy+3),fill=col)
def switch(d,x,y,on,color):
    d.rectangle((x-12,y-22,x+15,y),fill='#253a4a',outline='#aec6bd',width=2)
    d.line((x,y-9,x+(8 if on else -6),y-33),fill=color,width=5)
    d.ellipse((x+(4 if on else -10),y-39,x+(13 if on else 0),y-29),fill=color)
def build_portal(r):
    # Three transformations: discovery, reversing exit, then role-reversal ending.
    # Difficulty and ending branch determined by seed, with consistent time-coded contacts.
    left=112+r.randrange(0,14);right=270+r.randrange(0,14); good=r.choice([True,False])
    A=[[0,64,G,'run',1],[1.0,left-30,G,'reach',1],[1.6,left-10,G,'surprise',1],[2.0,left,G,'jump',1],[2.04,right,G,'jump',-1],[2.8,right-36,G,'crouch',-1],[3.6,right-36,G,'reach',-1],[4.5,right-4,G,'run',1],[4.55,left+4,G,'surprise',1],[5.3,left+34,G,'run',1],[7.2,right-30,G,'run',1],[8.0,right,G,'jump',1],[8.04,left,G,'jump',-1],[9.0,left-24,G,'crouch',1],[10,left-36,G,'surprise',1],[11.4,left-36,G,'idle',1],[12.4,left-8,G,'reach',1],[13.2,left+5,G,'jump',1],[13.24,right-8,G,'jump',-1],[14.1,right-43,G,'crouch',-1],[15.2,right-55,G,'reach',-1],[17,right-45,G,'surprise',-1],[18.6,right-45,G,'crouch',1],[19.4,right-45,G,'jump',1],[20.2,right-12,G,'jump',1],[20.25,left-8,G,'jump',1],[21.1,left-36,G,'crouch',1],[23,left-36,G,'idle',1],[25,left-18,G,'reach',1],[26,left-8,G,'surprise',1],[27,left-40,G,'run',-1],[28,left-55,G,'idle',1]]
    B=[[0,335,G,'idle',-1],[7.5,335,G,'idle',-1],[9.1,313,G,'walk',-1],[10.2,310,G,'surprise',-1],[11.8,310,G,'reach',1],[12.5,310,G,'hold',1],[14.5,310,G,'idle',-1],[16,310,G,'reach',-1],[17.5,298,G,'cheer',-1],[19.3,300,G,'surprise',-1],[20,right+7,G,'crouch',-1],[20.04,left+6,G,'jump',1],[21,left+38,G,'crouch',1],[22.2,left+45,G,'hold',-1],[25,left+45,G,'cheer' if good else 'surprise',-1],[28,left+45,G,'idle',-1]]
    o=[[0,105,438],[1.1,left,439],[1.15,right-6,437],[2.3,right-50,438],[3.6,right-83,450],[4.4,right,427],[4.45,left,427],[5.1,left+20,439],[7.0,right,437],[7.04,left,437],[8.3,left-8,430],[9.4,left+10,440],[10.0,left,438],[10.04,right,438],[11.6,right+15,434],[13.0,right-30,438],[15.0,right-83,440],[16.0,right-50,421],[17.5,right-30,427],[18.5,right,439],[18.54,left,439],[20.0,left+10,434],[21.8,left+56,431],[23.0,left+57,431],[24.7,left+57,431],[25.5,left+57 if good else left,430],[25.56,left+57 if good else right,430],[28,left+57 if good else right-25,438]]
    ev=[(s,x,G-47) for s,x in [(1.1,left),(1.15,right),(2,left),(2.04,right),(4.5,right),(4.55,left),(7,right),(7.04,left),(8,right),(8.04,left),(13.2,left),(13.24,right),(18.5,right),(18.54,left),(20,right),(20.04,left),(20.2,right),(20.25,left),(25.5,left),(25.56,right)]]
    title='Wrong Door!' if not good else 'Portal Delivery'
    return dict(title=title,plot='A runaway spark keeps escaping through linked portals; a second character changes the route, triggering a surprise delivery.',A=A,B=B,prop=o,events=ev,left=left,right=right,ending='delivery' if good else 'escape',sounds=[[s,'whoosh'] for s,x,y in ev]+[[3.6,'pop'],[12,'tap'],[22,'catch'],[25.5,'chime']])
def build_lift(r):
    # Lift position follows explicit path; actor standing on it follows identical heights.
    x=175+r.randrange(-8,9);high=r.randrange(290,325,5);top=high-24
    lift=[[0,x,G],[1.2,x,G],[3,x,high],[5.1,x,high],[7.2,x,G],[9,x,G],[10.8,x,top],[12.3,x,G],[14,x,G],[16,x,high],[17.1,x,high],[18.9,x,G],[22,x,G],[23.7,x,top],[27,x,top],[28,x,top]]
    A=[[0,94,G,'run',1],[.8,x-38,G,'reach',1],[1.2,x,G,'crouch',1],[3,x,high,'idle',1],[3.8,x,high,'reach',1],[5.1,x,high,'hold',1],[7.2,x,G,'crouch',1],[8.2,x-24,G,'surprise',1],[9,x,G,'crouch',1],[10.8,x,top,'surprise',1],[12.3,x,G,'crouch',1],[13.2,x-32,G,'surprise',1],[14,x,G,'crouch',1],[16,x,high,'idle',1],[17.1,x,high,'reach',1],[18.9,x,G,'crouch',1],[20,x-35,G,'cheer',1],[21.5,x,G,'idle',1],[22,x,G,'crouch',1],[23.7,x,top,'surprise',1],[25,x,top,'reach',-1],[27,x,top,'idle',-1],[28,x,top,'surprise',-1]]
    B=[[0,x+68,high,'surprise',-1],[2,x+68,high,'idle',-1],[3,x+68,high,'reach',-1],[4.5,x+45,high,'walk',-1],[5.1,x+20,high,'jump',-1],[7.2,x+20,G,'crouch',1],[8.2,x+58,G,'idle',-1],[9,x+58,G,'reach',-1],[10.8,x+58,G,'surprise',-1],[12.3,x+58,G,'cheer',-1],[14,x+28,G,'jump',-1],[16,x+28,high,'idle',-1],[17.1,x+28,high,'reach',1],[18.9,x+28,G,'crouch',1],[20,x+74,G,'cheer',-1],[21.5,x+74,G,'idle',-1],[22,x+63,G,'reach',-1],[23.7,x+63,G,'surprise',-1],[25,x+63,G,'cheer',-1],[28,x+63,G,'idle',-1]]
    o=[[0,x+75,high-100],[3,x+75,high-100],[4.2,x+32,high-52],[5.1,x+19,high-50],[7.2,x+19,G-50],[8.3,x+56,G-51],[9,x+56,G-51],[10.8,x+56,G-51],[12.3,x+56,G-51],[13.2,x+56,G-52],[14,x+28,G-50],[16,x+28,high-50],[17.1,x+32,high-50],[18.9,x+28,G-50],[20,x+70,G-50],[22,x+64,G-50],[23.7,x+63,G-50],[25,x+63,G-50],[28,x+63,G-50]]
    ev=[(1.2,x,G),(3,x,high),(7.2,x,G),(10.8,x,top),(12.3,x,G),(16,x,high),(18.9,x,G),(23.7,x,top)]
    return dict(title=r.choice(['Going Up?','Wrong Floor!','The Lift Trick']),plot='A helpful robot tries to rescue a stranded friend. An unreliable lift overshoots. The rescue succeeds, but the helper gets stuck upstairs instead.',A=A,B=B,prop=o,events=ev,lift=lift,liftx=x,high=high,sounds=[[s,'jump' if i%2==0 else 'thunk'] for i,(s,x,y) in enumerate(ev)]+[[4.2,'catch'],[20,'chime'],[22,'tap'],[25,'pop']])
def build_chase(r):
    # Combinatorial variants: different escape direction, hurdle height, catch and finale.
    direction=r.choice([-1,1]); height=r.randrange(50,82,4); ending=r.choice(['catch','bounce'])
    def flip(tr):
        return [[k[0],W-k[1] if direction<0 else k[1],k[2],k[3],k[4]*direction] if len(k)==5 else [k[0],W-k[1] if direction<0 else k[1],k[2]] for k in tr]
    A=[[0,52,G,'reach',1],[1,64,G,'surprise',1],[2,88,G,'run',1],[4,140,G,'run',1],[4.5,148,G,'crouch',1],[5.1,178,G-height,'jump',1],[5.7,202,G,'crouch',1],[7,230,G,'run',1],[8,264,G,'reach',1],[9,264,G,'surprise',-1],[10,240,G,'run',-1],[12,162,G,'run',-1],[12.5,145,G,'crouch',-1],[13,114,G-height,'jump',-1],[13.7,82,G,'crouch',-1],[15,52,G,'reach',-1],[16,52,G,'surprise',1],[17,92,G,'run',1],[19,160,G,'run',1],[19.7,184,G-height,'jump',1],[20.4,204,G,'crouch',1],[22,245,G,'reach',1],[24,232,G,'hold',1],[26,232,G,'cheer',1],[28,232,G,'idle',1]]
    B=[[0,313,G,'idle',-1],[6,313,G,'idle',-1],[7,308,G,'reach',-1],[8,303,G,'hold',-1],[9,303,G,'surprise',-1],[11,303,G,'idle',-1],[13,298,G,'idle',-1],[15,286,G,'walk',-1],[17,267,G,'reach',-1],[18,267,G,'surprise',-1],[19.5,277,G,'jump',-1],[20,285,G,'crouch',-1],[22,284,G,'reach',-1],[24,284,G,'cheer',-1],[26,284,G,'idle',-1],[28,284,G,'surprise' if ending=='bounce' else 'cheer',-1]]
    o=[[0,94,G-48],[1,118,G-44],[2,159,G-13],[3.5,180,G-15],[4.7,181,G-height-20],[5.5,217,G-14],[7,270,G-40],[8,281,G-48],[9,269,G-45],[9.5,245,G-18],[11,200,G-14],[12.5,123,G-height-15],[13.8,86,G-14],[15,25,G-28],[16,34,G-42],[17,95,G-17],[19,178,G-height-17],[20,217,G-14],[22,270,G-40],[23,255,G-52],[24,255,G-52],[26,255,G-52],[27,255 if ending=='catch' else 250,G-52 if ending=='catch' else G-120],[28,255 if ending=='catch' else 115,G-52 if ending=='catch' else G-15]]
    ev=[(1,118,G-44),(5.7,202,G),(8,281,G-48),(9.5,245,G-18),(13.7,82,G),(20.4,204,G),(23,255,G-52)]
    if direction<0:ev=[(s,W-x,y) for s,x,y in ev]
    return dict(title=r.choice(['The Uncatchable Spark','Catch It If You Can','Not Again!']),plot='A bouncy spark keeps slipping away. Two friends chase across a spring hurdle and coordinate a final catch, with a seed-selected twist.',A=flip(A),B=flip(B),prop=flip(o),events=ev,hurdle_height=height,ending=ending,direction=direction,sounds=[[s,'pop' if i%2==0 else 'thunk'] for i,(s,x,y) in enumerate(ev)]+[[4.7,'jump'],[12.5,'jump'],[19.7,'jump'],[23,'catch'],[26.5,'chime']])
def mix_existing_sfx(video,cues,duration):
    bank=Path(__file__).resolve().parents[1]/'assets'/'sfx'
    events=[]
    for c in cues:
        for ext in ('.ogg','.wav'):
            path=bank/(c['effect']+ext)
            if path.is_file():
                events.append((float(c['time']),path));break
    if not events:return False
    # Mix only existing WAV samples from the licensed/provided bank.
    output=video.with_name(video.stem+'.sfx.mp4')
    cmd=['ffmpeg','-y','-v','error','-i',str(video)]
    for _,path in events:cmd.extend(['-i',str(path)])
    filters=[]
    for index,(time,path) in enumerate(events,1):
        delay=max(0,round(time*1000))
        gain=.22 if path.stem.startswith('step') else .65 if path.stem=='water' else .40 if path.stem in ('thunk','growth','whoosh') else .35
        filters.append(f'[{index}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={gain},adelay={delay}|{delay}[s{index}]')
    filters.append(''.join(f'[s{i}]' for i in range(1,len(events)+1))+f'amix=inputs={len(events)}:normalize=0,alimiter=limit=0.9,apad,atrim=duration={duration}[mix]')
    cmd += ['-filter_complex',';'.join(filters),'-map','0:v:0','-map','[mix]','-c:v','copy','-c:a','aac','-b:a','128k','-movflags','+faststart',str(output)]
    subprocess.run(cmd,check=True);output.replace(video);return True
def render(seed,mode,output,manifest,preview=None,episode=1,stream="manual"):
    r=random.Random(seed);om.USE_IK=True;profile=(episode-1)%len(PROFILES);world=PROFILES[profile][0];palette=PALETTES[(episode-1)%len(PALETTES)];role=r.choice([False,True]);speed=r.uniform(.83,.91)
    world,worldbg,worldfg=build_world(seed,profile);base=frame_world(worldbg,worldfg);c1,c2=palette[4:6];head1,head2=('diamond','round') if role else ('round','diamond')
    length=28
    if mode is None or mode in library.MECHANICS:
        plan,getframe=library.mk(seed,episode,stream,c1,c2,forced=mode)
        mode=plan['story_type'];world=plan['environment'];length=library.LENGTH;speed=r.uniform(.84,1.0)
    elif mode=='block-adventure':
        plan,getframe=adventure.make(seed,profile,c1,c2);length=adventure.LENGTH;speed=r.uniform(.91,1.03);head1,head2='diamond','round'
    elif mode=='machine':
        # approved machine story has a new encounter setting, different palette and burst count.
        om.BG=base;om.C1=c1;om.C2=c2;head1,head2='diamond','round'
        # New burst size and individually varied travel arc; preserve authored payoff timing.
        count=r.randrange(22,37);balls=om.getballs()[:9+count]
        if count>28:
            for i in range(28,count):
                src=om.getballs()[9+i%28];balls.append((9.6+i*.105,src[1],src[2]-min(15,i%11),src[3],src[4],src[5],9+i))
        om.BALLS=balls
        plan=dict(title=r.choice(['One More!','The Snack Machine','Too Many!']),plot='A greedy robot gets too many glowing snacks; a friend stops the machine, but one last giant surprise escapes.',sounds=[[x,'tap'] for x in om.PRESS]+[[b[0],'pop'] for b in balls[::2]]+[[1.65,'catch'],[9.6,'buzz'],[16.4,'catch'],[17,'whoosh'],[19,'chime'],[21.6,'buzz'],[23,'thunk']],burst_count=len(balls))
        def getframe(t):return om.frame(t)
    else:
        plan={'portal':build_portal,'lift':build_lift,'chase':build_chase}[mode](r)
        def getframe(t):
            im=base.copy();d=ImageDraw.Draw(im);accent=palette[3];active=True
            if mode=='portal':
                portal_shape(d,plan['left'],G,t,c2);portal_shape(d,plan['right'],G,t,c1)
                switch(d,315,G,12<t<19,accent)
            elif mode=='lift':
                x=plan['liftx'];h=plan['high'];d.rectangle((x-5,h-32,x+5,G),fill=shade(rgb(palette[2]),.65))
                d.rectangle((x+46,h,x+112,h+8),fill=palette[2]);d.rectangle((x+48,h+8,x+109,h+14),fill=accent)
                _,y=prop_track(plan['lift'],t) # match actor keyframes using linear track, not eased y
                _,y=track_pos(plan['lift'],t)
                d.rounded_rectangle((x-25,y,x+42,y+9),radius=3,fill=accent,outline=palette[2])
                for k in range(4):d.rectangle((x-22+k*15,y+1,x-14+k*15,y+3),fill='#dce5d5')
                switch(d,x-39,G,8<t<22,c1)
            else:
                # spring hurdle is low enough to be jumped over and clearly signals rebound.
                xx=178 if plan['direction']>0 else W-178
                d.rectangle((xx-12,G-11,xx+12,G),fill=accent)
                d.line((xx-9,G-14,xx+6,G-18,xx-6,G-22,xx+8,G-26),fill=c2,width=3)
                d.rectangle((xx-16,G-30,xx+16,G-26),fill=c1)
            ha=om.kactor(plan['A'],t,c1,'#ea758d',head1,d)
            hb=om.kactor(plan['B'],t,c2,'#789ce6',head2,d)
            x,y=prop_track(plan['prop'],t)
            # Carry the shared prop in the hand on explicit successful capture beats.
            if mode=='lift' and (7.9<t<13.2 or 19.5<t<28):x,y=hb
            if mode=='portal' and 22.2<t<24.7:x,y=hb
            if mode=='chase' and 23<t<26:x,y=ha
            om.orb(d,x,y,8,t,t*5)
            stars(d,plan['events'],t,accent)
            ax,ay=track_pos(plan['A'],t);bx,by=track_pos(plan['B'],t)
            spread=max(ax,bx,x)-min(ax,bx,x)
            if spread<240 and min(ax,bx,x)>29 and max(ax,bx,x)<331:
                zoom=1+min(.13,max(0,(240-spread)/650))*(.7+.3*math.sin(t*.6)**2)
                cw,ch=round(W/zoom),round(H/zoom)
                center=(min(ax,bx,x)+max(ax,bx,x))/2
                left=round(max(0,min(W-cw,center-cw/2)))
                top=round((H-ch)*.72)
                im=im.crop((left,top,left+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
            return im
    duration=length/speed;frames=int(round(duration*FPS))
    if preview:frames=min(frames,max(1,int(preview*FPS)))
    duration=frames/FPS
    output.parent.mkdir(parents=True,exist_ok=True)
    # No generated soundtrack. Keep timing cues for an authorized SFX bank.
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','360x640','-r',str(FPS),'-i','pipe:0','-vf','scale=720:1280:flags=neighbor','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(output)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i in range(frames):proc.stdin.write(getframe(min(length-.001,i/FPS*speed)).tobytes())
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError('render failed')
    except BaseException:proc.kill();proc.wait();raise
    data={k:v for k,v in plan.items() if k not in ('A','B','prop','events','sounds','lift')}
    data.update(seed=seed,episode=episode,story_type=mode,environment=world,palette=palette,cast=[head1,head2],fps=FPS,width=720,height=1280,frames=frames,duration_seconds=duration,dialogue=False,audio='SFX bank missing; silent',sound_cues=[{'time':round(t/speed,3),'effect':kind} for t,kind in plan['sounds'] if t/speed<duration],generator='V3 deterministic mechanical story library and original voxel worlds',stream=stream)
    if mix_existing_sfx(output,data['sound_cues'],duration):data['audio']='timed CC0 recorded effects; no generated music'
    else:raise RuntimeError('SFX bank missing or no matching effects')
    manifest.write_text(json.dumps(data,indent=2))
    print(json.dumps(data,indent=2))
def main():
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--episode',type=int,default=1);p.add_argument('--mode',choices=MODES);p.add_argument('--output',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--preview',type=float);p.add_argument('--stream',choices=['manual','daily'],default='manual');a=p.parse_args()
    render(a.seed,a.mode,a.output,a.manifest,a.preview,a.episode,a.stream)
if __name__=='__main__':main()
