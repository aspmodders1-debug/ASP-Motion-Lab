"""Original dialogue-free mechanical comedy. 10 playable mechanisms, 5
physical complications, 5 payoff sequences. All are rendered, not title swaps."""
import math, random
from PIL import Image, ImageDraw
import one_more as om
from render import lerp, smooth, segment, rgb, shade
from voxel_world import build_world, frame_world

G=485
LENGTH=32
MECHANICS=('magnet','conveyor','crane','balloon','water','mirror','bridge','plant','gate','boulder')
COMPLICATIONS=('short reach','overshoot','double obstacle','reverse motion','heavy load')
ENDINGS=('share','duplicate','reversal','launch','tiny helper')
TITLES=('The Magnetic Mess','Backwards Delivery','A Little Too High','Up, Up and Away','The Leaky Room','Mirror Trouble','The Missing Bridge','The Magic Seed','Two Hands Needed','Run From the Rock')
GOALS=(
    'A magnetic tool pulls a precious cube away; a friend reverses the pull.',
    'A delivery belt carries a package away; a friend changes the belt direction.',
    'A suspended prize is too high; a friend operates a crane to lower it.',
    'A floating balloon carries away a parcel; a friend anchors and lowers it.',
    'A leaking chamber lifts a parcel; a friend opens its drain.',
    'A mirror appears to copy the hero; a friend slides the real prize around it.',
    'A broken crossing traps the prize; a friend builds a safe bridge.',
    'A magical plant grows around a prize; a friend lowers the prize using its leaves.',
    'A gate blocks a prize; the two friends press switches together.',
    'A rolling boulder chases the hero; a friend stops it with a wedge.',
)
def selection(episode,stream='manual'):
    # Base slot is a permutation. Each 250 consecutive episodes sees each
    # mechanic/complication/payoff combination once; each 3750 covers all
    # 15 backgrounds for every combination. Manual vs daily offset.
    offset=0 if stream=='daily' else 125
    n=max(0,episode-1)+offset
    slot=n%250
    return slot%10,(slot//10)%5,(slot//50)%5,(slot+n//250)%15

def at(track,t):
    a,b,u=segment(track,t); return tuple(lerp(x,y,smooth(u)) for x,y in zip(a[1:],b[1:]))
def actor_track(points):
    return [[t,x,y,p,f] for t,x,y,p,f in points]
def line(d,pts,c,w=3):d.line(pts,fill=c,width=w,joint='curve')
def box(d,x,y,w,h,c,edge='#e5d4b1'):
    d.rounded_rectangle((x,y,x+w,y+h),radius=3,fill=c,outline=edge,width=2)
def particle(d,x,y,t,c):
    for i in range(9):
        a=i*math.tau/9; r=5+35*t
        px=x+r*math.cos(a);py=y+r*math.sin(a)
        d.rectangle((px-1,py-1,px+2,py+2),fill=c)
def switch(d,x,t,on,c):
    box(d,x-12,G-13,24,13,'#405466')
    d.rounded_rectangle((x-12,G-17+(4 if on else 0),x+12,G-12+(4 if on else 0)),radius=2,fill=c)
def package(d,x,y,t,size=10,color='#edb962'):
    d.rectangle((x-size,y-size,x+size,y+size),fill=color,outline='#fff0bf',width=2)
    d.line((x-size+2,y-size+3,x+size-2,y-size+3),fill='#fff0bf',width=2)
    d.rectangle((x-2,y-size+1,x+2,y+size-1),fill='#8b644c')
def mk(seed,episode,stream,c1,c2,forced=None):
    m,j,k,p=selection(episode,stream)
    if forced is not None:m=MECHANICS.index(forced)
    mode=MECHANICS[m]; comp=COMPLICATIONS[j]; ending=ENDINGS[k]
    rng=random.Random(seed); profile=p;world,bg,fg=build_world(seed,profile);base=frame_world(bg,fg); accent='#e5d7ac'
    # complication physically changes reach, height, count, direction, load.
    reach=[208,270,238,105,235][j]; high=[344,252,307,289,377][j]
    obstacle_count=2 if j==2 else 1; load=18 if j==4 else 10
    rev=j==3
    ax=70; bx=302; tx=reach; y=G-52
    A=[(0,ax,G,'reach',1),(.8,ax,G,'surprise',1),(2,ax+34,G,'run',1),(4,tx-45,G,'reach',1),(5.5,tx-45,G,'surprise',1),(7,tx-54,G,'crouch',1),(9,tx-54,G-55,'jump',1),(10.4,tx-60,G,'crouch',1),(12,tx-60,G,'surprise',1),(13.6,tx-60,G,'idle',1),(15,tx-60,G,'reach',1),(17,tx-60,G,'surprise',1),(19,tx-60,G,'reach',1),(21,tx-60,G,'hold',1),(23,tx-60,G,'cheer',1)]
    B=[(0,bx,G,'idle',-1),(9,bx,G,'idle',-1),(10.6,bx,G,'surprise',-1),(12,bx-15,G,'run',-1),(13.7,bx-15,G,'reach',-1),(15,bx-15,G,'crouch',-1),(17,bx-15,G,'hold',-1),(18,bx-15,G,'reach',-1),(20,bx-15,G,'cheer',-1),(23,bx-15,G,'idle',-1)]
    O=[(0,ax+37,y),(.8,ax+52,y),(2,tx,high),(4,tx,high),(5.5,tx+(15 if not rev else -20),high-20),(8,tx,high),(10.4,tx,high),(13.7,tx,high),(16,tx,high),(18,tx-8,y),(21,tx-25,y),(23,tx-25,y)]
    # Each mechanic gets its own choreography and physical object track.
    if mode=='conveyor':
        O=[(0,110,G-27),(1.2,145,G-27),(3,280,G-27),(5,325,G-27),(7,245,G-27),(9,325,G-27),(11,325,G-27),(14,325,G-27),(16,240,G-27),(19,135,G-27),(21,132,y),(23,132,y)]
        A=[(0,70,G,'reach',1),(1,70,G,'surprise',1),(3,195,G,'run',1),(5,305,G,'reach',1),(7,208,G,'run',-1),(9,286,G,'run',1),(10.5,260,G,'crouch',1),(13,150,G,'run',-1),(17,95,G,'reach',1),(19,95,G,'hold',1),(23,95,G,'cheer',1)]
        B=[(0,340,G,'idle',-1),(10,340,G,'idle',-1),(12,302,G,'walk',-1),(14,302,G,'crouch',-1),(16,302,G,'reach',-1),(20,196,G,'walk',-1),(23,180,G,'cheer',-1)]
    elif mode=='crane':
        O=[(0,160,y),(1,160,high),(4,160,high),(7,210,high-22),(10,tx,high),(14,tx,high),(17,tx,y-20),(20,tx-25,y),(23,tx-25,y)]
    elif mode=='balloon':
        O=[(0,110,y),(1,140,high),(4,tx,high-45),(7,tx+10,high-65),(10,tx,high-45),(14,tx,high-50),(18,tx-10,y-30),(21,tx-25,y),(23,tx-25,y)]
    elif mode=='water':
        O=[(0,tx,G-12),(2,tx,G-32),(6,tx-5,high+35),(10,tx+5,high),(14,tx,high),(18,tx,G-20),(21,tx-25,y),(23,tx-25,y)]
        A[5]=(7,tx-65,G-32,'jump',1);A[6]=(9,tx-65,G-55,'jump',1)
    elif mode=='mirror':
        O=[(0,110,y),(2,tx, y),(4,tx,y),(8,tx,y),(12,tx,y),(15,tx+25,y),(18,tx-25,y),(21,tx-25,y),(23,tx-25,y)]
        A[6]=(9,tx-58,G,'reach',1)
    elif mode=='bridge':
        tx=246; O=[(0,tx,G-28),(23,tx,G-28)]
        A=[(0,70,G,'run',1),(2,116,G,'crouch',1),(3,144,G-40,'jump',1),(4,119,G,'crouch',-1),(6,116,G,'surprise',1),(10,116,G,'reach',1),(14,116,G,'idle',1),(16,116,G,'cheer',1),(18,195,G,'run',1),(20,214,G,'reach',1),(22,214,G,'hold',1),(23,214,G,'cheer',1)]
        B=[(0,305,G,'idle',-1),(10,305,G,'idle',-1),(12,290,G,'reach',-1),(15,282,G,'crouch',-1),(18,278,G,'reach',-1),(21,281,G,'cheer',-1),(23,281,G,'idle',-1)]
    elif mode=='plant':
        O=[(0,tx,G-14),(2,tx,G-25),(5,tx,high),(10,tx,high-28),(14,tx,high-28),(18,tx-14,y-14),(21,tx-25,y),(23,tx-25,y)]
    elif mode=='gate':
        tx=180;O=[(0,245,G-12),(17,245,G-12),(20,235,y),(23,235,y)]
        A=[(0,60,G,'run',1),(2,130,G,'reach',1),(4,132,G,'surprise',1),(6,100,G,'run',-1),(8,100,G,'crouch',1),(10,135,G,'run',1),(12,135,G,'surprise',1),(14,100,G,'run',-1),(16,100,G,'crouch',1),(18,100,G,'cheer',1),(20,225,G,'run',1),(21,225,G,'hold',1),(23,225,G,'cheer',1)]
        B=[(0,315,G,'idle',-1),(10,315,G,'idle',-1),(13,305,G,'reach',-1),(16,305,G,'crouch',-1),(18,305,G,'crouch',-1),(21,280,G,'walk',-1),(23,280,G,'cheer',-1)]
    elif mode=='boulder':
        O=[(0,145,G-55),(1,145,G-55),(4,70,G-55),(7,250,G-55),(10,85,G-55),(13,220,G-55),(17,220,G-55),(20,220,G-55),(23,220,G-55)]
        A=[(0,85,G,'reach',1),(1,85,G,'surprise',1),(4,40,G,'run',-1),(7,285,G,'run',1),(10,42,G,'run',-1),(13,285,G,'run',1),(16,285,G,'crouch',-1),(18,270,G,'reach',-1),(21,260,G,'cheer',-1),(23,260,G,'idle',-1)]
        B=[(0,328,G,'idle',-1),(10,328,G,'surprise',-1),(12,328,G,'reach',-1),(15,275,G,'run',-1),(17,275,G,'crouch',-1),(20,310,G,'cheer',-1),(23,310,G,'idle',-1)]
    # Complication has a visible physical effect inside each mechanism, not just metadata.
    if j==4:
        # A heavy parcel causes a visible squat rather than an effortless catch.
        A=[(t,x,y,'crouch' if 19<=t<=22 and pose=='hold' else pose,f) for t,x,y,pose,f in A]
    if j in (1,3):
        O=[(t,x+((12 if j==1 else -12)*math.sin(t*1.6) if 2<t<14 else 0),v) for t,x,v in O]
    # Endings are five separate motion tracks and object states.
    _,aX,aY,_,_=A[-1]; _,bX,bY,_,_=B[-1]
    mid=min(267,max(93,(aX+bX)/2)); aX=mid-37;bX=mid+37
    A.extend([(24,aX,G,'walk',1),(25,aX,G,'hold',1)])
    B.extend([(24,bX,G,'walk',-1),(25,bX,G,'reach',-1)])
    endings=[
        ([(26,mid,y),(28,mid-15,y),(32,mid-15,y)],'cheer','cheer'),
        ([(26,mid,y),(28,mid,y-16),(32,mid,y-16)],'surprise','cheer'),
        ([(26,mid,y),(28,mid+55,y-50),(32,mid+55,y-50)],'surprise','surprise'),
        ([(26,mid,y),(28,mid,y-150),(32,mid,y-220)],'surprise','surprise'),
        ([(26,mid,y),(28,mid,G-18),(32,mid,G-18)],'crouch','cheer'),
    ]
    tail,pa,pb=endings[k];O.extend(tail)
    A.extend([(26,aX,G,pa,1),(28,aX,G,pa,1),(32,aX,G,pa,1)])
    B.extend([(26,bX,G,pb,-1),(28,bX,G,pb,-1),(32,bX,G,pb,-1)])
    events=[(.8,110,y),(5.5,tx,high),(10.4,tx,high),(14,bx-15,G-15),(18,tx,y),(26,mid,y),(28,mid,y)]
    sounds=[[t,['pop','thunk','whoosh','tap','catch','chime','pop'][i]] for i,(t,x,v) in enumerate(events)]
    specific={
      'magnet':[(2,'buzz'),(15.8,'buzz')],'conveyor':[(1.2,'wood'),(4.7,'thunk'),(15.2,'metal')],
      'crane':[(1.0,'metal'),(7,'metal'),(16.4,'metal')],'balloon':[(1,'whoosh'),(17,'whoosh')],
      'water':[(2,'water'),(5,'water'),(9,'water'),(16.1,'water'),(17.1,'water')],
      'mirror':[(2,'chime'),(15,'whoosh')],'bridge':[(3.8,'thunk'),(14,'wood'),(14.6,'wood'),(15.2,'wood'),(15.8,'wood')],
      'plant':[(2,'growth'),(5,'wood'),(17,'growth')],'gate':[(7,'tap'),(16,'metal'),(17,'whoosh')],
      'boulder':[(1,'thunk'),(4,'thunk'),(7,'thunk'),(10,'thunk'),(16.5,'wood'),(17,'thunk')],
    }
    sounds.extend(specific[mode])
    step_i=0
    for tr in (A,B):
        for a,b in zip(tr,tr[1:]):
            t,x,y,pose,f=a;tt,xx,yy,_,_=b
            if pose not in ('run','walk') or abs(xx-x)<10:continue
            stride=27 if pose=='walk' else 38
            count=max(1,round(abs(xx-x)/stride))
            for i in range(count):
                sounds.append((t+(tt-t)*(i+.28)/count,'step'+str(step_i%3+1)))
                step_i+=1
    sounds.sort(key=lambda cue:cue[0])

    def frame(t):
        im=base.copy();d=ImageDraw.Draw(im);x,q=at(O,t)
        active=t<24; solved=t>=16
        # Mechanics are rendered behind the actors with a coherent visible state.
        if mode=='magnet':
            mx=tx; my=high-30; c=c2 if solved else '#d86d79'
            line(d,[(mx-19,my+12),(mx-19,my-20),(mx+19,my-20),(mx+19,my+12)],c,13)
            for z in (-19,19):d.rectangle((mx+z-6,my+6,mx+z+6,my+16),fill='#e8e3ca')
            if active:
                for i in range(3):d.arc((mx-30-i*8,my-10,mx+30+i*8,my+65+i*9),0 if not solved else 180,180 if not solved else 360,fill=c,width=2)
        elif mode=='conveyor':
            box(d,100,G-18,230,18,'#344d61')
            direction=-1 if solved else 1
            for i in range(12):
                xx=105+(i*20+t*direction*20)%213
                line(d,[(xx,G-14),(xx+6,G-9),(xx,G-4)],accent,2)
            if j==2:box(d,150,G-40,35,18,'#667994')
        elif mode=='crane':
            line(d,[(318,G),(318,212),(95,212)],'#99aab2',9)
            d.rectangle((x-12,205,x+12,219),fill='#bf9b68')
            if active:line(d,[(x,216),(x,q-load)],'#e0d2aa',3);d.arc((x-6,q-load-6,x+6,q-load+6),0,290,fill=accent,width=3)
            if j==2:line(d,[(x+35,216),(x+35,high+10)],'#a7b9c6',3)
        elif mode=='balloon':
            if active:
                for i in range(obstacle_count):
                    u=x+(i*38-15*(obstacle_count-1));v=q-58
                    d.ellipse((u-23,v-29,u+23,v+22),fill='#c77998',outline='#f9d6c2',width=3)
                    d.ellipse((u-12,v-19,u-6,v-9),fill='#ffdcc9');line(d,[(u,v+22),(x,q-load)],accent,2)
                if 14<t<19:line(d,[(x,q),(bx-15,G-40)],'#dccd9e',3)
        elif mode=='water':
            level=G-12-min(165,max(0,(t-1)*19)) if not solved else min(G,G-160+(t-16)*38)
            d.rectangle((tx-45,level,tx+43,G),fill='#438eaa')
            for i in range(5):
                yy=level+3+math.sin(t*5+i)*2
                line(d,[(tx-43+i*17,yy),(tx-29+i*17,yy)],'#a5e7e2',2)
            line(d,[(tx-47,G),(tx-47,high-8),(tx-42,high-8)],'#587d8d',4)
            line(d,[(tx+45,high-8),(tx+45,G)],'#587d8d',4)
            if not solved:d.rectangle((tx-9,high-35,tx+9,high-26),fill='#9baca8')
            if solved and active:
                for i in range(8):d.ellipse((tx+43+(i*11+t*14)%40,G-6+i%3,tx+47+(i*11+t*14)%40,G-2+i%3),fill='#a5e7e2')
        elif mode=='mirror':
            xx=tx+18+(35*smooth(min(1,max(0,(t-14)/3))) if solved else 0)
            box(d,xx-8,G-135,35,135,'#719da9')
            line(d,[(xx-4,G-96),(xx+20,G-122)],'#c7f2ee',3)
            if t<16:
                a,b,u=segment(A,t);xx2=2*xx-lerp(a[1],b[1],u)
                if xx<xx2<350:om.kactor([[0,xx2,G,a[3],-a[4]],[32,xx2,G,a[3],-a[4]]],t,'#88a9b2','#bed7c2','round',d)
        elif mode=='bridge':
            d.rectangle((137,G,219,640),fill='#162737')
            if t>=14:
                for i in range(min(6,int((t-14)*3)+1)):box(d,137+i*14,G,14,10,'#a58a61')
            if j==2:d.rectangle((181,G+23,202,G+26),fill='#88a9b2')
        elif mode=='plant':
            tip=at(O,min(t,23))[1];tip=min(G-10,tip+10)
            line(d,[(tx,G),(tx-12,(G+tip)/2),(tx,tip)],'#73a773',8)
            for i in range(4):
                v=G-(G-tip)*(i+1)/5;dx=26 if i%2 else -26
                d.ellipse((min(tx+dx,tx)-5,v-11,max(tx+dx,tx)+5,v+6),fill='#b1cf77',outline='#567f58')
            if j==2:d.ellipse((tx+18,tip+10,tx+40,tip+32),fill='#dd9a7a')
        elif mode=='gate':
            top=G-116-110*smooth(min(1,max(0,(t-16)/2)))
            for i in range(4):box(d,158+i*12,top,9,115,'#687a88')
            line(d,[(150,G),(150,G-235),(213,G-235),(213,G)],'#b3b6a2',4)
            switch(d,100,t,7<t<9 or 15<t<19,c1);switch(d,305,t,15<t<19,c2)
        else:
            if active:
                radius=35+(8 if j==4 else 0)
                d.ellipse((x-radius,G-radius*2,x+radius,G),fill='#797e91',outline='#bdc2bd',width=3)
                for i in range(5):
                    a=t*2+i*math.tau/5
                    line(d,[(x+math.cos(a)*radius*.4,G-radius+math.sin(a)*radius*.4),(x+math.cos(a)*radius*.8,G-radius+math.sin(a)*radius*.8)],'#4a526b',3)
                if t>=15:d.polygon([(x+radius-3,G),(x+radius+25,G),(x+radius+23,G-38)],fill='#bd935f',outline=accent)
        if j==2 and active and mode not in ('balloon','crane','conveyor','plant','bridge'):
            # Secondary object must follow mechanism's state.
            package(d,x-25,q+12,t,6,'#a3c6c5')
        if mode not in ('gate','conveyor','bridge'):
            switch(d,bx-15,t,14<t<24,c2)
        ha=om.kactor(A,t,c1,'#ee8696','diamond',d)
        hb=om.kactor(B,t,c2,'#85ade7','round',d)
        if 21<t<23.7 and mode not in ('boulder',):x,q=ha
        if 24<t<26:x,q=ha
        if t>=26 and k==0:
            package(d,x,q,t,8);package(d,mid+20,q,t,8)
        elif t>=26 and k==1:
            for i in range(3):package(d,x+(i-1)*25,q-9*math.sin(t*3+i),t,7)
        elif t>=26 and k==4:
            box(d,mid-8,G-24,16,18,'#9ecaa5');d.ellipse((mid-11,G-38,mid+11,G-16),fill='#9ecaa5',outline=accent);d.point((mid-4,G-28),fill='#253749');d.point((mid+4,G-28),fill='#253749')
        elif mode!='boulder' or not active:package(d,x,q,t,load if t<24 else 10)
        for st,xx,yy in events:
            if 0<=t-st<.42:particle(d,xx,yy,(t-st)/.42,accent)
        # Camera follows the important action. Keep all active participants
        # in view, and move closer for shared payoff; never distort aspect.
        aa,ab,u=segment(A,t);bb,bc,v=segment(B,t)
        x1=lerp(aa[1],ab[1],u);x2=lerp(bb[1],bc[1],v)
        lo=min(x1,x2,x);hi=max(x1,x2,x)
        if t>=24:
            weight=smooth(min(1,(t-24)/2))
            zoom=1+min(.34,max(0,(245-(hi-lo))/315))*weight
        else:
            zoom=1+min(.18,max(0,(235-(hi-lo))/500))
        cw,ch=round(360/zoom),round(640/zoom)
        left=round(max(0,min(360-cw,(lo+hi-cw)/2)))
        top=round(max(0,min(640-ch,(640-ch)*.90)))
        if zoom>1.01:im=im.crop((left,top,left+cw,top+ch)).resize((360,640),Image.Resampling.NEAREST)
        return im
    return dict(title=TITLES[m]+' · '+ending.title(),plot=GOALS[m]+' Complication: '+comp+'. Payoff: '+ending+'.',story_type=mode,complication=comp,ending=ending,story_id=f'{m+1:02}-{j+1}-{k+1}',environment=world,environment_index=p,combination_id=f'{m+1:02}-{j+1}-{k+1}-{p+1:02}',sounds=sounds),frame
