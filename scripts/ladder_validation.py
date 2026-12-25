"""Private rung contact validation with alternating world-space stance contacts.
No image assets. Each ladder scales with character proportions, not a fixed one-size rig.
"""
from pathlib import Path
from PIL import Image,ImageDraw
import argparse,json,math,numpy as np
from guest_joint_rig import DESIGNS,draw_guest
from gesture_helpers import clip,smooth
from combat_pose_rig import sample,draw_actor
W,H=540,960;X=245;FLOOR=690;HEIGHT=235;CYCLE=.9;PITCH=18;STANCE=.60
def hero(im,x,y,t,target=None):
 phase=(t*1.4)%1;u=smooth(phase if phase<.5 else 1-phase)*2
 st=sample([(0,x,y,'climbA',1,-.8,0),(1,x,y,'climbB',1,-.8,0)],u)
 parts=[(a-x+130,b-y+220) for a,b in st[4]];sc=1.98
 ox,oy=round(x-130*sc),round(y-220*sc);world=lambda v:(ox+v[0]*sc,oy+v[1]*sc)
 if target:
  for name,ri,ji,ei,L1,L2 in [('far_hand',1,3,4,28,27),('hand',1,5,6,28,27),('far_foot',0,7,8,25,27),('near_foot',0,9,10,25,27)]:
   dest=((target[name][0]-ox)/sc,(target[name][1]-oy)/sc);r=parts[ri];dx,dy=dest[0]-r[0],dest[1]-r[1];D=max(.001,math.hypot(dx,dy));dd=min(D,L1+L2-.01);ux,uy=dx/D,dy/D;m=(L1*L1-L2*L2+dd*dd)/(2*dd);bb=math.sqrt(max(0,L1*L1-m*m));parts[ji]=(r[0]+ux*m-uy*bb,r[1]+uy*m+ux*bb);parts[ei]=(r[0]+ux*dd,r[1]+uy*dd)
 small=Image.new('RGBA',(300,300));draw_actor(ImageDraw.Draw(small),(130,220,1,st[3],parts,st[5]),True,0,weapon=False);tile=small.resize((round(300*sc),round(300*sc)),Image.Resampling.LANCZOS);im.paste(tile,(ox,oy),tile)
 return {'head':world(parts[2]),'hand':world(parts[6]),'far_hand':world(parts[4]),'near_foot':world(parts[10]),'far_foot':world(parts[8])}
def anchors_nominal(name):
 if name=='yellow_hero':return hero(Image.new('RGBA',(1,1)),X,FLOOR,.4)
 return draw_guest(Image.new('RGBA',(1,1)),name,X,FLOOR,1,'CLIMB','CLIMB',0,.4,height=HEIGHT)
def target_track(name,t):
 a=anchors_nominal(name);root=FLOOR-PITCH*t/CYCLE
 # Reach toward a rung, with every planted grip/sole held at a fixed world coordinate.
 # A few-pixel safety margin from full joint extension leaves room for body travel.
 out={};phases={}
 for k,shift in [('hand',0),('far_hand',.5),('near_foot',.5),('far_foot',0)]:
  ph=(t/CYCLE+shift)%1;start=t-ph*CYCLE;phases[k]=ph
  # shorten upper arm extension slightly by bringing the grip toward actor.
  base=a[k];xx=X+(base[0]-X)*(.83 if 'hand' in k else .8);rel=base[1]-FLOOR+(10 if 'hand' in k else -1)
  mid_root=FLOOR-PITCH*(start+CYCLE*STANCE*.5)/CYCLE
  y0=round((mid_root+rel)/PITCH)*PITCH;y1=y0-PITCH
  if ph<STANCE:out[k]=(xx,y0)
  else:
   q=(ph-STANCE)/(1-STANCE);out[k]=(xx+3*math.sin(math.pi*q),y0-PITCH*smooth(q))
 return root,out,phases
def frame(name,t,preview=False):
 root,target,phase=target_track(name,t);im=Image.new('RGBA',(W,H),'#354d59' if preview else (0,0,0,0))
 if preview:
  d=ImageDraw.Draw(im);x0=min(v[0] for v in target.values())-20;x1=max(v[0] for v in target.values())+20
  for x in (x0,x1):d.line((x,270,x,FLOOR+30),fill='#ae926c',width=8)
  for y in range(270,FLOOR+31,PITCH):d.line((x0,y,x1,y),fill='#b59b71',width=5)
  d.rectangle((0,FLOOR,W,H),fill='#526458')
 a=hero(im,X,root,t,target) if name=='yellow_hero' else draw_guest(im,name,X,root,1,'CLIMB','CLIMB',0,t,height=HEIGHT,hand_target=target['hand'],far_hand_target=target['far_hand'],foot_targets=[target['far_foot'],target['near_foot']])
 return im,a,target,phase
def main():
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--preview',type=Path,required=True);a=p.parse_args();r={}
 names=['yellow_hero',*DESIGNS];sheet=Image.new('RGB',(4*175,4*195*len(names)),'#253844')
 # Use a compact 4-column contact sheet per avatar, grouped 4 rows of times.
 sheet=Image.new('RGB',(4*175,195*len(names)),'#253844')
 for j,name in enumerate(names):
  errors={k:[] for k in ('hand','far_hand','near_foot','far_foot')}
  for i in range(55):
   t=i/30;_,actual,target,ph=frame(name,t)
   for k in errors:
    if ph[k]<STANCE:errors[k].append(math.dist(actual[k],target[k]))
  row={k:{'count':len(v),'p95_px':round(float(np.percentile(v,95)),2),'max_px':round(max(v),2)} for k,v in errors.items()};r[name]=row
  print(name,row)
  for i,t in enumerate((0,.35,.75,1.4)):
   im,*_=frame(name,t,True);tile=im.crop((95,300,440,760)).convert('RGB').resize((175,190));d=ImageDraw.Draw(tile);d.rectangle((0,0,175,19),fill='#20303b');d.text((3,2),f'{name} {t:.2f}',fill='#eee7d8');sheet.paste(tile,(i*175,j*195))
 a.report.write_text(json.dumps(r,indent=2));sheet.save(a.preview,quality=92)
if __name__=='__main__':main()
