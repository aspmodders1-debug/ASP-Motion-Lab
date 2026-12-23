"""Original side-scrolling block-world adventure with continuous camera and obstacle interactions."""
import math, random
from PIL import ImageDraw
import one_more as om
from render import segment,lerp,smooth
from voxel_world import build_world, frame_world, cube, rgb, tint, PROFILES
G=485; W=360; LENGTH=38
def make(seed,profile,c1,c2):
    rng=random.Random(seed); bridge_mode=rng.choice(['bridge','spring']); finale=rng.choice(['treasure','burst','runaway'])
    # all key positions match original grid, floor, switch, platform; jumps have takeoff, apex, landing.
    gaps=((300,376),(615,725),(960,1055))
    _,bg,fg=build_world(seed,profile,1460,gaps)
    A=[[0,84,G,'reach',1],[.7,98,G,'surprise',1],[1.4,116,G,'run',1],[3.0,211,G,'run',1],[4,272,G,'crouch',1],[4.65,330,G-82,'jump',1],[5.4,397,G,'crouch',1],[6.4,435,G,'run',1],[7.7,480,G,'reach',1],[8.8,480,G,'surprise',1],[10.0,490,G,'run',1],[11.2,500,G,'crouch',1],[12.8,500,G,'reach',1],[14,510,G,'surprise',1],[15.2,588,G,'crouch',1],[16.2,650,G-65 if bridge_mode=='spring' else G,'jump' if bridge_mode=='spring' else 'run',1],[17.3,746,G,'crouch',1],[19,815,G,'run',1],[20.5,875,G,'reach',1],[21.4,875,G,'surprise',1],[22.5,932,G,'crouch',1],[23.3,1000,G-90,'jump',1],[24.2,1075,G,'crouch',1],[25.5,1130,G,'run',1],[27,1200,G,'reach',1],[28.3,1200,G,'hold',1],[29,1200,G,'surprise',1],[30.1,1187,G,'crouch',-1],[31.2,1150,G-55,'jump',-1],[32.3,1120,G,'crouch',1],[34,1120,G,'surprise',1],[35.5,1130,G,'walk',1],[36.5,1130,G,'cheer' if finale=='treasure' else 'idle',1],[38,1130,G,'surprise' if finale=='runaway' else 'idle',1]]
    B=[[0,445,G,'idle',-1],[5,445,G,'idle',-1],[6.8,485,G,'reach',-1],[8,530,G,'surprise',1],[9.1,535,G,'walk',1],[10.7,551,G,'reach',1],[12,551,G,'hold',1],[13.4,551,G,'reach',1],[14.8,545,G,'cheer',1],[15.8,560,G,'run',1],[16.4,589,G,'crouch',1],[17,670,G-78 if bridge_mode=='spring' else G,'jump' if bridge_mode=='spring' else 'run',1],[18.0,742,G,'crouch',1],[19,770,G,'run',1],[20.7,820,G,'surprise',1],[22,888,G,'run',1],[23.0,934,G,'crouch',1],[23.85,1000,G-85,'jump',1],[24.9,1068,G,'crouch',1],[26.3,1140,G,'run',1],[27.7,1155,G,'idle',1],[28.6,1155,G,'cheer',1],[30,1140,G,'surprise',1],[31,1105,G,'crouch',1],[32.4,1067,G,'crouch',1],[34,1067,G,'idle',1],[35.5,1085,G,'walk',1],[36,1085,G,'cheer',1],[38,1085,G,'surprise' if finale=='runaway' else 'cheer',1]]
    o=[[0,124,G-48],[.7,147,G-40],[1.4,175,G-14],[2.5,233,G-27],[3.9,283,G-14],[4.6,338,G-101],[5.4,407,G-15],[6.8,455,G-52],[7.7,516,G-30],[8.7,570,G-14],[10.6,607,G-14],[11.6,636,G+29],[12.8,638,G+18],[13.4,635,G-23],[14.3,636,G-37],[15.3,659,G-40],[16.2,704,G-84 if bridge_mode=='spring' else G-14],[17.3,769,G-15],[19,868,G-40],[20.7,900,G-17],[22.3,949,G-12],[23.3,1014,G-114],[24.4,1098,G-13],[26,1180,G-25],[27,1224,G-52],[28.3,1225,G-52],[29.1,1234,G-50],[30,1230,G-25],[31,1215,G-36],[32,1180,G-53],[34,1147,G-52],[36,1152,G-52],[38,1200 if finale=='runaway' else 1152,G-23 if finale=='runaway' else G-52]]
    camera=[[0,180],[2,200],[4.6,320],[6.4,425],[8.8,480],[11,560],[14,590],[17.3,715],[20.4,855],[23.3,1000],[26.4,1140],[29,1170],[32.4,1120],[38,1120]]
    ev=[(.7,143,G-48),(4,272,G),(5.4,397,G),(7.7,480,G-30),(11.6,630,G+15),(13.4,635,G-13),(15.3,588,G),(17.3,746,G),(20.5,875,G-40),(22.5,932,G),(24.2,1075,G),(27,1224,G-52),(29.1,1234,G-42),(31.2,1150,G-55),(32.3,1090,G),(36,1152,G-52)]
    plan=dict(title=rng.choice(['Across the Blocks','Crystal Run','The Missing Spark']),plot='A glowing spark runs away across floating block islands. Two characters cooperate through a '+bridge_mode+' obstacle and face a '+finale+' ending.',story_type='block-adventure',bridge=bridge_mode,ending=finale,A=A,B=B,prop=o,camera=camera,events=ev,sounds=[[s,('jump','thunk','pop','catch')[i%4]] for i,(s,x,y) in enumerate(ev)]+[[13.2,'tap'],[29.4,'buzz'],[34.5,'chime']])
    def at(tr,t,sm=False):
        a,b,u=segment(tr,t);u=smooth(u) if sm else u;return [lerp(v,z,u) for v,z in zip(a[1:],b[1:])]
    def draw(t):
        cam=max(0,min(1100,at(camera,t,True)[0]-180));im=frame_world(bg,fg,cam);d=ImageDraw.Draw(im);accent=rgb(PROFILES[profile%len(PROFILES)][4]);stone=rgb(PROFILES[profile%len(PROFILES)][3])
        # Switch and cooperative bridge assemble block by block, or spring launches across.
        xx=551-cam;d.rectangle((xx-9,G-16,xx+10,G),fill='#6a6d73');d.line((xx,G-12,xx+8 if t>=13 else xx-7,G-31),fill='#f39d63',width=4);d.ellipse((xx+4 if t>=13 else xx-11,G-36,xx+13 if t>=13 else xx-2,G-27),fill='#ffd78b')
        if bridge_mode=='bridge' and t>=13.1:
            for j in range(min(7,int((t-13.1)*6)+1)):
                cube(d,615+j*16-cam,G,16,stone,accent)
        if bridge_mode=='spring':
            x=600-cam;d.rectangle((x-15,G-4,x+15,G),fill='#516973')
            d.line((x-10,G-5,x+8,G-10,x-8,G-16,x+8,G-22),fill='#d1eac6',width=3);d.rectangle((x-15,G-26,x+15,G-22),fill='#d7ba75')
        # Original treasure chamber with hinged lid.
        xx=1220-cam;d.rectangle((xx-20,G-29,xx+27,G),fill='#8c604b',outline='#d8b884',width=2)
        d.rectangle((xx-18,G-28,xx+25,G-22),fill='#d8b884');d.rectangle((xx-2,G-20,xx+6,G-8),fill='#f9d78b')
        if 28.9<t<34:
            d.polygon([(xx-20,G-29),(xx+27,G-29),(xx+19,G-49),(xx-15,G-47)],fill='#80604b',outline='#d8b884')
        # Coordinates are transformed before drawing, character source is retained in world space.
        def local(tr):return [[k[0],k[1]-cam,k[2],k[3],k[4]] for k in tr]
        ha=om.kactor(local(A),t,c1,'#ed7186','diamond',d,phase_origin=cam)
        hb=om.kactor(local(B),t,c2,'#749ee9','round',d,phase_origin=cam)
        ox,oy=at(o,t,True);xx=ox-cam
        if 27.1<t<28.4:xx,oy=ha
        if 30<t<33 and finale=='burst':
            rr=8+20*math.sin((t-30)/3*math.pi);om.orb(d,xx,oy-15,rr,t,t*3)
        elif 30<t<34 and finale=='treasure':
            for i in range(5):
                a=t*2+i*math.tau/5;om.orb(d,xx+math.cos(a)*20,oy+math.sin(a)*12,5,t,a)
        else:om.orb(d,xx,oy,9,t,t*5)
        for st,x,y in ev:
            dt=t-st
            if 0<=dt<.35:
                for k in range(7):
                    a=k*math.tau/7;R=5+42*dt;px=x-cam+math.cos(a)*R;py=y+math.sin(a)*R
                    d.rectangle((px-1,py-1,px+2,py+2),fill='#ffe4a0')
        return im
    return plan,draw
