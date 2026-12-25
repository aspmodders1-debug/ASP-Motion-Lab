"""Original, offline 30s guest cameo demo. Requires privately supplied pose/SFX packs.
No external AI API, no automatic public sharing."""
import argparse,math,json,random,tempfile,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from v4_assets import tile,tint,gem
from v6_character_catalog import draw_creature,draw_prop
from render import segment,smooth,lerp
from guest_pose_bank import GuestPoseBank,SIGNATURES
from combat_pose_rig import sample,draw_actor,sparks
from guest_joint_rig import draw_guest,DESIGNS
from mix_user_pack import from_private_pack
W,H,FPS,DUR=720,1280,30,30
WW,HH=1360,1450
class Film:
 def __init__(self,bank,guest):
  self.bank=bank;self.guest=guest;self.base=Image.new('RGB',(WW,HH));r=random.Random(722)
  for y in range(0,HH,30):
   col=(37,62,68) if y>680 else (59,45,79)
   for x in range(-60,WW+60,60):
    xx=x+30*(y//30%2);self.base.paste(tile(tint(col,r.uniform(.84,1.15)),r.randrange(24),'stone',60).resize((60,30)),(xx,y))
  d=ImageDraw.Draw(self.base)
  for y in (1040,760,480):
   for x in (150,430,710,990,1230):
    col=(35,69,76) if y>680 else (70,48,100)
    d.polygon([(x-92,y-39),(x-92,y-195),(x-50,y-243),(x+50,y-243),(x+92,y-195),(x+92,y-39)],fill=tint(col,.61),outline=tint(col,1.58),width=7)
    d.polygon([(x-72,y-45),(x-72,y-187),(x-40,y-221),(x+40,y-221),(x+72,y-187),(x+72,y-45)],fill=col)
    for xx in (-42,0,42):d.line((x+xx,y-185,x+xx,y-51),fill=tint(col,1.25),width=3)
    d.rectangle((x+110,y-129,x+126,y-109),fill='#f1bf80',outline='#705748',width=3)
  def platform(l,r,y,c):
   for x in range(l,r,40):
    z=min(40,r-x);self.base.paste(tile(c,(x+y)%19,'stone',40).crop((0,0,z,40)),(x,y))
    d.polygon([(x,y),(x+10,y-9),(x+z+10,y-9),(x+z,y)],fill=tint(c,1.3),outline=tint(c,.7))
    d.line((x,y+2,x+z,y+2),fill=tint(c,1.35),width=2)
  platform(35,1305,1040,(92,134,125));platform(785,1230,760,(139,108,76));platform(760,850,900,(119,105,83));platform(420,790,480,(117,83,146))
  for x,lo,hi in [(830,1040,760),(790,760,480)]:
   for xx in (x-14,x+14):d.line((xx,lo,xx,hi),fill='#a7845e',width=5)
   for y in range(hi+11,lo,19):d.line((x-14,y,x+14,y),fill='#e3be81',width=4)
  self.h=[(0,190,985,'jump',1,-1.5,0),(.4,240,1040,'block',1,-.4,0),(.65,245,1040,'block',1,-.4,0),(.92,221,1040,'lean',1,-.8,-8),(1.2,251,1040,'crouch',1,-.1,0),(1.48,310,1040,'wind',1,-1.5,0),(1.7,343,1040,'cut',1,.06,0),(2,350,1040,'guard',1,-.7,0),(2.5,420,1040,'runA',1,-.8,0),(2.82,460,1040,'block',1,-.4,0),(3.1,411,1040,'stagger',1,.8,-20),(3.55,375,1040,'crouch',1,-.75,0),(4.1,375,1040,'guard',-1,-.6,0),(4.55,387,1040,'guard',1,-.7,0),(5.1,439,1040,'runA',1,-.8,0),(5.5,498,1040,'runB',1,-.8,0),(6.0,530,1040,'block',1,-.4,0),(6.3,500,1040,'lean',1,-.8,-9),(6.75,530,1040,'guard',1,-.7,0),(7.15,557,1040,'wind',1,-1.5,0),(7.35,579,1040,'cut',1,.06,0),(7.63,570,1040,'crouch',1,-.6,0),(8.0,586,1040,'guard',1,-.7,0),(8.45,623,1040,'jump',1,-1.2,0),(8.80,658,964,'cut',1,.05,0),(9.13,681,1040,'crouch',1,-.7,0),(9.5,707,1040,'runA',1,-.8,0),(10.0,774,1040,'runB',1,-.8,0),(10.45,805,900,'jump',1,-1.1,0),(10.9,816,900,'crouch',1,-.7,0),(11.32,830,830,'jump',1,-1.17,0),(11.75,830,760,'crouch',1,-.7,0),(12.07,872,760,'runA',1,-.7,0),(12.48,925,760,'block',1,-.4,0),(12.82,916,760,'lean',1,-.85,-7),(13.15,947,760,'crouch',1,-.1,0),(13.45,1010,760,'wind',1,-1.45,0),(13.65,1030,760,'cut',1,-.06,0),(13.9,1043,760,'guard',1,-.7,0),(14.24,1054,760,'kick',1,-.6,0),(14.6,1090,760,'guard',1,-.75,0),(15.0,1132,760,'runA',1,-.8,0),(15.34,1140,760,'guard',1,-.75,0),(15.70,1110,760,'lean',1,-1.0,-10),(16.25,1050,760,'jump',1,-1.4,0),(16.63,1135,695,'cut',1,.1,0),(16.95,1160,760,'crouch',1,-.7,0),(17.41,1120,760,'block',-1,-.4,0),(17.72,1110,760,'guard',-1,-.7,0),(18.10,1040,760,'runA',-1,-.8,0),(18.6,950,760,'runB',-1,-.8,0),(19.0,864,760,'runA',-1,-.8,0),(19.48,800,690,'jump',-1,-1.2,0),(19.95,790,590,'jump',-1,-1.2,0),(20.45,790,480,'crouch',-1,-.7,0),(20.85,740,480,'runA',-1,-.8,0),(21.26,680,480,'guard',-1,-.7,0),(21.62,643,480,'block',-1,-.4,0),(21.9,660,480,'lean',-1,-.9,-10),(22.25,629,420,'jump',-1,-1.3,0),(22.65,582,420,'cut',-1,.1,0),(23.0,551,480,'crouch',-1,-.7,0),(23.4,500,480,'guard',-1,-.7,0),(23.7,465,480,'cut',-1,-.15,0),(24.05,432,480,'guard',-1,-.75,0),(24.5,394,460,'jump',-1,-1.3,0),(25.0,365,600,'fall',-1,.7,-30),(25.6,358,850,'fall',-1,.8,-65),(26.05,350,1040,'crouch',-1,-.7,0),(26.4,300,1040,'runA',-1,-.8,0),(26.75,245,1040,'runB',-1,-.8,0),(27.1,180,1040,'runA',-1,-.8,0),(27.5,143,1040,'crouch',1,-.7,0),(28.0,145,980,'jump',1,-1.4,0),(28.6,157,933,'jump',1,-1.5,0),(29.3,175,953,'jump',1,-1.5,0),(30,190,985,'jump',1,-1.5,0)]
  self.g=[(3.2,95,1040,'RUN',1),(3.75,198,1040,'RUN',1),(4.12,282,973,'JUMP',1),(4.49,420,1040,'TALK',-1),(4.95,430,1040,'WALK',1),(5.4,542,1040,'RUN',1),(5.85,618,1040,'SLIDE',1),(6.42,710,1040,'SLIDE',1),(6.83,754,1040,'ATTACK',-1),(7.22,690,1040,'ATTACK',-1),(7.6,793,1040,'TALK',-1),(8.07,801,1040,'IDLE',-1),(8.45,758,1040,'ATTACK',-1),(9.0,803,1040,'RUN',1),(9.42,826,1040,'CLIMB',1),(10,826,945,'CLIMB',1),(10.85,826,838,'CLIMB',1),(11.55,850,760,'JUMP',1),(11.86,885,760,'RUN',1),(12.32,982,760,'ATTACK',1),(12.7,984,760,'SLIDE',1),(13.25,1100,760,'ATTACK',-1),(13.7,1149,760,'TALK',-1),(14.4,1150,760,'IDLE',-1),(15.05,1190,760,'RUN',1),(15.47,1195,760,'TALK',-1),(16.02,1185,680,'JUMP',-1),(16.55,1100,760,'ATTACK',1),(17.06,1210,760,'ATTACK',-1),(17.7,1180,760,'WALK',-1),(18.1,1110,760,'RUN',-1),(18.6,1010,760,'RUN',-1),(19.05,900,760,'RUN',-1),(19.48,790,720,'CLIMB',-1),(20.1,790,600,'CLIMB',-1),(20.5,760,480,'JUMP',-1),(21.0,685,480,'RUN',-1),(21.52,560,480,'ATTACK',1),(22.0,558,480,'SLIDE',-1),(22.43,505,480,'ATTACK',1),(23,498,480,'TALK',1),(23.7,434,480,'WALK',-1),(24.5,365,445,'JUMP',-1),(25.0,305,600,'JUMP',-1),(25.6,292,840,'JUMP',-1),(26.0,262,1040,'RUN',-1),(26.65,155,1040,'RUN',-1),(27.4,-100,1040,'RUN',-1)]
  self.enemies=[
   (0,2.1,[(0,365,1040,'wind',-1,-1.5,0),(.4,355,1040,'cut',-1,-.4,0),(.7,360,1040,'lean',-1,-1.2,-7),(1.1,375,1040,'wind',-1,-1.4,0),(1.36,385,1040,'cut',-1,-.15,0),(1.7,413,1040,'stagger',-1,.7,-22),(1.95,459,1000,'fall',-1,1.1,-65),(2.1,470,1040,'fall',-1,1.1,-75)],0),
   (2.1,9.1,[(2.1,620,1040,'guard',-1,-.7,0),(2.82,572,1040,'cut',-1,-.25,0),(3.1,555,1040,'cut',-1,.5,0),(3.5,625,1040,'guard',-1,-.7,0),(5.4,630,1040,'wind',-1,-1.5,0),(6,635,1040,'cut',-1,-.35,0),(6.3,639,1040,'lean',-1,-.85,-9),(6.83,640,1040,'stagger',-1,.9,-19),(7.35,654,1040,'stagger',-1,.7,-30),(7.66,690,1024,'stagger',-1,.8,-35),(8.04,698,1040,'crouch',-1,-.7,0),(8.45,707,1040,'wind',-1,-1.4,0),(8.80,728,1040,'stagger',-1,1.2,-38),(9.1,770,1040,'fall',-1,1.2,-75)],1),
   (11.75,14.65,[(11.75,1080,760,'guard',-1,-.7,0),(12.48,1032,760,'cut',-1,-.4,0),(12.8,1032,760,'lean',-1,-.8,-8),(13.15,1049,760,'wind',-1,-1.5,0),(13.65,1101,760,'stagger',-1,.7,-20),(14.0,1105,760,'guard',-1,-.7,0),(14.24,1120,760,'stagger',-1,.9,-30),(14.65,1177,760,'fall',-1,1.2,-75)],0),
   (20.4,23.0,[(20.4,550,480,'guard',1,-.7,0),(21.3,550,480,'wind',1,-1.5,0),(21.62,568,480,'cut',1,-.35,0),(22.0,544,480,'lean',1,-.8,-9),(22.43,527,480,'stagger',1,.8,-23),(22.65,499,480,'stagger',1,.7,-34),(23.0,442,480,'fall',1,1.3,-75)],1)]
  self.camera=[(0,280,960,2.15),(1.7,390,960,2.14),(3.1,480,966,2.1),(4.4,375,960,2.1),(5.65,586,967,1.82),(6.83,651,958,1.85),(8.80,700,941,1.9),(10.45,803,881,2.04),(11.75,868,692,2.0),(13.5,1065,690,1.93),(15.4,1144,693,2.03),(16.63,1127,665,1.95),(17.72,1150,685,2.02),(19.48,841,655,1.92),(20.9,690,409,2.02),(22.65,544,401,1.92),(24.3,430,399,2),(25.6,340,793,2.0),(26.2,302,955,2.05),(27.4,169,960,2.1),(29.3,255,939,2.12),(30,280,960,2.15)]
 def render(self,i):
  t=i/FPS;im=self.base.copy();d=ImageDraw.Draw(im)
  # Low barricade and moving trap; guest uses the exact SLIDE pose.
  if t<9.2:
   q=smooth(max(0,min(1,(t-7.2)/1.2)))
   for x in (600,640,680):d.rectangle((x,885-92*q,x+40,935-92*q),fill='#947d72',outline='#4e4053',width=3)
   for x in (606,646,686):d.line((x,825,x,885-92*q),fill='#c0ad93',width=4)
  # Hero faces the chest mimic guarded by the guest; chest transform is visible.
  if 14.65<t<17.7:
   if t<15.45:draw_prop(d,1202,760,t,'chest',scale=1.15)
   elif t<17.05:
    q=math.sin(t*8);x=1190;y=760-abs(q)*16
    d.rectangle((x-47,y-68,x+47,y-25),fill='#b3805a',outline='#68454a',width=3)
    d.rectangle((x-49,y-104,x+49,y-74),fill='#c39462',outline='#694149',width=3)
    d.rectangle((x-37,y-78,x+37,y-62),fill='#382d48')
    for j in range(5):d.polygon([(x-33+j*14,y-77),(x-27+j*14,y-64),(x-21+j*14,y-77)],fill='#f5e5c1')
    for xx in (x-24,x+24):d.rectangle((xx-6,y-96,xx+6,y-87),fill='#ffdb7a')
    for xx in (x-30,x+30):d.line((xx,y-25,xx+q*10,y),fill='#d3aa85',width=10)
   else:sparks(d,1190,690,min(1,(t-17.05)/.6),'#fff1ad')
  if 23<t<24:gem(d,462,401-6*math.sin(t*9),18,(170,130,243))
  if 24<t<26: 
   for j in range(10):
    yy=480+((j*51+t*115)%540);d.rectangle((365+j%3*8,yy,370+j%3*8,yy+10),fill='#c6aafa')
  h=sample(self.h,t);tiph=None;enemy_tips=[]
  for start,end,tr,k in self.enemies:
   if start<=t<end:
    s=sample(tr,t);tip=draw_actor(d,s,False,s[-1],k,False);enemy_tips.append((s,tip))
   elif end<=t<end+.35:
    s=sample(tr,end);sparks(d,s[0],s[1]-55,(t-end)/.35,'#c5e3cf')
  if t>28.1:
   s=sample(self.enemies[0][2],0);draw_actor(d,s,False,s[-1],0,False)
  tiph=draw_actor(d,h,True,h[-1])
  if 3.2<=t<27.4:
   a,b,u=segment(self.g,t);q=smooth(u);x=lerp(a[1],b[1],q);y=lerp(a[2],b[2],q);pose=a[3] if u<.88 else b[3];face=a[4] if u<.89 else b[4]
   if pose in ('RUN','WALK'):y-=abs(math.sin(t*12))*3
   if pose in ('TALK','IDLE','WALK') and abs(y-h[1])<30 and abs(x-h[0])<68:
    x=h[0]+(68 if x>=h[0] else -68)
   draw_guest(im,self.guest,x,y,face,a[3],b[3],u,t,height=137)
   d=ImageDraw.Draw(im)
   if pose=='ATTACK':
    c={'pikachu':'#fff0a1','goku':'#a6eaff','naruto':'#9be9ff','ben10':'#aaf2a1'}.get(self.guest,'#bbdff8')
    if self.guest=='goku':
     d.polygon([(x+face*30,y-69),(x+face*105,y-79),(x+face*122,y-64),(x+face*105,y-50),(x+face*30,y-58)],fill='#9fe6ff')
     d.line((x+face*34,y-64,x+face*118,y-64),fill='#f3ffff',width=5)
    elif self.guest=='pikachu':
     for j in range(3):
      d.line([(x+face*25,y-50+j*12),(x+face*48,y-67+j*11),(x+face*62,y-45+j*11),(x+face*91,y-58+j*10)],fill='#ffe277',width=3)
    elif self.guest in ('ben10','naruto'):
     rr=14+4*math.sin(t*14);xx=x+face*(23 if self.guest=='ben10' else 40);yy=y-62
     d.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),outline=c,width=3)
    elif self.guest=='sonic':
     for n in range(3):
      px=x-face*(22+n*11);py=y-50+n*12;d.line((px,py,px-face*(12+n*8),py),fill=c,width=3)
    else:
     # The locked attack pose itself includes mallet/swatter/glove/kick.
     sparks(d,x+face*45,y-60,(t*5)%1,'#ffe2a4')
  if t<.85 or t>28.4:draw_creature(d,159-35*max(0,t if t<.85 else t-30),1040,t%30,'slime',.63,face=-1,moving=True)
  impact=[(.4,0),(1.7,0),(2.82,0),(6.0,0),(6.83,1),(7.35,0),(8.8,0),(12.48,0),(13.65,0),(14.24,0),(16.63,0),(17.05,1),(21.62,0),(22.43,1),(22.65,0)]
  for ht,guest in impact:
   if 0<=t-ht<.23:
    if guest and self.g[0][0]<=t<=self.g[-1][0]:
     a,b,u=segment(self.g,t);xx=lerp(a[1],b[1],smooth(u))+a[4]*50;yy=lerp(a[2],b[2],smooth(u))-62
    else:xx,yy=tiph
    sparks(d,xx,yy,(t-ht)/.23,'#fce5ab')
  a,b,u=segment(self.camera,t);cx,cy,z=[lerp(a[j],b[j],smooth(u)) for j in (1,2,3)]
  for ht,_ in impact:
   if 0<=t-ht<.13:
    q=1-(t-ht)/.13;cx+=math.sin((t-ht)*84)*4*q;cy+=math.cos((t-ht)*73)*4*q;z+=.05*q
  cw,ch=round(W/z),round(H/z);l=round(max(0,min(WW-cw,cx-cw/2)));top=round(max(0,min(HH-ch,cy-ch*.52)))
  return im.crop((l,top,l+cw,top+ch)).resize((W,H),Image.Resampling.NEAREST)
 def plan(self):
  cues=[]
  for t in (.4,1.7,2.82,6,6.83,7.35,8.8,12.48,13.65,14.24,16.63,17.05,21.62,22.43,22.65):cues.extend([(t-.12,'swoosh',-18),(t,'impact',-13)])
  for t in (4.12,5.85,9.42,10.45,11.55,13.15,16.02,19.48,20.45,24.5,25.6,26.05,28):cues.append((t,'fast_motion',-20))
  for t in (.65,2.1,3.1,4.49,9.13,10.9,11.75,14.6,16.95,20.45,23,26.05):cues.append((t,'landing',-17))
  cues.extend([(15.45,'chest',-15),(23.4,'reward',-16),(24.05,'switch',-15),(24.5,'cinematic_motion',-22)])
  return {'version':'guest-2-joint','title':'The Blue Dash Rescue' if self.guest=='sonic' else 'Vault Team-Up','lead':'yellow-hero','guest':self.guest,'signature':SIGNATURES[self.guest],'guest_pose_timeline':[{'time':k[0],'pose':k[3]} for k in self.g],'duration_seconds':30,'frames':900,'width':720,'height':1280,'fps':30,'dialogue':False,'scene_timing':[{'start':0,'end':30,'ambience':'room'}],'sound_cues':[{'time':t,'name':n,'gain':g,'pan':0} for t,n,g in sorted(cues)]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--guest',default='sonic');p.add_argument('--pose-pack',required=True,type=Path);p.add_argument('--sound-pack',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--preview',action='store_true');a=p.parse_args()
 f=Film(GuestPoseBank(a.pose_pack),a.guest);a.output.parent.mkdir(parents=True,exist_ok=True)
 if a.preview:
  times=[0,1.7,3.1,4.49,5.85,6.83,8.8,10.9,12.48,13.65,15.45,16.63,17.05,19.48,20.45,22.65,23.7,26.05,28.6,29.966]
  s=Image.new('RGB',(180*5,320*4))
  for i,t in enumerate(times):s.paste(f.render(round(t*30)).resize((180,320)),(i%5*180,i//5*320))
  s.save(a.output);return
 m=f.plan()
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);wav=td/'mix.wav';from_private_pack(m,wav,a.output.with_suffix('.cues.json'),td/'bank',a.sound_pack)
  r=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',str(a.output)],stdin=subprocess.PIPE)
  for i in range(900):r.stdin.write(f.render(i).tobytes())
  r.stdin.close()
  if r.wait():raise RuntimeError('render failed')
 a.output.with_suffix('.json').write_text(json.dumps(m,indent=2))
if __name__=='__main__':main()
