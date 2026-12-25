"""First actual rendered story using the v4 world and subject-aware camera.
7 causal beats, 30 sec, original Yellow Hero and voxel fox, no source art."""
from pathlib import Path
import math, argparse,json,subprocess
from PIL import Image,ImageDraw
from worldkit import world_frame,W,H,F,block,rect,poly,line
from camera import Box,apply
from hero_v4 import draw_hero
from v6_character_catalog import draw_creature
DUR,FPS=30,30
def E(t,a,b):u=max(0,min(1,(t-a)/max(.001,b-a)));return u*u*(3-2*u)
def L(a,b,u):return a+(b-a)*u
def ell(d,x,y,rx,ry,c,o=None,w=2):d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c,outline=o,width=w)
def gem(d,x,y,s=.9):
 pts=[(x-22*s,y-7*s),(x-11*s,y-25*s),(x+12*s,y-25*s),(x+24*s,y-7*s),(x,y+22*s)]
 poly(d,pts,'#69d9df','#254b64',3);poly(d,[(x-11*s,y-25*s),(x,y-9*s),(x-22*s,y-7*s)],'#d7f5ed','#61aeb7')
 poly(d,[(x,y-9*s),(x+24*s,y-7*s),(x,y+22*s)],'#418ea6','#38788d');line(d,[(x-11*s,y-25*s),(x+12*s,y-25*s)],'#f0fbeb',3)
def star(d,x,y,t,c='#ffe6a3'):
 r=6+3*math.sin(t*8);line(d,[(x-r,y),(x+r,y)],c,2);line(d,[(x,y-r),(x,y+r)],c,2)
def hero(im,x,y,t,pose='IDLE',face=1,p1=None,u=0,weapon=False,target=None,hand_target=None):
 a=draw_hero(im,x,y,t,pose,face,p1=p1,u=u,target=target,weapon=weapon,hand_target=hand_target)
 return a,Box(max(1,min(x-53,a['head'][0]-29,a['hand'][0]-12)),max(0,min(y-180,a['head'][1]-34,a['hand'][1]-12)),min(W-1,max(x+50,a['head'][0]+29,a['hand'][0]+15)),min(H-1,y+12))
def fox(im,x,y,t,face=1,moving=False,sc=.86):
 d=ImageDraw.Draw(im);ell(d,x,y-2,32*sc,4,'#394c56')
 draw_creature(d,x,y,t,'fox',sc,face=face,moving=moving)
 return Box(max(0,x-72*sc),max(0,y-90*sc),min(W-1,x+72*sc),min(H-1,y+7))
def pit(d,theme):
 # playfield opening and deeper geological layers. Pit extends from x 230..440.
 rect(d,230,F,210,H-F,'#1b2a39')
 for y in range(F,H,38):
  block(d,210,y,20,38,(68,87,101),0,y,True);block(d,440,y,20,38,(68,87,101),0,y+2,True)
 for x in range(235,439,28):poly(d,[(x,H-8),(x+12,H-50),(x+23,H-8)],'#65727e','#374f65',2)
def elevator(d,p_y):
 block(d,285,p_y,112,14,(152,113,71),0,31);rect(d,285,p_y,112,4,'#d7b377')
def pulley(d,py,by):
 # Clearly linked rope passes over a pair of fixed wheels, both carriers shown.
 for x in (337,505):ell(d,x,555,15,15,'#8c8c80','#323c4b',3);ell(d,x,555,5,5,'#344b56')
 line(d,[(337,py),(337,555),(505,555),(505,by-5)],'#cab389',5)
 for xx in (337,505):ell(d,xx,555,5,5,'#5e6b74')
def basket(d,by,loaded=0):
 rect(d,478,by,54,31,'#9d8057','#5f4d3f',3)
 for x in (483,495,507,519):line(d,[(x,by+4),(x,by+25)],'#c8aa77',3)
 line(d,[(478,by),(505,by-14),(532,by)],'#ae9468',3)
 if loaded:gem(d,505,by-17,.64)
def boulder(d,x,y,rot):
 r=42;n=10;pts=[(x+math.cos(rot+j*math.tau/n)*r,y+math.sin(rot+j*math.tau/n)*r) for j in range(n)]
 poly(d,pts,'#84989d','#40505a',4);poly(d,[(x-15,y-24),(x+11,y-30),(x+25,y-4),(x+1,y+21),(x-22,y+4)],'#a0afb0','#63777b',3)
 line(d,[(x-8,y-29),(x-2,y-7),(x-22,y+4)],'#566972',3)
def gate(d,x,y,op):
 dy=op*155
 for k in range(4):rect(d,x+k*12,y-150-dy,8,153,'#a4a8aa','#4e5a62',2)
 rect(d,x-4,y-157-dy,51,12,'#65777b','#364851',2)
def switch(d,x,y,active):
 rect(d,x-17,y-25,34,24,'#546d6b','#334851',2);rect(d,x-10,y-20-(0 if active else 7),20,10,'#8bd681' if active else '#d5765d','#3d6154',2)
