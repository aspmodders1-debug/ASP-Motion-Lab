"""Continuous, causally linked original shorts. No music, no generated audio.
Existing CC0 Foley only. Episodic variations change world, companion and palette;
six individually choreographed stories, not arbitrary stage permutations.
"""
import argparse, json, math, random, subprocess, tempfile, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from v4_assets import WORLDS, tile, tint, blend, cube, creature, gem
from v4_rig import actor, xy
from render import segment, smooth, lerp
from v6_foley_fallback import mix

W,H,G,FPS,WW,DUR=720,1280,800,30,1640,38
TEMPLATES=[
 ('The Little Rescuer','HELPING OTHERS MATTERS','A kindness can come back to you.',
  'Amber frees a trapped companion; the companion later releases Amber from a stalled lift.',
  'A door opens when a character operates the nearby lever. The freed companion operates the lift switch.',(0,5,12,13)),
 ('The Patient Gardener','GOOD THINGS TAKE TIME','Care a little. Grow a lot.',
  'Amber tries to grow a seed, discovers it needs water, carries water back and waits; fruit grows to share.',
  'The plant is watered before growing; impatient waiting changes into patient care.',(0,1,8,10)),
 ('The Two Keys','TOGETHER WE GO FURTHER','Two small efforts. One big win.',
  'Amber tries one pressure plate, but the gate stays locked. Teal holds the other plate to open the gate; both receive the prize.',
  'Two switches must be held simultaneously; no individual shortcut opens the gate.',(4,7,9,11)),
]
from v6_story_extra import EXTRA_TEMPLATES,build as build_extra
TEMPLATES += EXTRA_TEMPLATES
PALETTES=[((252,182,76),(80,210,204)),((244,137,101),(114,191,226)),((229,198,97),(144,178,237)),((240,151,193),(117,215,172))]
def unit(t,a,b):return smooth(max(0,min(1,(t-a)/(b-a))))
def track(points):return [(t,x,G+y,s,f) for t,x,y,s,f in points]
def font(size):
 try:return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
 except OSError:return ImageFont.load_default()
