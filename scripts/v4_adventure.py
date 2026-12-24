"""V4 native portrait episodic voxel adventure, unique ordered story combinations.
Original assets, six action stages, physical object interactions, reaction cues."""
import argparse,json,math,random,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from v4_assets import *
from v4_rig import actor,xy,pixline
from render import segment,smooth,lerp
FPS=30
# Each family has a different goal, order and finale setup. Twist stages are not title swaps.
FAMILIES=[
 ('Find the Lost Cub','Rescue a stranded creature and guide it home.',('rescue','mine','craft','bridge','gate')),
 ('The Sky Parcel','Carry a crystal package through an impossible delivery route.',('collect','lift','cart','portal','nest')),
 ('The Last Lantern','Relight a failing lantern in a strange world.',('chest','mine','craft','portal','machine')),
 ('The Tiny Gardener','Retrieve water, protect the seed and grow a sanctuary.',('collect','water','creature','plant','nest')),
 ('Clockwork Chase','Recover a stolen key from a mischievous guardian.',('chase','cart','magnet','gate','rescue')),
 ('Crystal Courier','Carry an unstable energy crystal across wild terrain.',('mine','bridge','lift','magnet','portal')),
 ('The Missing Egg','Find an egg and return it to the waiting creature.',('nest','chase','cart','bridge','rescue')),
 ('The Vault Escape','Break out of a room using tools, switches and a safe route.',('gate','craft','climb','portal','chest')),
 ('The Broken Machine','Fix a machine with parts collected across different worlds.',('machine','mine','cart','craft','gate')),
 ('The Secret Garden','Find an eccentric creature and unlock its hidden treasure.',('creature','plant','water','bridge','chest')),
]
TWISTS=('jammed lift','runaway gem','blocked route','reversed magnet','unexpected companion')
TWIST_STAGES=('lift','chase','gate','magnet','creature')
ENDINGS=('share treasure','surprise baby','role reversal','launch escape','gift return')
STAGE_NAMES={'rescue':'Rescue','mine':'Mine','craft':'Build','bridge':'Cross','gate':'Unlock','collect':'Collect','lift':'Rise','cart':'Ride','portal':'Travel','nest':'Return','chest':'Open','machine':'Repair','water':'Water','creature':'Befriend','plant':'Grow','chase':'Chase','magnet':'Pull','climb':'Climb'}
def selection(ep,stream):
 n=max(0,ep-1)+(125 if stream=='manual' else 0);slot=n%250
 return slot%10,(slot//10)%5,(slot//50)%5,(slot+n//250)%15
def tr(points):return [[float(t),float(x),float(y),p,int(f)] for t,x,y,p,f in points]
def prop(trk,t):
 a,b,u=segment(trk,t);return [lerp(a[i],b[i],smooth(u)) for i in (1,2)]
def track_generic(kind,twist):
 # 0..6 seconds. The rig's feet and all physical objects use the same coordinate frame.
 a=tr([(0,105,G,'run',1),(.65,205,G,'run',1),(1.25,253,G,'reach',1),(2,253,G,'surprise',1),(2.6,247,G,'crouch',1),(3.15,247,G,'reach',1),(4.0,247,G,'hold',1),(4.8,247,G,'cheer',1),(6,247,G,'idle',1)])
 b=tr([(0,615,G,'idle',-1),(1.8,615,G,'surprise',-1),(2.7,540,G,'walk',-1),(3.5,500,G,'reach',-1),(4.4,470,G,'cheer',-1),(6,475,G,'idle',-1)])
 o=[[0,350,G-45],[6,350,G-45]]
 if kind=='mine':
  a=tr([(0,100,G,'run',1),(.95,262,G,'reach',1),(1.5,262,G,'hold',1),(2.1,263,G,'reach',1),(2.75,263,G,'crouch',1),(3.3,263,G,'reach',1),(3.95,263,G,'hold',1),(4.65,263,G,'cheer',1),(6,263,G,'hold',1)])
  o=[[0,350,G-54],[3.0,350,G-54],[3.8,300,G-75],[6,300,G-75]]
 elif kind=='bridge':
  a=tr([(0,90,G,'run',1),(1,217,G,'crouch',1),(1.6,268,G-85,'jump',1),(2.15,217,G,'crouch',1),(2.8,217,G,'reach',1),(3.5,217,G,'cheer',1),(4.0,245,G,'run',1),(5.0,480,G,'run',1),(6,500,G,'cheer',1)])
  b=tr([(0,600,G,'idle',-1),(2,600,G,'surprise',-1),(3,560,G,'crouch',-1),(4,530,G,'cheer',-1),(6,585,G,'idle',-1)])
  o=[[0,506,G-40],[6,506,G-40]]
 elif kind in ('lift','climb'):
  a=tr([(0,100,G,'run',1),(1.25,330,G,'crouch',1),(2.1,330,G,'reach',1),(3.7,330,G-200,'climb' if kind=='climb' else 'idle',1),(4.4,373,G-200,'reach',1),(5.1,410,G-200,'hold',1),(6,410,G-200,'cheer',1)])
  b=tr([(0,530,G-200,'idle',-1),(2,530,G-200,'surprise',-1),(3.5,530,G-200,'reach',-1),(5,528,G-200,'cheer',-1),(6,528,G-200,'idle',-1)])
  if kind=='lift' and twist==0: # mechanically jam and reverse, then friend operates override
   a=tr([(0,100,G,'run',1),(1.05,330,G,'crouch',1),(1.4,330,G,'reach',1),(2.15,330,G-82,'idle',1),(2.50,330,G-82,'surprise',1),(2.8,330,G-42,'crouch',1),(3.25,330,G-42,'surprise',1),(3.55,330,G-42,'crouch',1),(4.35,330,G-200,'idle',1),(4.8,390,G-200,'reach',1),(5.25,410,G-200,'hold',1),(6,410,G-200,'cheer',1)])
   b=tr([(0,530,G-200,'idle',-1),(2.3,530,G-200,'surprise',-1),(2.9,460,G-200,'walk',-1),(3.5,450,G-200,'reach',-1),(4.1,450,G-200,'cheer',-1),(5.1,520,G-200,'walk',1),(6,528,G-200,'cheer',-1)])
  o=[[0,450,G-260],[4,450,G-260],[6,432,G-250]]
 elif kind in ('cart','chase'):
  a=tr([(0,75,G,'run',1),(.9,170,G,'crouch',1),(1.5,205,G-48,'jump',1),(2,240,G,'crouch',1),(3.1,400,G,'run',1),(3.6,450,G-74,'jump',1),(4.2,510,G,'crouch',1),(5,565,G,'reach',1),(6,565,G,'hold',1)])
  b=tr([(0,630,G,'idle',-1),(2.5,630,G,'surprise',-1),(4.1,630,G,'reach',-1),(6,640,G,'cheer',-1)])
  o=[[0,140,G-24],[1.4,260,G-70],[2.5,350,G-20],[3.9,480,G-75],[5,602,G-42],[6,602,G-42]]
 elif kind=='portal':
  a=tr([(0,110,G,'run',1),(1.4,305,G,'reach',1),(2.0,305,G,'crouch',1),(2.6,350,G,'jump',1),(2.73,545,G,'jump',-1),(3.25,508,G,'crouch',-1),(4,470,G,'surprise',-1),(4.7,470,G,'hold',1),(6,470,G,'cheer',1)])
  b=tr([(0,630,G,'idle',-1),(2.6,630,G,'surprise',-1),(3.6,617,G,'reach',-1),(5,600,G,'cheer',-1),(6,600,G,'idle',-1)])
 elif kind=='magnet':
  a=tr([(0,90,G,'run',1),(1.0,260,G,'reach',1),(1.8,260,G,'surprise',1),(2.5,260,G,'crouch',1),(3.3,260,G,'jump',1),(3.9,260,G,'reach',1),(4.7,260,G,'hold',1),(6,260,G,'cheer',1)])
  o=[[0,350,G-48],[1.2,370,G-170],[2.1,370,G-215],[3,390,G-200],[4.4,306,G-52],[6,306,G-52]]
 elif kind=='water':
  o=[[0,350,G-220],[1.1,350,G-190],[2.7,350,G-48],[6,350,G-50]]
 elif kind=='plant':
  o=[[0,350,G-12],[2,350,G-12],[4,350,G-190],[6,350,G-190]]
 elif kind in ('rescue','gate','nest','creature'):
  a=tr([(0,100,G,'run',1),(1.1,240,G,'surprise',1),(1.8,240,G,'reach',1),(2.5,240,G,'crouch',1),(3.4,267,G,'reach',1),(4.3,293,G,'hold',1),(5,300,G,'cheer',1),(6,300,G,'idle',1)])
  o=[[0,385,G-45],[6,385,G-45]]
 return a,b,o
def frame_stage(seed,kind,profile,twist,creature_id,stage_i,final,ending,colors):
 rng=random.Random(seed);name=WORLDS[profile][0];arch=kind in ('gate','climb','machine','mine','magnet','rescue','chest') or profile in (4,6,7,11,14)
 base=bg_world(seed,profile,arch,((260,450),) if kind=='bridge' else ())
 c1,c2=colors;a,b,o=track_generic(kind,twist)
 # final payoff changes physical actions and prop state rather than merely renaming.
 if final:
  a=tr([(0,110,G,'run',1),(1.3,245,G,'reach',1),(2.1,245,G,'hold',1),(3.2,245,G,'cheer',1),(4.1,245,G,'surprise' if ending in (1,2,3) else 'cheer',1),(5.1,205 if ending==3 else 245,G-65 if ending==3 else G,'jump' if ending==3 else 'cheer',1),(6,245,G,'cheer',1)])
  b=tr([(0,610,G,'walk',-1),(1.6,470,G,'reach',-1),(2.6,470,G,'hold',-1),(3.4,470,G,'cheer',-1),(4.5,470,G,'surprise' if ending in (1,2,3) else 'cheer',-1),(5.3,470,G,'cheer',-1),(6,470,G,'cheer',-1)])
  o=[[0,350,G-70],[6,350,G-70]]
 mirror=(seed+stage_i)%3==1
 cues=[]
 def cue(t,e,gain=None,x=360):
  cues.append({'t':round(t,3),'name':e,'gain':gain,'pan':round(((x-360)/440)*(-1 if mirror else 1),2)})
 for trk,who in ((a,'amber'),(b,'teal')):
  idx=0
  for p,q in zip(trk,trk[1:]):
   tt,x,y,pose,f=p;end,xx,yy,pp,_=q
   if pose in ('walk','run') and abs(xx-x)>12:
    stride=48 if pose=='run' else 33;count=max(1,round(abs(xx-x)/(stride*.5)))
    for j in range(count):cue(tt+(end-tt)*(j+.24)/count,'stone'+str(idx%4),-19 if pose=='run' else -23,x);idx+=1
   if pose=='climb' and abs(yy-y)>15:
    for t in range(max(1,round(abs(yy-y)/60))):cue(tt+(end-tt)*(t+.2)/max(1,round(abs(yy-y)/60)),'rung',-22,x)
   if pp=='jump':cue(end-.10,'whoosh',-19,x)
   if pp=='crouch' and pose=='jump':cue(end,'landing',-12,xx)
  # Restrained character reactions anchored to visual pose changes.
  for ii,p in enumerate(trk):
   if p[3]=='surprise' and (ii==0 or trk[ii-1][3]!='surprise'):cue(p[0]+.06,'gasp_'+who,-18,p[1]);break
 if final:cue(3.25,'yay_amber',-15,245);cue(3.55,'yay_teal',-16,470)
 else:
  if stage_i%3==1:cue(2.08,'hmm_amber',-20,250)
  if stage_i%3==2:cue(4.82,'yay_amber',-17,250)
 action={'mine':[(1.5,'metal'),(2.2,'landing'),(3.3,'metal'),(3.7,'crystal')],
 'craft':[(1.5,'wood'),(2.6,'wood'),(3.5,'latch'),(4.2,'crystal')],
 'bridge':[(3.0,'wood'),(3.25,'wood'),(3.5,'wood'),(3.75,'wood'),(5,'landing')],
 'gate':[(1.8,'latch'),(3.4,'gate'),(4.2,'crystal')],
 'rescue':[(1.2,'chain'),(3.4,'gate'),(4.2,'crystal')],
 'lift':[(1.4,'metal'),(2.2,'gear'),(4,'landing')],
 'climb':[(1.4,'rung'),(4,'landing')],
 'cart':[(1.1,'gear'),(2.2,'wheel'),(3.6,'whoosh'),(4.9,'landing')],
 'chase':[(.8,'whoosh'),(2.4,'pop'),(4.7,'catch')],
 'portal':[(1.4,'latch'),(2.5,'whoosh'),(2.72,'whoosh'),(4.3,'crystal')],
 'magnet':[(1.2,'gear'),(2.2,'metal'),(4.4,'catch')],
 'water':[(1.2,'water'),(2.7,'water'),(4.4,'crystal')],
 'plant':[(1.3,'water'),(2.7,'growth'),(4.4,'wood')],
 'nest':[(1.2,'pop'),(3.4,'crystal'),(4.2,'catch')],
 'chest':[(1.3,'latch'),(3.4,'gate'),(4.2,'crystal')],
 'machine':[(1.4,'gear'),(3.3,'metal'),(4.4,'crystal')],
 'creature':[(1.3,'pop'),(3.3,'hmm_teal'),(4.4,'catch')],
 'collect':[(1.4,'catch'),(3.6,'pop'),(4.3,'crystal')]}
 for t,e in action.get(kind,[]):cue(t,e,-15 if e!='gear' else -20,350)
 if kind=='lift' and twist==0:cue(2.15,'metal',-13,330);cue(2.8,'landing',-15,330);cue(3.5,'latch',-14,408);cue(3.65,'gear',-18,330)
 if final:cue(2.15,'crystal',-12,350);cue(4.1,'whoosh' if ending==3 else 'pop',-13,350)
 def draw(t):
  im=base.copy();d=ImageDraw.Draw(im);x,y=prop(o,t);solved=t>=3.4
  if final:
   chest(d,350,G,t>=2);creature(d,550,G,t,creature_id,.85,-1)
   if 2<t<4:
    for j in range(4):gem(d,350+(j-1.5)*38,G-78-math.sin((t-2)*math.pi/2)*94,11)
   if t>=4:
    if ending==0:
     for i in range(2):gem(d,280+i*165,G-57,17)
    elif ending==1:creature(d,350,G,t,creature_id,.53,1)
    elif ending==2:creature(d,350,G,t,(creature_id+3)%10,1.35,-1)
    elif ending==3:
     for i in range(5):d.line((350+i*8,G-10,350+i*8,G-100-(t-4)*22),fill='#c8efe3',width=3)
     gem(d,350,G-98-(t-4)*50,19)
    else:gem(d,350,G-55,24,(247,180,88))
  elif kind=='mine':
   for ix in range(3):
    for iy in range(2):
     if t<1.5+ix*.65+iy*.25+1.1:
      cube(d,330+ix*36,G-36*(iy+1),36,(86,99,108),8);gem(d,346+ix*36,G-18-36*iy,8,(109,210,200))
  elif kind=='craft':bench(d,350,G); 
  elif kind=='bridge':
   for i in range(5):
    if t>=2.75+i*.25:cube(d,260+i*38,G,38,(144,104,68),6)
   gem(d,506,G-40,13)
  elif kind in ('gate','rescue'):
   xg=385;door=100*smooth(max(0,min(1,(t-3.3)/.55)))
   if t<.5:door=100*(1-smooth(t/.5))
   d.rectangle((xg-60,G-128,xg+60,G),fill='#253d49',outline='#a6b5b0',width=4)
   for i in range(6):d.rectangle((xg-52+i*20,G-122-door,xg-45+i*20,G-door),fill='#a3b1ad',outline='#334958',width=1)
   d.rectangle((xg-63,G-52-door,xg-47,G-30-door),fill='#eab673')
   if kind=='rescue':creature(d,xg+max(0,min(1,(t-4.1)/1.1))*137,G,t,creature_id,.8,1)
   else:gem(d,xg,G-62,15)
  elif kind in ('lift','climb'):
   for yy in range(G-250,G,32):d.rectangle((308,yy,352,yy+6),fill='#ad9672')
   d.line((308,G-250,308,G),fill='#ad9672',width=6);d.line((352,G-250,352,G),fill='#ad9672',width=6)
   ly=xy(a,t)[1] if t>=2 else G
   if kind=='lift':
    d.rectangle((290,ly,370,ly+15),fill='#b9a974',outline='#ece0be',width=2)
    if twist==0:
     d.rectangle((390,G-250,416,G-212),fill='#374a54',outline='#c7b994',width=2)
     d.ellipse((395,G-245,411,G-229),fill='#d97a66' if 2.15<t<3.6 else '#6dc9b5')
     if 2.1<t<3.5:
      for i in range(6):
       pp=(t*5+i/6)%1;xx=330+math.sin(i*3+t*4)*25;yy=ly+2+pp*45
       d.rectangle((xx,yy,xx+3,yy+3),fill='#f3bb76')
   d.rectangle((385,G-200,630,G-185),fill='#7b8c91',outline='#b1c3b9',width=3)
   gem(d,450,G-260,15)
  elif kind in ('cart','chase'):
   if kind=='cart':
    d.rectangle((0,G-14,W,G),fill='#596f72')
    for xx in range(10,W,35):d.rectangle((xx,G-13,xx+9,G-2),fill='#b3926b')
    ax,ay=xy(a,t);d.rounded_rectangle((ax-32,ay-16,ax+32,ay+6),radius=4,fill='#9a8065',outline='#d6c6a6',width=2)
    for xx in (ax-20,ax+20):d.ellipse((xx-8,ay-2,xx+8,ay+13),fill='#34464c',outline='#a6b0a3')
   else:creature(d,310+math.sin(t*2.8)*48,G,t,creature_id,.85,-1)
  elif kind=='portal':
   portal(d,350,G,t,t>1.3);portal(d,545,G,t,t>1.3)
  elif kind=='magnet':
   my=G-240;d.line((350,my+35,350,my-15,415,my-15,415,my+35),fill='#db8778' if not solved else '#68bfc9',width=16)
   for j in range(3):d.arc((330-j*10,my-15,435+j*10,my+90+j*14),0,180,fill='#c8ddbf',width=2)
  elif kind=='water':
   d.rectangle((309,G-190,384,G),fill='#3c7c91' if t<3 else '#407280',outline='#b5d9d1',width=3)
   for j in range(7):
    yy=G-16-j*18;d.line((314,yy+math.sin(t*5+j)*2,380,yy),fill='#6bbbc5',width=2)
  elif kind=='plant':
   gh=30+150*smooth(max(0,min(1,(t-2.25)/2.3)));d.line((350,G,350,G-gh),fill='#769e63',width=12)
   for j in range(4):
    yy=G-gh*(j+1)/5;cube(d,350+(-1)**j*(12+j*2),yy,22,(119,174,103),5)
   if t>3.8:gem(d,350,G-gh-10,16,(234,180,91))
  elif kind=='nest':
   chest(d,350,G,solved,.9);creature(d,410,G,t,creature_id,1.0,-1)
   d.ellipse((330,G-67,366,G-25),fill='#f0d4a2',outline='#ae9471',width=2)
  elif kind=='chest':chest(d,350,G,solved,1.2)
  elif kind=='machine':
   d.rounded_rectangle((318,G-156,420,G),radius=9,fill='#516672',outline='#bcc3b0',width=3)
   d.rectangle((332,G-143,406,G-97),fill='#263c4a')
   for i in range(4):d.rectangle((337+i*16,G-130,347+i*16,G-116),fill='#80c9b4' if solved or i<2 else '#c28064')
   d.ellipse((345,G-75,392,G-28),fill='#b99e68',outline='#283b46',width=3)
  elif kind=='creature':creature(d,350+max(0,t-3.4)*22,G,t,creature_id,1.0,-1)
  elif kind=='collect':gem(d,350,G-45-5*math.sin(t*4),18,(100,222,207))
  # Render actors and track tools/props directly at the hand on interaction beats.
  ha=actor(d,a,t,0,c1,(219,118,91),'amber')
  hb=actor(d,b,t,0,c2,(117,151,213),'teal')
  if not final:
   if kind=='mine' and t<3.7:tool(d,*ha,t,(122,209,203),'pick',math.sin(t*8)*.7)
   elif kind=='craft' and t<3.6:tool(d,*ha,t,(210,191,144),'hammer',math.sin(t*8)*.7)
   elif kind in ('gate','rescue','machine') and 2.8<t<3.8:gem(d,*ha,11)
   elif kind in ('chase','magnet','cart'):gem(d,x,y,13)
   elif kind=='water' and t>3:gem(d,*ha,12,(107,201,236))
   elif t>4.0 and kind not in ('plant','creature','bridge','nest'):gem(d,*ha,12)
  # Spatial action particles at key contacts, without copied game effects.
  for et in (1.4,3.4,4.4):
   dt=t-et
   if 0<=dt<.37:
    rr=random.Random(seed+int(et*100))
    for k in range(16):
     ang=rr.random()*math.tau;v=rr.uniform(30,150)
     px=350+math.cos(ang)*dt*v;py=G-60+math.sin(ang)*dt*v
     ss=max(1,4-int(dt*8));d.rectangle((px-ss,py-ss,px+ss,py+ss),fill=rr.choice(['#d9edcc','#edbf7c','#8bded3']))
  # camera zoom selected on object interactions; no aspect distortion.
  ax,ay=xy(a,t);bx,by=xy(b,t)
  # Keep the story readable: action close-up, then widen for the shared payoff.
  spread=max(ax,bx,350)-min(ax,bx,350)
  zoom=1.18+min(.38,max(0,(470-spread)/430))*math.sin(math.pi*t/6)**2
  if kind in ('mine','craft','chest','machine','rescue','gate','magnet'):
   zoom=max(zoom,1.22+.23*math.sin(math.pi*t/6)**2)
   focus=lerp((ax+350)/2,(ax+bx)/2,smooth(max(0,min(1,(t-4)/1.4))))
  else:focus=(min(ax,bx,350)+max(ax,bx,350))/2
  cw,ch=round(W/zoom),round(H/zoom);left=round(max(0,min(W-cw,focus-cw/2)))
  desired_y=(ay+by)/2-35
  top=round(max(0,min(H-ch,desired_y-ch*.56)))
  im=im.crop((left,top,left+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
  if mirror:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
  return im
 return draw,cues
def make(seed,episode,stream='daily',custom_plan=None):
 m,j,k,p=selection(episode,stream); title,goal,sequence=FAMILIES[m];r=random.Random(seed)
 # one of five twist stages inserted before resolution, plus genuinely different final action.
 stages=list(sequence[:4])+[TWIST_STAGES[j],sequence[4]]
 # 6 stages, final is a separate payoff, 7 x 5.7–6.3s -> 39–44 sec.
 stages.append('final')
 # Visiting environments without repeats per film, shifted by episode and twist.
 world_indices=[(p+i*4+j)%15 for i in range(len(stages))]
 colors=[((252,182,76),(80,210,204)),((244,137,101),(114,191,226)),((229,198,97),(144,178,237)),((240,151,193),(117,215,172))]
 c1,c2=colors[(m+k)%len(colors)];creature_id=(m+j+k)%10
 durations=[r.uniform(5.5,6.1) for _ in range(len(stages)-1)]+[r.uniform(5.6,6.2)]
 if custom_plan:
  title=custom_plan['title'];goal=custom_plan['plot'];j=custom_plan['twist'];k=custom_plan['ending']
  stages=[s['action'] for s in custom_plan['scenes']]
  world_indices=[s['world'] for s in custom_plan['scenes']]
  p=world_indices[0];creature_id=custom_plan['creature'];c1,c2=colors[custom_plan['palette']]
  durations=[s['seconds'] for s in custom_plan['scenes']]
 frames_per=[round(d*FPS) for d in durations];frames=sum(frames_per);dur=frames/FPS
 scenes=[];cues=[];timing=[];st=0
 for i,mechanic in enumerate(stages):
  f,n=frame_stage(seed+i*991,mechanic,world_indices[i],j,creature_id,i,i==len(stages)-1,k,(c1,c2))
  nframes=frames_per[i];duration=nframes/FPS
  for e in n:
   e=dict(e);e['time']=round(st/ FPS+e.pop('t')*duration/6,3)
   if e['time']<dur:cues.append(e)
  climate=WORLDS[world_indices[i]][5];ambience="room" if mechanic in ("rescue","gate","climb","mine","machine","magnet","chest") or climate in ("chamber","forge","moon") else "stream" if climate in ("reef","marsh") else "wind"
  timing.append({"start":st/FPS,"end":(st+nframes)/FPS,"ambience":ambience})
  scenes.append((f,st,nframes));st+=nframes
 # clean original progress ribbon: completed stages light up, current marker pulses.
 def render_frame(i):
  ix=next(k for k,(_,ss,n) in enumerate(scenes) if ss<=i<ss+n)
  f,ss,n=scenes[ix]; t=(i-ss)/n*6;im=f(t);d=ImageDraw.Draw(im)
  base_x=(W-len(stages)*44)//2; y=55
  d.rounded_rectangle((base_x-16,y-12,base_x+len(stages)*44+4,y+31),radius=16,fill='#233440',outline='#aabdb6',width=2)
  for a in range(len(stages)):
   x=base_x+a*44; c='#7cc9bc' if a<ix else '#f3c278' if a==ix else '#506670'
   d.rounded_rectangle((x,y-3,x+30,y+23),radius=6,fill=c,outline='#d8dfc0' if a==ix else '#273942',width=2)
   if a<ix:d.line((x+7,y+9,x+13,y+15,x+23,y+4),fill='#214a48',width=3)
   if a==ix:
    if stages[a] in ('mine','craft','machine'):d.line((x+9,y+17,x+22,y+3),fill='#d6b88a',width=3);d.line((x+14,y+2,x+24,y+7),fill='#e0eee0',width=4)
    elif stages[a] in ('chest','gate','rescue','final'):d.rectangle((x+7,y+2,x+23,y+18),fill='#876c51',outline='#ead9b5',width=2);d.rectangle((x+13,y+8,x+17,y+13),fill='#edd294')
    elif stages[a]=='portal':d.ellipse((x+8,y+1,x+22,y+19),outline='#d7baf2',width=3)
    else:gem(d,x+15,y+10,7,(249,229,165))
  return im
 plan={'title':title,'plot':goal+' Twist: '+TWISTS[j]+'. Ending: '+ENDINGS[k]+'.','story_type':'chamber-adventure' if m in (4,7,8) else 'multi-world-speedrun','story_id':f'{m+1:02}-{j+1}-{k+1}','combination_id':f'{m+1:02}-{j+1}-{k+1}-{p+1:02}','family':title,'twist':TWISTS[j],'ending':ENDINGS[k],'stages':stages,'worlds':[WORLDS[x][0] for x in world_indices],'environment':WORLDS[p][0],'seed':seed,'episode':episode,'stream':stream,'fps':FPS,'width':W,'height':H,'frames':frames,'duration_seconds':dur,'dialogue':False,'audio':'CC0 Foley and short expressive reaction recordings; no music','scene_timing':timing,'sound_cues':sorted(cues,key=lambda x:x['time']),'version':'4.0'}
 if custom_plan:
  plan.update({"version":"5.0","title":title,"plot":goal,"story_type":"directed-scene-plan","story_id":"custom","combination_id":"custom","family":"AI or manual director","director_plan":custom_plan})
 return plan,render_frame
def main():
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--episode',type=int,required=True);p.add_argument('--stream',default='daily',choices=['daily','manual']);p.add_argument('--output',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--preview',type=float);p.add_argument('--plan',type=Path);a=p.parse_args()
 custom=None
 if a.plan:
  from v5_plan import load
  custom=load(a.plan)
 plan,frame=make(a.seed,a.episode,a.stream,custom);n=plan['frames']
 if a.preview:n=min(n,round(a.preview*FPS));plan['frames']=n;plan['duration_seconds']=n/FPS
 a.output.parent.mkdir(parents=True,exist_ok=True)
 from v4_foley import mix
 with tempfile.TemporaryDirectory() as temp:
  audio=Path(temp)/'foley.wav';mix(plan,audio)
  cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-i',str(audio),'-c:v','libx264','-preset','fast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(a.output)]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
  try:
   for i in range(n):proc.stdin.write(frame(i).tobytes())
   proc.stdin.close()
   if proc.wait():raise RuntimeError('render failure')
  except BaseException:proc.kill();proc.wait();raise
 a.manifest.write_text(json.dumps(plan,indent=2));print(json.dumps({k:v for k,v in plan.items() if k!='sound_cues'},indent=2))
if __name__=='__main__':main()
