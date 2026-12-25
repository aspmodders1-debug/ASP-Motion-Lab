from PIL import Image,ImageDraw,ImageChops
from guest_joint_rig import *
from pathlib import Path
ROOT=Path(__file__).resolve().parent
QA=ROOT/'private-qa';QA.mkdir(exist_ok=True)
# exercise all poses and verify every anchor remains finite and every render visible.
cases=0
for name in DESIGNS:
 for p in POSE:
  for u in [0,.33,.67,1]:
   a=Image.new('RGB',(360,240),'#47616b')
   bounds=draw_guest(a,name,175,190,1,'IDLE',p,u,.57+u*.55,height=138,ability=p=='ATTACK')
   assert len(bounds)==6 and all(math.isfinite(v) for b in bounds.values() for v in b)
   assert ImageChops.difference(a,Image.new('RGB',a.size,'#47616b')).getbbox()
   cases+=1
print(cases,'frames rendered / anchors checked')
# Compare actual rendered pixels at two times and verify mirror preserves joint distances.
for name in DESIGNS:
 for pose in ('WALK','RUN','JUMP','CLIMB','ATTACK','TALK','SAD','HUG','CARRY','CHARGE'):
  a=Image.new('RGB',(360,240),'#47616b');b=a.copy()
  draw_guest(a,name,180,190,1,pose,pose,0,.19,138,ability=True)
  draw_guest(b,name,180,190,1,pose,pose,0,.51,138,ability=True)
  assert ImageChops.difference(a,b).getbbox(),(name,pose)
 a=Image.new('RGB',(360,240),'#47616b');b=a.copy()
 aa=draw_guest(a,name,180,190,1,'RUN','GRIP',.55,.24,138)
 bb=draw_guest(b,name,180,190,-1,'RUN','GRIP',.55,.24,138)
 for k in aa:
  assert abs(aa[k][0]+bb[k][0]-360)<.001 and abs(aa[k][1]-bb[k][1])<.001
print('130 movement samples differ as expected; all 13 mirrored rigs preserve anchors')
# readable QA: 13 character row strips, face + abilities + key motion
poses=['IDLE','RUN','JUMP','CLIMB','ATTACK','TALK','SAD','SCARED','HUG','SLIDE']
for start in (0,5,10):
 names=list(DESIGNS)[start:start+5];out=Image.new('RGB',(len(poses)*180,len(names)*202),'#314855');d=ImageDraw.Draw(out)
 for row,name in enumerate(names):
  for col,p in enumerate(poses):
   xx=180*col; yy=202*row
   d.rectangle((xx,yy,xx+179,yy+201),outline='#557079')
   draw_guest(out,name,xx+81,yy+173,1,p,p,0,.41+(col%3)*.15,height=139,ability=p=='ATTACK')
   d.text((xx+8,yy+7),name if col==0 else p,fill='white')
 out.save(QA/f'contact-{start}.jpg',quality=92)
# filmstrip pose transition
out=Image.new('RGB',(8*170,5*180),'#314855');d=ImageDraw.Draw(out)
for j,name in enumerate(('sonic','goku','pikachu','ben10','doraemon')):
 for i in range(8):
  u=i/7;xx=i*170;yy=j*180
  draw_guest(out,name,xx+78,yy+153,1,'RUN','ATTACK',u,u*.45,height=127,ability=True)
  d.text((xx+5,yy+5),f'{name} {u:.2f}',fill='white')
out.save(QA/'transition.jpg',quality=91)
print('QA strips saved:',QA)
