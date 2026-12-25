"""Deterministic anchor and story validation. No numerical quality percentage."""
import math,copy,json
from pathlib import Path
from PIL import Image
from hero_v4 import draw_hero
from story_gate import validate_story
from camera import Box,frame
C=Path(__file__).resolve().parent
rows=[]
for pose in ('WALK','RUN'):
 sr=56 if pose=='RUN' else 45;maxerr=0;count=0
 for x in range(90,550,3):
  for face in (-1,1):
   a=draw_hero(Image.new('RGBA',(1,1)),x,812,.3,pose,face)
   for j,k in ((0,'far_foot'),(1,'near_foot')):
    dist=x*face;ph=(dist/sr+.5*j)%1
    if ph<=.56:
     target=(face*(dist-ph*sr+sr*.25),810)
     maxerr=max(maxerr,math.dist(a[k],target));count+=1
 assert maxerr<.001
 rows.append({'pose':pose,'contacts':count,'max_world_anchor_error_px':maxerr})
hands=[]
for t,x,target in [(5,537,(580,733)),(9.8,477,(505,615))]:
 a=draw_hero(Image.new('RGBA',(1,1)),x,812,t,'GRIP',1,hand_target=target)
 err=math.dist(a['hand'],target);assert err<.001;hands.append({'time':t,'hand_contact_error':err})
plans=json.loads((C/'story-plans.json').read_text());assert all(validate_story(p)['plan_valid'] for p in plans)
bad=copy.deepcopy(plans[0]);bad['beats'][3]['requires']=['never_shown'];assert not validate_story(bad)['plan_valid']
bad=copy.deepcopy(plans[0]);bad['beats'][4]['change']=bad['beats'][3]['change'];assert not validate_story(bad)['plan_valid']
bad=copy.deepcopy(plans[0]);bad['beats'][0]['end']=6;assert not validate_story(bad)['plan_valid']
try:frame([Box(-5,40,30,70)]);raise AssertionError('out of stage accepted')
except ValueError:pass
r={'planted_foot_test':rows,'hand_contacts':hands,'story_contract_negative_cases':3,'off_stage_subject_rejected':True,'limit':'Anchor constraints and story manifest checks only; visually perceived motion, story readability, actual retention and headphone comfort need separate review.'}
(C/'motion-qa.json').write_text(json.dumps(r,indent=2));print(r)
