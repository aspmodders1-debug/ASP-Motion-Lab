"""V6.2: three distinct, original silent plots; every sound event accompanies visible action.
Original Amber/Teal rig and textured voxel backdrop are retained.
"""
import math,random
from PIL import Image,ImageDraw,ImageFont
from v4_assets import WORLDS,blend,tint,gem,cube
from v4_rig import actor,xy
from render import segment,smooth,lerp
from v6_voxel_detail import draw_world
from v6_original_assets import apple,plank,block_crate
from v6_character_catalog import draw_creature as catalog_creature
W,H,G,FPS,WW,DUR=720,1280,800,30,1640,38
PALETTES=[((252,182,76),(80,210,204)),((244,137,101),(114,191,226)),((229,198,97),(144,178,237)),((240,151,193),(117,215,172))]
EXTRA_TEMPLATES=[
 ('One Last Plank','HELP FIRST','Kindness finds a way.',
 'Amber needs a plank to cross a broken bridge. He lends his last board to free Teal’s stuck cart. Teal’s cargo holds spare boards; together they finish the bridge and cross.',
 'The board frees the trapped wheel. The cart’s spare board then closes the original bridge gap.',(0,9,13,12)),
 ('The Strong Foundation','BUILD FROM THE BOTTOM','Small steps can reach great heights.',
 'Amber races toward a high crystal and tries a crooked stack of boxes. It tumbles. With a wider stair-shaped foundation, Amber reaches the same ledge safely and shares the crystal.',
 'The uneven stack falls because its upper blocks are offset. Placing three bottom crates, two middle crates and one top crate produces stable steps.',(4,7,10,14)),
 ('One Button Too Many','SHARING SAVES THE DAY','One snack was enough. Almost.',
 'Amber presses a snack machine once and receives an apple. He wants more and presses repeatedly until a pile rolls over his feet. A little pig takes an apple, and Amber and Teal laugh and share the rest.',
 'Each button press produces a snack. Repeated presses create the comic overflow; sharing turns a mess into a happy ending.',(8,0,3,9)),
]
META=[
 ('last-plank-v1','learning',['Need a plank','Notice the trapped cart','Lend the last board','Receive spare board','Cross the repaired bridge']),
 ('strong-foundation-v1','action',['A distant crystal','Rush up an uneven stack','Stack tumbles','Rebuild from a wide base','Reach the ledge safely']),
 ('snack-overflow-v1','comedy',['One apple','Press again and again','Machine overflows','Slip in the pile','Share with a hungry pig']),
]
def unit(t,a,b):return smooth(max(0,min(1,(t-a)/(b-a))))
def track(p):return [(t,x,G+y,s,f) for t,x,y,s,f in p]
def font(sz):
    try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',sz)
    except OSError:return ImageFont.load_default()
def draw_animal(d,x,y,t,kind,scale=1,face=1,moving=False):
    catalog_creature(d,x,y,t,kind,scale=scale,face=face,awake=True,moving=moving)
def dot_sparks(d,x,y,t,start,end,c=(244,220,146)):
    if not start<=t<=end:return
    q=(t-start)/(end-start)
    for i in range(9):
        th=i*math.tau/9;xx=x+math.cos(th)*q*42;yy=y+math.sin(th)*q*37
        z=max(1,round(4*(1-q)))
        d.rectangle((xx-z,yy-z,xx+z,yy+z),fill=c)