def crate(d,x,y,openq):
 rect(d,x-42,y-62,84,62,'#96734e','#574637',3);rect(d,x-7,y-35,14,17,'#d0ae61','#59473b',2)
 poly(d,[(x-42,y-62),(x+42,y-62),(x+38,y-62-33*openq),(x-38,y-62-33*openq)],'#ad8a57','#68523e',3)
def render(t):
 if t<15.5:
  im=world_frame('crystal_mine',t,29);d=ImageDraw.Draw(im);pit(d,'crystal_mine')
  # first frame: fox slipping from tiny ledge. Hero and visible blue gem above.
  if t<2.1:
   ledge=F+13+20*E(t,0.7,1.4)
   block(d,307,ledge,82,14,(110,114,120),0,31)
   line(d,[(345,ledge),(337,ledge+6),(350,ledge+13)],'#393e52',3)
   if t>1.0:
    for j in range(7):rect(d,309+j*11,ledge+E(t,1,2.1)*(j*7+60),7,7,'#849497')
  py=L(F+150,F,E(t,10.3,14.6))
  by=L(F-180,F-30,E(t,10.3,14.6))
  pulley(d,py,by);elevator(d,py);basket(d,by,loaded=t>=10.1)
  # Gem pedestal, fetch, deposit. Exact hand attachment for carried crystal.
  block(d,550,F-60,65,60,(112,132,149),0,12)
  if t<5.2:gem(d,580,F-79,1.15);star(d,580,F-122,t)
  if t<2.0:
   hx=L(479,493,E(t,0,.55));hy=F;pose='POINT' if t<.8 else 'SCARED';face=-1
  elif t<5.3:
   hx=L(493,537,E(t,2,4.8));hy=F;pose='WALK' if t<4.7 else 'GRIP';face=1
  elif t<8.5:
   hx=L(537,469,E(t,5.3,8.5));hy=F;pose='WALK';face=-1
  elif t<10.3:hx=477;hy=F;pose='POINT';face=1
  else:hx=L(477,452,E(t,10.3,11.4));hy=F;pose='POINT' if t<14.6 else 'CHEER';face=-1
  hand_target=(580,F-79) if 4.75<=t<5.3 else (505,by-17) if 9.35<=t<10.12 else None
  a,hbox=hero(im,hx,hy,t,pose,face,hand_target=hand_target)
  d=ImageDraw.Draw(im)
  if 5.2<=t<10.1:
   # The diamond is always connected to the hero's hand until it is lowered into basket.
   xx,yy=a['hand'];q=E(t,9.2,10.1);gem(d,L(xx,505,q),L(yy-11,by-17,q),.78)
  if t<1.05:fy=F+12
  elif t<2.35:fy=L(F+12,py,E(t,1.05,2.35))
  else:fy=py
  fx=L(340,338,E(t,1,2.1));fx=L(fx,463,E(t,14.65,15.5)) if t>14.65 else fx
  if 14.65<t<15.5:fy-=35*math.sin(math.pi*E(t,14.65,15.5))
  fbox=fox(im,fx,fy,t,face=1,moving=t>14.65,sc=.76)
  # Include pit+fox+hero during hook and lift, then cut onto the actual hand/basket.
  if 5.2<t<10.15:boxes=[hbox,Box(462,555,538,851)]
  elif t<4:boxes=[hbox,fbox,Box(286,550,618,py+17)]
  elif t<5.25:boxes=[hbox,Box(540,F-145,624,F)]
  else:boxes=[hbox,fbox,Box(284,550,538,max(py,by+31))]
  return apply(im,boxes,preferred_width=480 if t<5 or t>10 else 395,margin=12,center_hint=(430,710 if t<5 or t>10 else 699))
 # Exit corridor; the reward is obtained by fox finding a switch, not violence.
 s=t-15.5;im=world_frame('woodland' if s>=9.5 else 'crystal_mine',t,31);d=ImageDraw.Draw(im)
 # side-scrolling puzzle: large moving rock, gate and a little access tunnel.
 if s<9.5:
  gate(d,548,F,E(s,8.2,9.4));switch(d,603,F,s>=8.2)
  block(d,429,F-122,73,14,(114,135,146),0,32)
  # Small tunnel under iron door, enough for fox only.
  rect(d,538,F-45,92,44,'#263c44','#5a7581',3)
  if s<6.6:
   bx=L(28,421,E(s,.8,6.6));by=F-42
  else:bx=L(421,507,E(s,6.6,8.2));by=F-42
  if s<8.2:boulder(d,bx,by,s*5.4)
  else:
   # Fox switch opens gate and lowers a stop block in front of rolling stone.
   boulder(d,507,F-42,8.2*5.4);block(d,536,F-66,13,66,(136,145,149),0,5)
  if s<4.4:
   hx=L(235,418,E(s,0,4.4));pose='RUN';hy=F
  elif s<6.1:hx=L(418,470,E(s,4.4,6.1));hy=L(F,F-122,E(s,4.4,6.1))-78*math.sin(math.pi*E(s,4.4,6.1));pose='JUMP'
  elif s<8.2:hx=473;hy=F-122;pose='SCARED'
  else:hx=L(473,585,E(s,8.2,9.5));hy=L(F-122,F,E(s,8.2,9.5))-58*math.sin(math.pi*E(s,8.2,9.5));pose='JUMP'
  if s<4.8:fx=L(300,520,E(s,0,4.8))
  elif s<8.2:fx=L(520,575,E(s,4.8,8.2))
  else:fx=575
  a,hbox=hero(im,hx,hy,t,pose,1);fbox=fox(im,fx,F,t,1,moving=s<8.2,sc=.72)
  if s<4.2:boxes=[hbox,fbox,Box(max(0,bx-44),F-90,min(W,bx+44),F)]
  elif s<6.8:boxes=[hbox,Box(max(0,bx-44),F-90,min(W,bx+44),F),Box(534,F-160,618,F)]
  else:boxes=[hbox,fbox,Box(538,F-180,639,F)]
  return apply(im,boxes,preferred_width=485,margin=12,center_hint=(L(290,510,E(s,2,7)),F-135))
 # New warm forest outside the exit. Fox retrieves a little crystal from a crate.
 d=ImageDraw.Draw(im);cx=453;op=E(s,9.5,10.7);crate(d,cx,F,op)
 hx=L(215,257,E(s,9.5,10.8));pose='POINT' if s<12.65 else 'CHEER';a,hbox=hero(im,hx,F,t,pose,1)
 fx=L(430,334,E(s,10.8,12.6));fbox=fox(im,fx,F,t,-1,moving=10.8<s<12.6,sc=.79)
 d=ImageDraw.Draw(im)
 if s<10.65:gem(d,cx,F-78,.65)
 elif s<12.65:
  gem(d,fx-25,F-38,.6)
 else:
  # The fox's gift reaches the hand; returned kindness drives the payoff.
  xx,yy=a['hand'];q=E(s,12.65,13.18);gem(d,L(fx-25,xx,q),L(F-38,yy-9,q),.65);star(d,xx,yy-50,t)
 return apply(im,[hbox,fbox,Box(406,F-120,500,F)],preferred_width=400,margin=12,center_hint=(350,F-140))
