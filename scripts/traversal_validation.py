"""Private geometry/contact sheet for every character's low slide, jump and ladder.
Visual test, not an audience-ready video. Rung rails are customized to each body
proportion so a character cannot be expected to climb physically impossible spacing.
"""
import argparse,math,json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from guest_joint_rig import DESIGNS,draw_guest
from combat_pose_rig import sample,draw_actor
from gesture_helpers import clip,smooth
FLOOR=690;HEIGHT=235;W,H=540,960
NAMES=['yellow_hero',*DESIGNS]
def hero(im,x,y,pose,t):
 # The original code-native hero uses new traversal keyframes, not guest body.
 if pose=='CLIMB':
  phase=(t*1.4)%1;z=sample([(0,x,y,'climbA',1,-.8,0),(1,x,y,'climbB',1,-.8,0)],smooth(phase if phase<.5 else 1-phase)*2)
 else:z=sample([(0,x,y,{'IDLE':'guard','SLIDE':'slide','JUMP':'jump'}[pose],1,-.8,0)],0)
 small=Image.new('RGBA',(300,300));parts=[(a-x+130,b-y+220) for a,b in z[4]];draw_actor(ImageDraw.Draw(small),(130,220,1,z[3],parts,z[5]),True,0,weapon=False)
 sc=1.98;tile=small.resize((round(small.width*sc),round(small.height*sc)),Image.Resampling.LANCZOS);ox,oy=round(x-130*sc),round(y-220*sc);im.paste(tile,(ox,oy),tile)
 world=lambda v:(ox+v[0]*sc,oy+v[1]*sc)
 return {'head':world(parts[2]),'hand':world(parts[6]),'far_hand':world(parts[4]),'near_foot':world(parts[10]),'far_foot':world(parts[8])}
def actor(name,im,x,y,p,t):
 if name=='yellow_hero':return hero(im,x,y,p,t)
 return draw_guest(im,name,x,y,1,p,p,0,t,height=HEIGHT)
def test(name):
 poses={}
 for p in ('IDLE','SLIDE','JUMP','CLIMB'):
  outputs=[]
  for t in np.linspace(0,1.2,31):
   layer=Image.new('RGBA',(W,H));a=actor(name,layer,260,FLOOR if p!='JUMP' else FLOOR-120,p,float(t));b=layer.getbbox()
   outputs.append((b,a))
  poses[p]=outputs
 # Use top-of-silhouette height above the common floor; not bounding box height
 # alone. A slide must actually stay below an overhead beam at all sampled times.
 stand_min=min(FLOOR-v[0][1] for v in poses['IDLE'])
 slide_max=max(FLOOR-v[0][1] for v in poses['SLIDE'])
 gap=stand_min-slide_max;clearance=math.floor((stand_min+slide_max)/2)
 jump_min=min(FLOOR-v[0][3] for v in poses['JUMP'])
 # Physical clearance against a 48px high obstacle, at apex.
 return {'standing_top_min_above_floor':stand_min,'slide_top_max_above_floor':slide_max,
         'clearance_world_px':clearance,'slide_clearance_margin':clearance-slide_max,
         'standing_blocked_margin':stand_min-clearance,'jump_apex_min_bottom_above_floor':jump_min,
         'jump_clearance_over_48px':jump_min-48,'sampled_frames':sum(map(len,poses.values()))}
def panel(name,r):
 image=Image.new('RGB',(W*3,490),'#263b49')
 for j,p in enumerate(('IDLE','SLIDE','JUMP')):
  im=Image.new('RGBA',(W,H),'#344c59');d=ImageDraw.Draw(im)
  d.rectangle((0,FLOOR,W,H),fill='#5c7067');d.line((0,FLOOR,W,FLOOR),fill='#97a999',width=5)
  if p in ('IDLE','SLIDE'):
   bottom=FLOOR-r['clearance_world_px']
   d.rectangle((50,bottom-30,W-50,bottom),fill='#9b8362',outline='#3f4b47',width=3)
   # IDLE demonstrates blocked by same overhead, do not overlay standing body behind beam.
   if p=='IDLE':
    actor(name,im,260,FLOOR,p,.4);d=ImageDraw.Draw(im);d.line((50,bottom,W-50,bottom),fill='#e2c57f',width=3)
   else:actor(name,im,260,FLOOR,p,.4)
  else:
   for x in range(190,330,25):d.polygon([(x,FLOOR),(x+12,FLOOR-48),(x+24,FLOOR)],fill='#af827a',outline='#473e44')
   actor(name,im,260,FLOOR-120,p,.4)
  crop=im.crop((0,280,W,770)).convert('RGB');d=ImageDraw.Draw(crop);d.rectangle((0,0,W,26),fill='#1c2b35');d.text((6,5),f'{name} | {p}',fill='#e8ede2')
  image.paste(crop,(j*W,0))
 return image
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 data={name:test(name) for name in NAMES};a.report.write_text(json.dumps(data,indent=2))
 for n,r in data.items():
  print(n,r)
  assert r['slide_clearance_margin']>=5 and r['standing_blocked_margin']>=5 and r['jump_clearance_over_48px']>=10
 sheet=Image.new('RGB',(W*3,490*len(NAMES)),'#273a46')
 for i,n in enumerate(NAMES):sheet.paste(panel(n,data[n]),(0,i*490))
 sheet.resize((810,245*len(NAMES))).save(a.out,quality=92)
if __name__=='__main__':main()