def cart(d,x,y,t,rolling=False,spare=2):
    d.ellipse((x-72,y-7,x+68,y+9),fill='#484f41')
    d.polygon([(x-59,y-76),(x-47,y-86),(x+64,y-86),(x+51,y-76)],fill='#d9b87e',outline='#644c39',width=2)
    d.rectangle((x-59,y-76,x+51,y-31),fill='#a5764d',outline='#5a4030',width=3)
    d.polygon([(x+51,y-76),(x+64,y-86),(x+64,y-42),(x+51,y-31)],fill='#76533d',outline='#4e4135',width=2)
    for j in range(4):d.line((x-54,y-69+j*10,x+47,y-69+j*10),fill='#d1a774',width=2)
    for xx in (x-42,x+36):
        d.ellipse((xx-17,y-33,xx+17,y+1),fill='#485457',outline='#283d41',width=4)
        d.ellipse((xx-10,y-27,xx+10,y-7),fill='#98765a',outline='#c9a77e',width=2)
        th=t*5 if rolling else 0
        for i in range(4):
            a=th+i*math.pi/2;d.line((xx,y-17,xx+math.cos(a)*10,y-17+math.sin(a)*10),fill='#e9c594',width=2)
    d.line((x+62,y-54,x+82,y-43),fill='#71573d',width=6)
    for j in range(spare):plank(d,x+3,y-87-j*10,104,8)
def canal(d,t,bridged):
    # Genuine gap in the walkable foreground; amber cannot cross until the plank lies across it.
    l,r=680,810
    d.polygon([(l,G-27),(r,G-27),(r+13,G),(l,G)],fill='#315c69',outline='#5c969c',width=2)
    d.rectangle((l,G,r,G+122),fill='#316576',outline='#284754',width=3)
    d.polygon([(l,G+1),(l+13,G+15),(l+13,G+123),(l,G+123)],fill='#25444a')
    d.polygon([(r-14,G+10),(r,G),(r,G+123),(r-14,G+127)],fill='#233f4b')
    for j in range(5):
        x=l+15+((t*13+j*29)%83);y=G+26+(j%3)*18
        d.line((x,y,min(r-12,x+24),y),fill='#75b5bd',width=2)
    d.rectangle((l,G+124,r,G+138),fill='#48605c',outline='#2f4b50',width=2)
    if bridged:plank(d,745,G-8,151,11)
def dispenser(d,x,y,t,powered,burst):
    d.ellipse((x-82,y-8,x+104,y+10),fill='#43564b')
    # Detailed machine with amber glass, four screws, outlet and physical button.
    d.rounded_rectangle((x-46,y-171,x+46,y),radius=7,fill='#526c70',outline='#293e43',width=4)
    d.polygon([(x-46,y-171),(x-29,y-183),(x+64,y-183),(x+46,y-171)],fill='#9eb5ad',outline='#42575a',width=2)
    d.polygon([(x+46,y-171),(x+64,y-183),(x+64,y-12),(x+46,y)],fill='#3f565c',outline='#293e43',width=3)
    d.rounded_rectangle((x-34,y-157,x+34,y-98),radius=4,fill='#b5d1ae' if powered else '#57716b',outline='#203d42',width=3)
    for j in range(3):d.line((x-27,y-149+j*14,x+28,y-149+j*14),fill='#a0bca3' if powered else '#6b8176',width=1)
    apple(d,x,y-126,1.5)
    d.rounded_rectangle((x-37,y-83,x+25,y-41),radius=4,fill='#273b41',outline='#9eac9e',width=2)
    d.rectangle((x+20,y-73,x+83,y-36),fill='#3c5c60',outline='#9db5ac',width=3)
    d.polygon([(x+20,y-36),(x+83,y-36),(x+93,y-30),(x+26,y-30)],fill='#9bb3aa',outline='#3e565b',width=2)
    pressed=any(abs(t-q)<.16 for q in (4.3,14.1,15.55,17.05,18.55))
    d.ellipse((x-55+(3 if pressed else 0),y-87,x-35,y-65),fill='#fff0a5' if pressed else '#eb795e' if not burst else '#edc379',outline='#442f34',width=3)
    if powered:d.rectangle((x-51,y-83,x-40,y-78),fill='#ffe0a5')
    for xx in (x-35,x+30):
        for yy in (y-161,y-9):d.ellipse((xx-3,yy-3,xx+4,yy+4),fill='#d0dbbe',outline='#475f63')
    for j in range(4):d.line((x-26,y-25+j*5,x+24,y-25+j*5),fill='#789990',width=2)