from v6_voxel_detail import draw_world
def chest(d,x,y,opened,scale=1):
 w=round(72*scale);h=round(46*scale);dep=round(17*scale);l=x-w//2;r=x+w//2;top=y-h
 d.polygon([(r,top),(r+dep,top-dep//2),(r+dep,y-dep//2),(r,y)],fill='#62412e',outline='#382b24',width=2)
 d.rectangle((l,top,r,y),fill='#a36939',outline='#392d26',width=3)
 for j in range(4):
  yy=top+5+j*max(5,h//5)
  d.line((l+4,yy,r-3,yy),fill='#7c4e2f',width=2)
  d.line((l+5,yy+2,r-4,yy+2),fill='#c48e4d',width=2)
 for xx in (l+2,r-9):
  d.rectangle((xx,top+1,xx+7,y-2),fill='#614b37',outline='#3d332a',width=1)
  for yy in (top+6,y-7):d.rectangle((xx+2,yy,xx+4,yy+2),fill='#debc7c')
 if opened:
  d.polygon([(l,top),(l+dep,top-dep//2),(r+dep,top-dep//2),(r,top)],fill='#252b2a',outline='#64412e',width=2)
  d.polygon([(l,top),(l+dep,top-dep//2-23),(r+dep,top-dep//2-23),(r,top)],fill='#996c42',outline='#3d3028',width=3)
  d.line((l+dep,top-dep//2-23,r+dep,top-dep//2-23),fill='#edc18a',width=3)
 else:
  d.polygon([(l,top),(l+dep,top-dep//2),(r+dep,top-dep//2),(r,top)],fill='#bc874e',outline='#473426',width=2)
  d.line((l+6,top-1,l+dep+6,top-dep//2),fill='#dfac66',width=2)
  d.line((r-9,top-1,r+dep-9,top-dep//2),fill='#6d4a32',width=3)
 d.rectangle((x-8,top-2,x+8,top+13),fill='#d0b584',outline='#705b43',width=2)
 d.rectangle((x-2,top+3,x+2,top+7),fill='#594a3b')
def lever(d,x,y,on):
 d.polygon([(x-20,y-39),(x-8,y-48),(x+31,y-48),(x+20,y-39)],fill='#9caa9d',outline='#47605d',width=2)
 d.rectangle((x-20,y-39,x+20,y),fill='#586c70',outline='#b1bbad',width=2)
 d.polygon([(x+20,y-39),(x+31,y-48),(x+31,y-9),(x+20,y)],fill='#3a5057',outline='#4e6667',width=2)
 for i in range(4):
  yy=y-31+i*8;d.line((x-16,yy,x+12,yy),fill='#506267',width=1)
 d.line((x,y-30,x+(-13 if on else 13),y-62),fill='#cdb586',width=8)
 d.ellipse((x+(-20 if on else 6),y-70,x+(-6 if on else 20),y-54),fill='#86d3a2' if on else '#e7866f',outline='#324d4b',width=2)
def gate(d,x,open):
 # solid stone/metal housing stays grounded, the bars physically lift.
 d.rectangle((x-52,G-160,x+52,G),fill='#294246',outline='#93a5a1',width=3)
 for xx in (x-58,x+46):
  d.rectangle((xx,G-177,xx+13,G),fill='#6b8583',outline='#344e53',width=2)
  d.polygon([(xx,G-177),(xx+10,G-184),(xx+23,G-184),(xx+13,G-177)],fill='#a6b6ab')
  for yy in range(G-170,G,23):d.line((xx+2,yy,xx+10,yy),fill='#9cb0a2',width=1)
 d.rectangle((x-59,G-178,x+59,G-160),fill='#819a92',outline='#3a5558',width=2)
 for j in range(6):
  y=-150*open;xx=x-48+j*18
  d.rectangle((xx,G-147+y,xx+7,G+y),fill='#829e9a',outline='#bed0c5',width=1)
  d.polygon([(xx+7,G-147+y),(xx+11,G-150+y),(xx+11,G-3+y),(xx+7,G+y)],fill='#49676b')
  for yy in range(round(y+G-138),round(y+G),23):d.line((xx+2,yy,xx+5,yy),fill='#607d7c',width=1)
def plate(d,x,on):
 d.rectangle((x-45,G-15,x+45,G+2),fill='#586970',outline='#b1bcb1',width=3)
 d.rectangle((x-39,G-14 if on else G-23,x+39,G-7 if on else G-15),fill='#82d59b' if on else '#dd9373')
def heart(d,x,y):
 d.polygon([(x,y+11),(x-13,y-2),(x-13,y-11),(x-6,y-15),(x,y-8),(x+6,y-15),(x+13,y-11),(x+13,y-2)],fill='#ef987c',outline='#6f4652',width=2)
def make(seed,episode,stream):
 k=(episode-1)%len(TEMPLATES); title,moral,subtitle,plot,cause,worlds=TEMPLATES[k]
 cycle=(episode-1)//len(TEMPLATES)
 if k>=3:return build_extra(seed,episode,stream,k,title,moral,subtitle,plot,cause,worlds,cycle)
 profile=worlds[(cycle+(stream=='manual'))%len(worlds)]
 c1,c2=PALETTES[(cycle+k)%4];pet=(cycle%4)*2
 if k==0:
  a=track([(0,100,0,'run',1),(2,260,0,'surprise',1),(4,260,0,'idle',1),(6,253,0,'reach',1),(7.2,253,0,'hold',1),(9,253,0,'cheer',1),(11,253,0,'walk',1),(16,720,0,'walk',1),(17.5,840,0,'idle',1),(19,840,0,'surprise',1),(22,840,0,'crouch',1),(23,840,0,'idle',-1),(26,840,-190,'idle',-1),(27,840,-190,'cheer',-1),(28,840,-190,'jump',1),(29,995,-190,'crouch',1),(30,995,-190,'reach',1),(32,995,-190,'hold',-1),(34,995,-190,'cheer',-1),(38,995,-190,'idle',-1)])
  b=track([(0,385,0,'idle',-1),(6.8,385,0,'surprise',-1),(8.2,425,0,'cheer',-1),(10,425,0,'walk',1),(16,655,0,'walk',1),(17.5,739,0,'surprise',1),(20,739,0,'walk',-1),(22,672,0,'reach',-1),(23,672,0,'cheer',1),(26,672,0,'walk',1),(28,753,0,'idle',1),(29,753,0,'cheer',1),(34,753,0,'idle',1),(38,753,0,'idle',1)])
  cam=[(0,225,740,1.65),(3,300,739,1.85),(9,345,735,1.85),(15,680,740,1.55),(17.5,790,740,1.57),(21,740,740,1.55),(25,775,665,1.55),(29,880,665,1.32),(38,880,665,1.32)]
  events=[(2,'gasp_amber',-16),(6.6,'latch',-11),(7,'gate',-13),(8.4,'yay_teal',-15),(17.5,'gear',-13),(18.6,'metal',-10),(19,'gasp_amber',-14),(22.7,'latch',-12),(23.1,'gear',-15),(26,'landing',-9),(27,'yay_amber',-14),(29,'landing',-12),(30.5,'chest',-15),(32,'reward',-16)]
 elif k==1:
  a=track([(0,95,0,'run',1),(2,243,0,'reach',1),(3.5,264,0,'hold',1),(5.5,360,0,'walk',1),(7,484,0,'crouch',1),(8,484,0,'reach',1),(10,484,0,'surprise',1),(12,484,0,'idle',-1),(13,484,0,'walk',-1),(17,186,0,'reach',-1),(18.6,186,0,'hold',1),(19,186,0,'walk',1),(23,484,0,'reach',1),(24.4,484,0,'crouch',1),(26,484,0,'idle',1),(28,484,0,'hold',1),(31,484,0,'reach',1),(32,484,0,'hold',1),(33,484,0,'reach',1),(34,484,0,'cheer',1),(38,484,0,'idle',1)])
  b=track([(0,675,0,'idle',-1),(12,675,0,'idle',-1),(24,675,0,'walk',-1),(26.5,615,0,'idle',-1),(32,615,0,'reach',-1),(33.5,615,0,'hold',-1),(35,615,0,'cheer',-1),(38,615,0,'idle',-1)])
  cam=[(0,200,740,1.73),(3.5,285,740,1.95),(7,495,740,1.92),(12,495,740,1.68),(17.5,220,740,1.82),(23.1,505,740,1.78),(27,520,705,1.65),(32,550,700,1.57),(38,550,700,1.57)]
  events=[(2.5,'chest',-15),(7.5,'wood',-16),(10,'hmm_amber',-16),(17.6,'water',-13),(18.3,'catch',-15),(23.7,'water',-11),(26.6,'growth',-14),(29.5,'wood',-17),(30.2,'reward',-16),(34,'yay_amber',-14),(35,'yay_teal',-18)]
 else:
  a=track([(0,95,0,'run',1),(2,280,0,'surprise',1),(5,280,0,'crouch',1),(6.5,280,0,'idle',1),(9,280,0,'surprise',1),(11,280,0,'walk',1),(15,470,0,'idle',1),(16.7,470,0,'crouch',1),(18,470,0,'surprise',1),(19,470,0,'walk',-1),(22,280,0,'idle',1),(23.7,280,0,'cheer',1),(26,280,0,'idle',1),(27,280,0,'run',1),(31,710,0,'reach',1),(32,710,0,'hold',1),(34,710,0,'reach',-1),(35,710,0,'cheer',-1),(38,710,0,'idle',-1)])
  b=track([(0,105,0,'idle',1),(16,105,0,'surprise',1),(17,105,0,'walk',1),(22.7,470,0,'idle',1),(24.1,470,0,'cheer',1),(26,470,0,'idle',1),(27,470,0,'run',1),(31.5,625,0,'reach',1),(34,625,0,'hold',1),(35,625,0,'cheer',1),(38,625,0,'idle',1)])
  cam=[(0,225,740,1.7),(3,380,740,1.34),(8,380,740,1.34),(15,390,740,1.38),(20,300,740,1.42),(24,400,735,1.34),(28,560,740,1.46),(32,680,740,1.82),(38,680,740,1.82)]
  events=[(2,'gasp_amber',-17),(5.4,'tap',-11),(9,'hmm_amber',-15),(16.7,'tap',-12),(22.5,'tap',-10),(23,'tap',-10),(23.2,'gate',-11),(24,'unlock_success',-18),(24.2,'yay_teal',-15),(31.2,'chest',-15),(32,'reward',-17),(35,'yay_amber',-15)]
 base=draw_world(seed,profile)
 rng=random.Random(seed+72);floaters=[(rng.randrange(WW),rng.randrange(G-340,G-80),rng.random()*6,rng.choice((2,3,4))) for _ in range(24)]
 def frame(i):
  t=i/FPS;im=base.copy();d=ImageDraw.Draw(im)
  # restrained pixel particles in the background for living atmosphere
  for px,py,ph,sz in floaters:
   xx=(px+t*4+12*math.sin(t*.5+ph))%WW;yy=py+8*math.sin(t*.8+ph)
   if math.sin(t*1.1+ph)>.25:d.rectangle((xx,yy,xx+sz,yy+sz),fill=blend(WORLDS[profile][1],(246,235,165),.52))
  if k==0:
   gate(d,385,unit(t,6.6,7.6));lever(d,305,G-10,t>=6.6)
   d.line((692,G-33,770,G-33,770,G-202,840,G-202),fill='#8bbfac' if t>=22.7 else '#5b716b',width=5)
   lever(d,620,G-8,t>=22.7)
   for x in (805,874):d.line((x,G-220,x,G),fill='#b7b59e',width=8)
   for y in range(G-214,G,37):d.line((805,y,874,y),fill='#506b70',width=4)
   ly=G-190*unit(t,23,26);d.rectangle((790,ly,894,ly+16),fill='#c3a67a',outline='#e9d0a8',width=3)
   d.rectangle((925,G-190,1120,G-175),fill='#81978e',outline='#d2d4c2',width=3)
   chest(d,1047,G-190,t>=30.5,1.1)
   if t>=30.5:gem(d,1047,G-250,16)
  elif k==1:
   chest(d,291,G,t>=2.5);d.rectangle((515,G-7,564,G+4),fill='#794e3a',outline='#543b32',width=2)
   d.rectangle((144,G-45,219,G),fill='#3b889e',outline='#a7ded6',width=3)
   for j in range(3):d.line((151,G-35+j*11,212,G-35+j*11+math.sin(t*4+j)*2),fill='#76c8d7',width=3)
   if 7.6<t:
    h=18+120*unit(t,24.8,30.5);d.line((540,G,540,G-h),fill='#6d9e54',width=8)
    for j in range(1,4):
     if h>j*20:
      y=G-h*j/4;dx=(-1)**j;d.polygon([(540,y),(540+dx*40,y-20),(540+dx*32,y+4)],fill='#94bf72',outline='#4b704c')
    if t>=30:
     for x in (520,558):
      if t<32+(x==558):gem(d,x,G-h+13,12,(232,147,79))
   if 23.2<t<24.5:
    for j in range(6):
     p=(t*4+j/6)%1;d.rectangle((520+12*p,G-60+p*59,524+12*p,G-52+p*59),fill='#91d9df')
  else:
   on1=5.2<=t<=11 or 22<=t<27
   on2=16.5<=t<=19 or 22.7<=t<27
   plate(d,280,on1);plate(d,470,on2)
   for x,on in [(280,on1),(470,on2)]:d.line((x,G+3,x,G+33,560,G+33,560,G-115),fill='#9bd3a0' if on else '#586a6f',width=5)
   d.rectangle((548,G-123,572,G-103),fill='#9bdfa1' if t>=23 else '#d78472',outline='#c8d5c0',width=2)
   gate(d,560,unit(t,23,24));chest(d,758,G,t>=31.2,1.2)
   if 31.2<t<34:gem(d,758,G-68,15)
  ax,ay=xy(a,t);bx,by=xy(b,t)
  for xx,yy in [(ax,ay),(bx,by)]:
   d.ellipse((xx-26,yy-4,xx+26,yy+5),fill=(53,64,50))
  hand=actor(d,a,t,0,c1,(204,101,61),'amber')
  handb=actor(d,b,t,0,c2,(117,151,213),'teal')
  if k==1:
   if 3.3<t<7.7:gem(d,*hand,7,(151,115,63))
   if 18<t<24.3:
    x,y=hand;d.rectangle((x-10,y-13,x+11,y+10),fill='#75c9cf',outline='#416f80',width=3);d.arc((x-10,y-19,x+11,y-4),180,360,fill='#e2ce9c',width=2)
   if 32<t<34:gem(d,*hand,11,(232,147,79))
   if t>=33:gem(d,*handb,11,(232,147,79))
  if k==2 and t>=32:gem(d,*hand,12)
  if k==2 and t>=34:gem(d,*handb,12)
  if k==0 and t>=32:gem(d,*hand,12,(238,181,84))
  if t>34.3:heart(d,(ax+bx)/2,min(ay,by)-140-6*math.sin(t*4))
  v,w,u=segment(cam,t);cx,cy,z=[lerp(v[j],w[j],smooth(u)) for j in (1,2,3)]
  cw,ch=round(W/z),round(H/z);l=round(max(0,min(WW-cw,cx-cw/2)));top=round(max(0,min(H-ch,cy-ch*.58)))
  out=im.crop((l,top,l+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
  if t>=35:
   dr=ImageDraw.Draw(out);dr.rounded_rectangle((35,1050,685,1190),radius=20,fill='#1d353a',outline='#b4d6c0',width=3)
   dr.text((360,1094),moral,font=font(30),fill='#fff1bb',anchor='mm');dr.text((360,1147),subtitle,font=font(24),fill='#d2e9d8',anchor='mm')
  return out
 cues=[{'time':t,'name':n,'gain':g,'pan':0} for t,n,g in events]
 for tr in (a,b):
  j=0
  for p,q in zip(tr,tr[1:]):
   if p[3] not in ('walk','run') or abs(q[1]-p[1])<20:continue
   n=max(1,round(abs(q[1]-p[1])/30))
   for ii in range(n):
    cues.append({'time':p[0]+(q[0]-p[0])*(ii+.2)/n,'name':'stone'+str(j%4),'gain':-20 if p[3]=='run' else -23,'pan':-.2 if tr is a else .2});j+=1
 ambience='room' if WORLDS[profile][5] in ('chamber','moon') else 'wind'
 manifest={'version':'6.2','visuals':'Original textured voxel perspective, layered scenery, cast/contact shadows','title':title,'lesson':moral,'plot':plot,'plot_id':('little-rescuer-v1','patient-gardener-v1','two-keys-v1')[k],'genre':('action','learning','learning')[k],'cause_and_effect':cause,'template':k,'world':WORLDS[profile][0],'seed':seed,'episode':episode,'stream':stream,'frames':FPS*DUR,'duration_seconds':DUR,'width':W,'height':H,'fps':FPS,'dialogue':False,'audio':'Previously recorded CC0 Foley only; no music or synthesized effects','scene_timing':[{'start':t,'end':min(t+3,DUR),'ambience':ambience} for t in range(0,DUR,3)],'sound_cues':sorted(cues,key=lambda x:x['time'])}
 return manifest,frame
def main():
 p=argparse.ArgumentParser();p.add_argument('--seed',required=True,type=int);p.add_argument('--episode',required=True,type=int);p.add_argument('--stream',default='daily',choices=('daily','manual'));p.add_argument('--output',required=True,type=Path);p.add_argument('--manifest',required=True,type=Path);p.add_argument('--foley',type=Path,help='Optional locally edited, rights-cleared full-length Foley audio instead of bundled sounds.');a=p.parse_args()
 m,frame=make(a.seed,a.episode,a.stream);a.output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory() as temp:
  wav=Path(temp)/'foley.wav'
  if a.foley:
   subprocess.run(['ffmpeg','-v','error','-y','-i',str(a.foley),'-vn','-t',str(DUR),'-af','apad','-ar','48000','-ac','2',str(wav)],check=True)
   m['audio']='User-provided local Foley edit (operator must ensure no music when desired)'
  elif os.environ.get('USER_SFX_PACK_PATH'):
   from mix_user_pack import from_private_pack
   cue_report=Path(temp)/'cues.json'
   from_private_pack(m,wav,cue_report,Path(temp)/'user-bank',os.environ['USER_SFX_PACK_PATH'])
   aud=json.loads(cue_report.read_text())
   m['audio']='User-provided WAV effects + earlier uploaded Minecraft Foley; no music'
   m['user_sound_cues']=aud['cues']
   m['user_sound_cue_count']=len(aud['cues'])
  else:mix(m,wav)
  proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(a.output)],stdin=subprocess.PIPE)
  try:
   for i in range(m['frames']):proc.stdin.write(frame(i).tobytes())
   proc.stdin.close()
   if proc.wait():raise RuntimeError('render failed')
  except BaseException:proc.kill();proc.wait();raise
 a.manifest.write_text(json.dumps(m,indent=2));print(m['title'],m['world'],m['duration_seconds'],'seconds')
if __name__=='__main__':main()
