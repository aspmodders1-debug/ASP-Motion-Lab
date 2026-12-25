"""Five non-combat narrative templates with individually articulated guests.
Use private sound effects, no music, text or dialogue. All story logic local.
"""
import argparse, math, json, tempfile, subprocess, random
from pathlib import Path
from PIL import Image,ImageDraw
from render import segment,lerp,smooth
from v4_assets import tile,tint,gem
from v6_character_catalog import draw_creature,draw_prop
from combat_pose_rig import sample,draw_actor,sparks
from guest_joint_rig import draw_guest,DESIGNS
from mix_user_pack import from_private_pack
W,H,FPS,DUR=720,1280,30,30
def k(t,x,y,p='guard',f=1):return(t,x,y,p,f,-.8,0)
def g(t,x,y,p='IDLE',f=1):return(t,x,y,p,f)
# 30s causal plots. Same canonical protagonist; guest role varies with story.
STORIES={
 'friendship':{
 'title':'The Bridge Between Us','lesson':'Trust and teamwork','theme':'cavern',
 'hero':[k(0,345,925,'jump'),k(1,382,1000,'crouch'),k(2.2,394,1000,'runA'),k(3,394,1000,'stagger'),k(4,386,1000,'crouch'),k(6,374,1000,'guard'),k(8,372,1000,'lean'),k(10,381,1000,'guard'),k(12,400,1000,'jump'),k(13,445,943,'jump'),k(14,490,1000,'crouch'),k(15,550,1000,'runA'),k(16,610,1000,'runB'),k(17,664,1000,'guard'),k(18,690,1000,'guard'),k(20,700,1000,'crouch'),k(21,730,1000,'guard'),k(22,736,1000,'jump'),k(23,758,1000,'crouch'),k(25,770,1000,'guard',-1),k(27,802,1000,'runA'),k(30,960,1000,'runB')],
 'guest':[g(0,760,1000),g(2,760,1000),g(3,690,1000,'RUN',-1),g(4.8,660,1000,'SCARED',-1),g(6,690,1000,'TALK',-1),g(7,750,1000,'RUN'),g(8.1,820,1000,'RUN'),g(9,820,1000,'ATTACK',-1),g(10.5,820,1000,'ATTACK',-1),g(12,775,1000,'RUN',-1),g(13.2,727,1000,'RUN',-1),g(14.5,665,1000,'TALK',-1),g(17,745,1000,'TALK',-1),g(18,755,1000,'HUG',-1),g(19.5,755,1000,'HUG',-1),g(21,800,1000,'TALK',-1),g(22,820,946,'JUMP'),g(23,820,1000,'IDLE'),g(25,840,1000,'WALK'),g(27,900,1000,'RUN'),g(30,1060,1000,'RUN')],
 'cues':[(1,'landing'),(3,'impact'),(4.8,'fast_motion'),(9,'switch'),(10.5,'gate'),(13,'landing'),(17,'reward'),(22,'fast_motion'),(23,'landing')]},
 'learning':{
 'title':'The Heavy Stone','lesson':'Think before using force','theme':'forge',
 'hero':[k(0,150,1000,'runA'),k(2,300,1000,'guard'),k(4,340,1000,'wind'),k(5,350,1000,'cut'),k(5.7,300,1000,'stagger'),k(7,300,1000,'crouch'),k(10,300,1000,'guard'),k(13,390,1000,'runA'),k(15,500,1000,'guard'),k(18,580,1000,'runB'),k(20,660,1000,'guard'),k(22,690,1000,'jump'),k(23,730,1000,'crouch'),k(25,750,1000,'guard',-1),k(30,1000,1000,'runA')],
 'guest':[g(0,130,1000,'WALK'),g(4,245,1000,'IDLE'),g(6,260,1000,'SCARED'),g(8,270,1000,'TALK'),g(10,230,1000,'RUN',-1),g(12,195,1000,'ATTACK'),g(15,195,1000,'IDLE'),g(17,340,1000,'RUN'),g(20,560,1000,'RUN'),g(23,650,1000,'TALK'),g(25,680,1000,'TALK'),g(30,910,1000,'RUN')],
 'cues':[(2,'landing'),(5,'impact'),(10,'fast_motion'),(12,'switch'),(15,'gate'),(23,'landing'),(24,'reward')]},
 'emotional':{
 'title':'A Little Light','lesson':'Kindness restores hope','theme':'rain',
 'hero':[k(0,185,1000,'runA'),k(2,360,1000,'crouch'),k(5,370,1000,'guard'),k(8,330,1000,'runA',-1),k(11,220,1000,'crouch',-1),k(14,305,1000,'runA'),k(17,390,1000,'crouch'),k(20,400,1000,'guard'),k(22,435,1000,'guard'),k(24,475,1000,'guard'),k(27,510,1000,'runA'),k(30,640,1000,'runB')],
 'guest':[g(0,510,1000,'WALK',-1),g(3,480,1000,'SAD',-1),g(8,480,1000,'SAD',-1),g(14,480,1000,'SAD',-1),g(17,455,1000,'TALK',-1),g(19,442,1000,'HUG',-1),g(22,460,1000,'TALK'),g(24,510,1000,'JUMP'),g(26,545,1000,'WALK'),g(30,715,1000,'RUN')],
 'cues':[(2,'landing'),(11,'switch'),(14,'fast_motion'),(17,'reward'),(24,'fast_motion'),(25,'landing')]},
 'horror':{
 'title':'The Shadow Behind','lesson':'Look closer before judging','theme':'haunted',
 'hero':[k(0,260,1000,'runA'),k(3,350,1000,'lean',-1),k(6,425,1000,'runA'),k(9,620,1000,'crouch'),k(13,595,1000,'guard',-1),k(15,570,1000,'block',-1),k(18,550,1000,'crouch',-1),k(21,530,1000,'guard',-1),k(25,540,1000,'guard'),k(30,700,1000,'runA')],
 'guest':[g(0,180,1000,'RUN'),g(3,260,1000,'SCARED',-1),g(6,350,1000,'RUN'),g(9,540,1000,'SLIDE'),g(13,514,1000,'TALK',-1),g(15,480,1000,'ATTACK',-1),g(18,460,1000,'TALK',-1),g(21,480,1000,'TALK'),g(25,570,1000,'HUG'),g(30,775,1000,'RUN')],
 'cues':[(3,'impact'),(6,'fast_motion'),(9,'landing'),(15,'switch'),(18,'chest'),(21,'reward')]},
 'comedy':{
 'title':'One Jump Too Many','lesson':'Impatience backfires','theme':'copper',
 'hero':[k(0,200,1000,'runA'),k(2,350,1000,'guard'),k(5,360,1000,'guard'),k(8,360,1000,'lean'),k(10,360,1000,'guard'),k(13,350,1000,'crouch'),k(16,380,1000,'guard'),k(19,430,1000,'guard'),k(22,500,1000,'jump'),k(24,550,1000,'crouch'),k(26,650,1000,'runA'),k(30,900,1000,'runB')],
 'guest':[g(0,700,1000,'RUN',-1),g(3,560,1000,'RUN',-1),g(5,500,1000,'JUMP',-1),g(6,490,870,'JUMP'),g(7,520,1000,'SLIDE'),g(9,510,1000,'ATTACK'),g(10,510,680,'JUMP'),g(12,520,1000,'SLIDE'),g(14,520,1000,'SAD',-1),g(17,495,1000,'TALK',-1),g(19,555,1000,'WALK'),g(22,650,930,'JUMP'),g(24,650,1000,'TALK',-1),g(27,780,1000,'RUN'),g(30,970,1000,'RUN')],
 'cues':[(5,'switch'),(6,'fast_motion'),(7,'landing'),(9,'switch'),(10,'fast_motion'),(12,'landing'),(22,'fast_motion'),(24,'landing')]},
}
class StoryFilm:
 def __init__(self,guest,genre):
  self.guest=guest;self.genre=genre;self.spec=STORIES[genre];r=random.Random(881)
  self.base=Image.new('RGB',(1280,1350));base={'friendship':(37,66,81),'learning':(68,61,68),'emotional':(40,68,77),'horror':(43,38,70),'comedy':(79,55,49)}[genre]
  for y in range(0,1350,32):
   for x in range(-64,1344,64):self.base.paste(tile(tint(base,r.uniform(.8,1.15)),r.randrange(24),'stone',64).resize((64,32)),(x+32*(y//32%2),y))
  d=ImageDraw.Draw(self.base)
  for x in range(100,1250,220):
   d.polygon([(x-62,940),(x-62,715),(x-35,671),(x+35,671),(x+62,715),(x+62,940)],fill=tint(base,.52),outline=tint(base,1.5),width=6)
   for xx in (-36,0,36):d.line((x+xx,722,x+xx,931),fill=tint(base,.77),width=4)
   d.rectangle((x+80,810,x+92,837),fill='#d7a970',outline='#695a53',width=3)
  for x in range(0,1280,40):
   if genre=='friendship' and 400<=x<640:continue
   for y in (1000,1040,1080):self.base.paste(tile(tint(base,1.45),(x+y)%19,'stone',40),(x,y))
   d.line((x,1000,x+40,1000),fill='#b7b4a1',width=3)
  for x in (90,1090):
   for yy in (820,840,860,880,900,920,940,960,980):d.line((x,yy,x+24,yy),fill='#aa845d',width=4)
   for xx in (x,x+24):d.line((xx,808,xx,1000),fill='#8c694c',width=4)
 def render(self,i):
  t=i/30;im=self.base.copy();d=ImageDraw.Draw(im);h=sample(self.spec['hero'],t);a,b,u=segment(self.spec['guest'],t);q=smooth(u);x=lerp(a[1],b[1],q);y=lerp(a[2],b[2],q);face=a[4] if u<.8 else b[4];genre=self.genre
  if genre=='friendship':
   # A real gap blocks the hero. Guest holds the lever and solid slabs extend across it.
   for xx in range(408,640,26):d.polygon([(xx,1123),(xx+13,1090),(xx+26,1123)],fill='#9fa5aa',outline='#485761')
   d.rectangle((400,1105,640,1132),fill='#202e3c')
   progress=smooth(max(0,min(1,(t-9.1)/2.4)))
   bridge=round(240*progress)
   for xx in range(640-bridge,640,30):d.rectangle((xx,1000,min(xx+29,639),1015),fill='#b49871',outline='#524838',width=2)
   d.rectangle((799,984,843,1000),fill='#80746a',outline='#413d40',width=3);d.line((821,984,821+int(17*(1-2*progress)),956),fill='#d5c49f',width=6);d.ellipse((813+int(17*(1-2*progress)),948,829+int(17*(1-2*progress)),964),fill='#76d9cf',outline='#344c52',width=3)
   if 3<t<5.5:
    for j in range(7):
     d.rectangle((397+j*3,1004+(t-3)**2*17+j*8,401+j*3,1008+(t-3)**2*17+j*8),fill='#baa583')
   if t>=16.5:gem(d,790,920-5*math.sin(t*5),13,(114,221,211))
  elif genre=='learning':
   progress=smooth(max(0,min(1,(t-12)/4)))
   d.rectangle((408,875-145*progress,505,1000-145*progress),fill='#7e7977',outline='#414650',width=6)
   for xx in range(415,500,30):d.line((xx,884-145*progress,xx,994-145*progress),fill='#aaa6a0',width=4)
   d.rectangle((176,985,214,1000),fill='#c09b65',outline='#615140',width=3);d.line((196,985,196+17*(1-2*progress),959),fill='#d4c19b',width=6)
   if t<24:gem(d,729,910-5*math.sin(t*5),15,(243,206,112))
   if 4.9<t<5.4:sparks(d,410,930,(t-4.9)/.5,'#f5d8b3')
  elif genre=='emotional':
   for j in range(22):
    xx=(j*51+int(t*22))%1180;yy=750+(j*73+int(t*105))%240;d.line((xx,yy,xx-8,yy+15),fill='#708ca1',width=1)
   if t<11:gem(d,218,967,10,(246,211,107))
   elif t<17:gem(d,h[0]+22,h[1]-49,10,(246,211,107))
   else:
    c=(int(95+min(1,(t-17)/4)*140),172,95);d.ellipse((406,965,444,1000),fill='#8f6b4d',outline='#503b37',width=2);d.line((425,967,425,936),fill='#a4cb6a',width=4);ell=12+min(1,(t-17)/4)*8;d.ellipse((425-ell,928-ell,425+ell,928+ell),fill=c,outline='#e3d190',width=3)
   draw_creature(d,427,1000,t,'fox',.52,face=1,moving=t>19)
  elif genre=='horror':
   if t<18:
    sx=lerp(190,440,smooth(t/14));sy=1000
    d.polygon([(sx-50,sy),(sx-44,sy-110),(sx-26,sy-151),(sx+20,sy-152),(sx+39,sy-115),(sx+56,sy)],fill='#1e2332',outline='#544361',width=3);d.rectangle((sx-19,sy-122,sx-8,sy-111),fill='#f99c9c');d.rectangle((sx+11,sy-122,sx+22,sy-111),fill='#f99c9c')
   else:
    draw_creature(d,440,1000,t,'bat',.76,face=1,moving=True)
    d.polygon([(392,1000),(438,960),(486,1000)],fill='#67506e',outline='#a18a98',width=2)
   if t>15:gem(d,543,918,13,(231,201,131))
  else:
   # two escalating spring launches, then the guest crosses on foot.
   q=(1+math.sin(t*15))/2 if 5<t<12 else .1;d.rectangle((474,984,535,998),fill='#c0a687',outline='#645343',width=3)
   for j in range(5):d.line((483,984-j*5*q,526,979-j*5*q),fill='#e1b878',width=3)
   if 6<t<7 or 10<t<12:sparks(d,505,975,((t-6) if t<7 else (t-10))/2,'#ffd27c')
   if t>17:gem(d,640,915,14,(248,222,130))
  # shadow is grounded only when close to the ground
  if abs(y-1000)<10:d.ellipse((x-20,997,x+20,1003),fill='#23333f')
  draw_actor(d,h,True,h[-1],weapon=False)
  draw_guest(im,self.guest,x,y,face,a[3],b[3],u,t,height=150)
  # Game framing: focus on both characters and the obstacle; no title or unused margins.
  cx=(x+h[0])/2;dist=abs(x-h[0]);z=min(2.55,700/max(275,dist+175));z=max(.90,z)
  if genre=='friendship':
   # Start tight on the dangerous edge; pan toward the helper, then reveal the extending bridge.
   cam=[(0,365,2.45),(1.6,365,2.5),(3.3,530,1.47),(5.7,550,1.6),(8.5,754,2.15),(10,620,1.35),(13.5,572,1.65),(16.3,660,2.3),(19.2,729,2.55),(24,794,2.52),(30,1010,2.45)]
   ca,cb,cu=segment(cam,t);cx=lerp(ca[1],cb[1],smooth(cu));z=lerp(ca[2],cb[2],smooth(cu))
  cy=920 if genre!='comedy' or not 9<t<12 else 815
  cw,ch=round(W/z),round(H/z);l=round(max(0,min(1280-cw,cx-cw/2)));top=round(max(0,min(1350-ch,cy-ch*.58)))
  return im.crop((l,top,l+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
 def plan(self):
  return {'title':self.spec['title'],'genre':self.genre,'lesson':self.spec['lesson'],'version':'guest-2-joint','guest':self.guest,'duration_seconds':30,'frames':900,'width':720,'height':1280,'fps':30,'dialogue':False,'scene_timing':[{'start':0,'end':30,'ambience':'room'}],'sound_cues':[{'time':t,'name':n,'gain':-17,'pan':0} for t,n in self.spec['cues']]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--guest',choices=DESIGNS,default='sonic');p.add_argument('--genre',choices=STORIES,default='friendship');p.add_argument('--sound-pack',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--preview',action='store_true');a=p.parse_args()
 f=StoryFilm(a.guest,a.genre);a.output.parent.mkdir(parents=True,exist_ok=True)
 if a.preview:
  s=Image.new('RGB',(180*5,320*2))
  for j,t in enumerate([0,3,6,9,12,15,18,21,24,29.9]):s.paste(f.render(round(t*30)).resize((180,320)),(j%5*180,j//5*320))
  s.save(a.output);return
 m=f.plan()
 with tempfile.TemporaryDirectory() as tmp:
  td=Path(tmp);wav=td/'mix.wav';from_private_pack(m,wav,a.output.with_suffix('.cues.json'),td/'bank',a.sound_pack)
  r=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',str(a.output)],stdin=subprocess.PIPE)
  for i in range(900):r.stdin.write(f.render(i).tobytes())
  r.stdin.close()
  if r.wait():raise RuntimeError('render failed')
 a.output.with_suffix('.json').write_text(json.dumps(m,indent=2))
if __name__=='__main__':main()