def build(seed,episode,stream,k,title,moral,subtitle,plot,cause,worlds,cycle):
    n=k-3;identifier,genre,beats=META[n];profile=worlds[(cycle+(stream=='manual'))%len(worlds)]
    c1,c2=PALETTES[(cycle+k)%4];base=draw_world(seed,profile);rnd=random.Random(seed^781)
    # A gentle original atmospheric detail layer plus path pebbles; story props stay dominant.
    # No dynamic random scene changes: all particles and geometry have stable seeded positions.
    d=ImageDraw.Draw(base)
    for x in range(45,WW,52):
        yy=G-19-rnd.randrange(10);col=blend(WORLDS[profile][3],WORLDS[profile][4],.5)
        if rnd.random()<.78:
            d.polygon([(x,yy),(x+10,yy-3),(x+17,yy+1),(x+7,yy+3)],fill=tint(col,.8));d.line((x+2,yy,x+9,yy-3),fill=tint(col,1.18),width=1)
    floaters=[(rnd.randrange(WW),rnd.randrange(G-360,G-120),rnd.random()*math.tau,rnd.choice((2,2,3))) for _ in range(22)]
    if n==0:
        a=track([(0,620,0,'hold',1),(2.8,645,0,'surprise',1),(4,645,0,'idle',-1),(6,645,0,'hold',-1),(9.6,550,0,'hold',-1),(10.6,529,0,'crouch',-1),(12.1,529,0,'reach',-1),(13,534,0,'idle',1),(15,625,0,'walk',1),(17.3,625,0,'idle',-1),(20,622,0,'reach',-1),(21,622,0,'hold',-1),(22,622,0,'hold',1),(25,657,0,'hold',1),(27,657,0,'crouch',1),(28,660,0,'idle',1),(29,660,0,'walk',1),(33,882,0,'walk',1),(34,897,0,'cheer',-1),(36.5,897,0,'idle',-1),(38,897,0,'idle',-1)])
        b=track([(0,350,0,'idle',1),(4,350,0,'reach',1),(6.6,350,0,'reach',1),(12.5,350,0,'reach',1),(13.1,366,0,'walk',1),(16.8,485,0,'walk',1),(17.2,527,0,'idle',1),(19,541,0,'reach',1),(20,558,0,'reach',1),(21.1,558,0,'idle',1),(25.2,602,0,'walk',1),(28.2,635,0,'idle',1),(30.3,635,0,'walk',1),(34,842,0,'walk',1),(35,842,0,'cheer',1),(38,842,0,'idle',1)])
        cam=[(0,608,740,1.36),(3,663,735,1.4),(6,526,740,1.35),(10,484,740,1.48),(16.5,532,735,1.5),(21,575,738,1.6),(26,710,735,1.42),(29,740,735,1.40),(34,855,735,1.62),(38,875,735,1.60)]
        e=[(10.9,'wood',-14),(13.2,'wheel',-20),(15.1,'landing',-16),(19.3,'wood',-15),(27,'wood',-12),(28,'tap',-20),(32.4,'landing',-18),(32.9,'landing',-19)]
    elif n==1:
        a=track([(0,270,0,'run',1),(3,402,0,'surprise',1),(4.7,455,0,'walk',1),(5.6,492,0,'jump',1),(6.6,508,-46,'reach',1),(7.4,492,-32,'surprise',-1),(8.4,453,0,'fall',-1),(9.8,453,0,'crouch',1),(12,453,0,'idle',1),(14,417,0,'crouch',1),(15,445,0,'hold',1),(16.5,478,0,'reach',1),(17.8,436,0,'crouch',1),(19,475,0,'hold',1),(20.7,496,0,'reach',1),(21.7,462,0,'crouch',1),(23.8,516,0,'reach',1),(25,490,0,'idle',1),(26,490,0,'jump',1),(27,508,-48,'crouch',1),(28,536,-48,'jump',1),(29,552,-96,'crouch',1),(29.6,576,-96,'jump',1),(30.3,601,-144,'crouch',1),(31.2,615,-144,'jump',1),(32,665,-180,'crouch',1),(33,682,-180,'reach',1),(34,682,-180,'hold',-1),(35,682,-180,'cheer',-1),(38,682,-180,'idle',-1)])
        b=track([(0,245,0,'idle',1),(4,330,0,'walk',1),(11,350,0,'walk',1),(13,379,0,'reach',1),(14.3,383,0,'crouch',1),(16.8,554,0,'reach',-1),(17.7,575,0,'crouch',-1),(20.7,577,0,'reach',-1),(22.4,600,0,'crouch',-1),(24,604,0,'reach',-1),(25,400,0,'walk',1),(28,467,0,'idle',1),(32.8,500,-48,'jump',1),(34.5,550,-96,'climb',1),(35,599,-144,'climb',1),(36.4,638,-180,'cheer',1),(38,638,-180,'idle',1)])
        cam=[(0,445,710,1.43),(3,525,705,1.52),(7,521,705,1.48),(10,496,735,1.38),(14,475,735,1.43),(22,525,710,1.47),(26,548,695,1.52),(30.5,609,630,1.60),(35,653,585,1.68),(38,654,585,1.68)]
        e=[(6.1,'swoosh',-23),(7.2,'wood',-16),(8.5,'landing',-12),(9.1,'wood',-15),(15.9,'wood',-15),(16.8,'wood',-15),(19.5,'wood',-15),(20.4,'wood',-15),(23,'wood',-14),(24,'wood',-14),(26.1,'swoosh',-23),(27,'landing',-17),(28.1,'swoosh',-23),(29,'landing',-17),(30.3,'landing',-17),(32,'landing',-17),(33.5,'reward',-16)]
    else:
        a=track([(0,150,0,'run',1),(3.1,354,0,'surprise',1),(4.2,369,0,'reach',1),(5.2,369,0,'idle',1),(6.8,501,0,'walk',1),(8.2,540,0,'reach',1),(8.8,540,0,'hold',1),(10.8,540,0,'idle',-1),(12.8,378,0,'walk',1),(14,369,0,'reach',1),(14.7,369,0,'idle',1),(15.5,369,0,'reach',1),(16.2,369,0,'idle',1),(17,369,0,'reach',1),(17.8,369,0,'idle',1),(18.5,369,0,'reach',1),(19.2,369,0,'surprise',1),(22,497,0,'run',1),(23.6,552,0,'surprise',1),(24.4,583,0,'fall',1),(26.2,583,0,'crouch',-1),(27.1,583,0,'idle',-1),(30,617,0,'reach',1),(31.3,617,0,'hold',-1),(33,617,0,'reach',-1),(34.1,617,0,'cheer',-1),(35.8,617,0,'idle',-1),(38,617,0,'idle',-1)])
        b=track([(0,660,0,'idle',-1),(6,660,0,'idle',-1),(9,651,0,'reach',-1),(12,651,0,'idle',-1),(20,651,0,'surprise',-1),(23.4,651,0,'surprise',-1),(25.6,628,0,'crouch',-1),(27.8,640,0,'idle',-1),(29.5,662,0,'cheer',1),(31.2,662,0,'hold',-1),(34.1,662,0,'idle',-1),(38,662,0,'idle',-1)])
        cam=[(0,220,740,1.60),(3,426,705,1.57),(6,486,718,1.57),(9,558,735,1.58),(12,453,715,1.51),(18,453,715,1.51),(21,551,722,1.48),(24,597,736,1.62),(28,610,735,1.66),(35,650,733,1.58),(38,650,733,1.58)]
        e=[(4.3,'tap',-14),(4.6,'gear',-20),(5.3,'reward',-18),(6.5,'impact',-24),(14.1,'tap',-15),(15.55,'tap',-15),(17.05,'tap',-15),(18.55,'tap',-15),(19.0,'gear',-19),(22.6,'swoosh',-23),(24.4,'landing',-12),(25,'comic_pop',-20)]
    cues=[{'time':t,'name':kind,'gain':g,'pan':0} for t,kind,g in e]
    for tr in (a,b):
        j=0
        for p,q in zip(tr,tr[1:]):
            if p[3] not in ('walk','run') or abs(q[1]-p[1])<22:continue
            count=max(1,round(abs(q[1]-p[1])/34))
            for z in range(count):
                cues.append({'time':p[0]+(q[0]-p[0])*(z+.25)/count,'name':'stone'+str(j%4),'gain':-23 if p[3]=='run' else -26,'pan':-.15 if tr is a else .15});j+=1
    def frame(i):
        t=i/FPS;im=base.copy();d=ImageDraw.Draw(im)
        for px,py,ph,sz in floaters:
            xx=(px+t*4+10*math.sin(t*.5+ph))%WW;yy=py+9*math.sin(t*.7+ph)
            if math.sin(t*1.0+ph)>.42:d.rectangle((xx,yy,xx+sz,yy+sz),fill=blend(WORLDS[profile][1],(246,235,165),.48))
        ax,ay=xy(a,t);bx,by=xy(b,t)
        if n==0:
            canal(d,t,t>=27.05)
            # Rut sits exactly beneath the right wheel, and closes when the plank is placed.
            d.ellipse((459,G-3,497,G+13),fill='#414f49',outline='#294246',width=2)
            if 11.4<=t<17.2:plank(d,483,G-5,142,9)
            xx=438+128*unit(t,13,16.8);cart(d,xx,G,t,13<t<16.8,2 if t<19.6 else 1)
            if t>27:draw_animal(d,954,G,t,'fox',.84,-1)
            if 11.5<t<12.2:dot_sparks(d,483,G-12,t,11.5,12.2)
        elif n==1:
            # High crystal stands on a visible, solid shelf.
            for yy in range(G-180,G,36):
                for xx in range(640,785,36):cube(d,xx,yy,35,(107,128,126),8)
            d.rectangle((637,G-182,799,G-174),fill='#b2c9b0',outline='#738b75',width=2)
            if t<33.5:gem(d,717,G-211,17,(110,223,192))
            # Six numbered positions are never shown to audience: they are actual reusable crates.
            starts=[(524,G),(545,G-48),(568,G-96),(390,G),(431,G),(472,G)]
            scatter=[(446,G),(499,G),(549,G),(390,G),(431,G),(472,G)]
            targets=[(500,G),(548,G),(596,G),(548,G-48),(596,G-48),(596,G-96)]
            installs=[(14.4,16.3),(15.6,17.7),(17.8,19.5),(19,21.3),(21.2,22.9),(22.1,24.1)]
            for j in range(6):
                xx,yy=starts[j]
                if j<3 and 6.4<t<9.5:
                    u=unit(t,6.4+j*.2,9.5);xx=lerp(starts[j][0],scatter[j][0],u);yy=lerp(starts[j][1],scatter[j][1],u)-math.sin(u*math.pi)*(12+j*9)
                elif t>=9.5:xx,yy=scatter[j]
                if t>installs[j][0]:
                    u=unit(t,*installs[j]);xx=lerp(scatter[j][0],targets[j][0],u);yy=lerp(scatter[j][1],targets[j][1],u)-math.sin(u*math.pi)*35
                block_crate(d,xx,yy,46,(162+j%2*13,126+j%2*8,84),10)
            if 8.2<t<9.5:dot_sparks(d,485,G-14,t,8.2,9.5,(210,177,131))
            if t>31:draw_animal(d,779,G-180,t,'bee',.8,-1)
        else:
            power=4.3<t<9 or 14<t<25
            dispenser(d,438,G,t,power,18.6<t<23.5)
            # A physical apple exits the chute, falls under gravity, and is picked up before the overflow.
            if 5.2<t<8.25:
                u=unit(t,5.2,6.55);apple(d,lerp(518,565,u),lerp(G-55,G-14,u),1.16)
            # Rippling cascade: every apple is tied to the four visible presses and settles at a stable position.
            for j in range(19):
                start=14.45+j*.33
                if t<start:continue
                u=max(0,min(1,(t-start)/(1.2+(.12*(j%3)))));xend=509+(j%7)*24+((j*13)%9)-4;layer=j//7;yend=G-11-layer*(14+(j%4))-((j*7)%5)
                xx=lerp(518,xend,u);yy=lerp(G-49,yend,u)-math.sin(u*math.pi)*30
                if t>28.7+j*.16 and j in (4,8,11,16):continue
                apple(d,xx,yy,1.03)
            if t>=27.5:
                pigx=lerp(798,692,unit(t,27.5,30.4));draw_animal(d,pigx,G,t,'pig',1.02,-1,t<30.4)
                if 30.4<t<31.4:dot_sparks(d,691,G-52,t,30.4,31.4,(255,215,152))
            if 21<t<22.3:dot_sparks(d,518,G-62,t,21,22.3)
        for xx,yy in [(ax,ay),(bx,by)]:d.ellipse((xx-25,yy-4,xx+25,yy+5),fill=(53,64,50))
        press_hand=(393,G-77) if n==2 and any(abs(t-q)<.23 for q in (4.3,14.1,15.55,17.05,18.55)) else None
        ha=actor(d,a,t,0,c1,(204,101,61),'amber',hold=press_hand);hb=actor(d,b,t,0,c2,(117,151,213),'teal')
        if n==0:
            if t<11.35:plank(d,ha[0],ha[1],146,10)
            elif 19.6<t<20.8:plank(d,hb[0],hb[1],146,10)
            elif 20.8<=t<27.05:plank(d,ha[0],ha[1],146,10)
        elif n==1 and t>33.5:gem(d,*ha,13,(110,223,192))
        elif n==2:
            if 8.25<t<10.5:apple(d,*ha,1.20)
            if t>31.2:apple(d,*ha,1.18);apple(d,*hb,1.05)
        v,w,u=segment(cam,t);cx,cy,z=[lerp(v[j],w[j],smooth(u)) for j in (1,2,3)];cw,ch=round(W/z),round(H/z)
        l=round(max(0,min(WW-cw,cx-cw/2)));top=round(max(0,min(H-ch,cy-ch*.58)))
        out=im.crop((l,top,l+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
        if t>=35.4:
            dr=ImageDraw.Draw(out);dr.rounded_rectangle((35,1054,685,1187),radius=19,fill='#223b3e',outline='#c2d9bd',width=3)
            dr.text((360,1094),moral,font=font(30),fill='#fff2bf',anchor='mm');dr.text((360,1145),subtitle,font=font(23),fill='#d5e9da',anchor='mm')
        return out
    ambience='room' if WORLDS[profile][5] in ('chamber','moon','forge') else 'wind'
    manifest={'version':'6.2','visuals':'Original textured voxel perspective, layered scenery, cast/contact shadows, detailed story props', 'title':title,'lesson':moral,'plot':plot,'plot_id':identifier,'genre':genre,'visual_beats':beats,'cause_and_effect':cause,'template':k,'world':WORLDS[profile][0],'seed':seed,'episode':episode,'stream':stream,'frames':FPS*DUR,'duration_seconds':DUR,'width':W,'height':H,'fps':FPS,'dialogue':False,'audio':'Recorded Foley only; no music or synthesized effects','scene_timing':[{'start':t,'end':min(t+3,DUR),'ambience':ambience} for t in range(0,DUR,3)],'sound_cues':sorted(cues,key=lambda x:x['time'])}
    return manifest,frame