CUES=[(.35,'wow',-2),(1.10,'stone_hit',-1),(1.18,'fear_a',-1),(2.32,'landing',-3),(2.45,'stone_hit',-4),(4.55,'step_stone',-2),(5.16,'pickup_gem',-2),(5.9,'step_stone',-4),(6.33,'step_stone',-3),(7.2,'cloth',-4),(8.06,'step_stone',-4),(9.5,'cloth',-4),(10.06,'stone_hit',-4),(10.3,'chain',-3),(11.4,'gear',-5),(12.6,'wood_shift',-4),(14.45,'landing',-4),(14.78,'yay',-2),(15.43,'landing',-5),(15.6,'stone_hit',0),(16.25,'fear_b',-1),(16.8,'step_stone',-2),(17.25,'step_stone',-2),(17.7,'step_stone',-3),(18.15,'step_stone',-2),(19.2,'stone_hit',-1),(19.9,'cinematic_whoosh',-3),(21.6,'landing',-1),(22.8,'cloth',-4),(23.69,'switch_real',-2),(23.75,'gate',-2),(24.0,'stone_hit',-2),(24.9,'yeah',-3),(25.45,'latch',-2),(26.15,'reward',-2),(26.4,'wow',-3),(27.3,'step_gravel',-5),(28.19,'pickup_gem',-3),(28.45,'yay',-3)]
def plan():
 return {'title':'The Last Crystal','duration_seconds':30,'fps':30,'width':720,'height':1280,'music_envelope':[{'time':a,'gain_db':b} for a,b in [(0,-42),(2,-47),(5,-40),(10,-43),(14,-40),(16,-48),(20,-44),(24,-42),(26,-39),(29.5,-42),(30,-50)]] ,'ambience':[{'start':0,'end':26.2,'name':'room','level_db':-43}], 'target_lufs':-24,'gentle_master_gain':False,'sound_cues':[dict(time=t,name=n,gain=g,actor=n,pan=0,duck_db=5.0 if n in ('wow','yay','yeah','fear_a','fear_b') else 3) for t,n,g in CUES]}
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--plan',action='store_true');a=p.parse_args()
 if a.plan:a.out.write_text(json.dumps(plan(),indent=2));return
 if a.preview:
  ts=[.2,1.15,2.2,4.95,5.6,8.9,10.18,11.9,14.4,15.2,16.1,18.5,20.4,22.2,23.7,24.8,25.5,26.5,27.4,28.3,29.7]
  sheet=Image.new('RGB',(180*7,320*3));d=ImageDraw.Draw(sheet)
  for i,t in enumerate(ts):sheet.paste(render(t).convert('RGB').resize((180,320)),(i%7*180,i//7*320));d.rectangle((i%7*180,i//7*320,i%7*180+48,i//7*320+15),fill='#233340');d.text((i%7*180+2,i//7*320+1),str(t),fill='white')
  sheet.save(a.out,quality=94);return
 f=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(a.out)],stdin=subprocess.PIPE)
 for i in range(900):f.stdin.write(render(i/30).convert('RGB').tobytes())
 f.stdin.close();assert f.wait()==0
if __name__=='__main__':main()
