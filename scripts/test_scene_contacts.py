"""Source-level geometry tests for private Forest Shadow.
These check reach and stance TARGET drift only; human-style frame review is still required.
"""
import json,math
import numpy as np
try:
 from forest_mystery_v3 import *
except ImportError:
 from forest_mystery import *
from pathlib import Path
def check():
 errs=[]
 for i in range(round(22.2*30),round(29.25*30)):
  t=i/30;left,right,_=log_geometry(t);rh=left[0]-35;rs=right[0]+16
  ht=(left[0]+7,left[1]-9);hf=(left[0]+18,left[1]-8);st=(right[0]-4,right[1]-19);sf=(right[0]+10,right[1]-24)
  h=sample([k(0,rh,FLOOR,'crouch'),k(38,rh,FLOOR,'crouch')],t);h=hero_contact(h,ht,hf)
  p='CARRY' if 27.1<t<29.6 else 'GRIP'
  a=draw_guest(Image.new('RGBA',(1,1)),'sonic',rs,FLOOR,-1,p,p,0,t,height=132,hand_target=st,far_hand_target=sf)
  errs.append([math.dist(h[4][6],ht),math.dist(h[4][4],hf),math.dist(a['hand'],st),math.dist(a['far_hand'],sf)])
 e=np.asarray(errs)
 result={'hand_load_frames':len(e),'hand_error_world_px_max':dict(zip(('hero_near','hero_far','sonic_near','sonic_far'),np.round(e.max(axis=0),3).tolist())),'hand_error_world_px_p95':dict(zip(('hero_near','hero_far','sonic_near','sonic_far'),np.round(np.percentile(e,95,axis=0),3).tolist())),'stance_target_drift':{}}
 for name,td in [('hero',HERO),('sonic',SONIC)]:
  ds=[];prev=None
  for i in range(1140):
   t=i/30;ph=world_step_targets(td,t,phase_only=True);targets=world_step_targets(td,t)
   if prev and ph:
    for j,p in enumerate(ph):
     if prev[0][j]<.56 and prev[0][j]<=p<.56:ds.append(abs(targets[j][0]-prev[1][j][0]))
   prev=(ph,targets) if ph else None
  result['stance_target_drift'][name]={'intervals':len(ds),'max_world_px':round(max(ds),9)}
 result['generated_visible_foot_cues']=len(footfall_cues())
 assert e[:,:2].max()<.1 and e[:,2:].max()<7
 assert all(s['max_world_px']<.001 for s in result['stance_target_drift'].values())
 assert result['generated_visible_foot_cues']>20
 print(json.dumps(result,indent=2))
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path);a=p.parse_args()
 r=check()
 if a.report:a.report.write_text(json.dumps(r,indent=2))
