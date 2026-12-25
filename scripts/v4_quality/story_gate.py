"""A story-plan gate, not a measured viewer-retention predictor.
Requires authored visual actions, changed world state, clear consequence and a pay-off.
"""
from pathlib import Path
import json
def validate_story(item):
 problems=[];beats=item['beats'];dur=float(item['duration'])
 if not 24<=dur<=60:problems.append('Target 24–60 seconds')
 if not item.get('hook') or beats[0]['start']!=0 or beats[0]['end']>2.5:problems.append('First-frame hook with immediate visible problem required')
 if not item.get('goal') or not item.get('lesson_or_payoff'):problems.append('Clear goal and earned ending required')
 if not item.get('world') or not item.get('cast'):problems.append('Specify cast and world')
 prev=0;last=None;seen=set();changes=0;states=set(item.get('initial_state',[]))
 for i,b in enumerate(beats):
  if abs(b['start']-prev)>.005:problems.append(f'Beat {i} has a gap/overlap')
  if not 0<b['end']-b['start']<=5.25:problems.append(f'Beat {i} stalls or runs too long')
  prev=b['end'];action=b.get('action','');change=b.get('change','')
  if not action or not change:problems.append(f'Beat {i} has no visible action or consequence')
  if change==last or change in seen:problems.append(f'Beat {i} repeats same state change')
  else:changes+=1;seen.add(change)
  last=change
  needed=set(b.get('requires',[]));missing=needed-states
  if missing:problems.append(f'Beat {i} depends on unseen setup: {sorted(missing)}')
  states.update(b.get('establishes',[]))
  if not b.get('focus'):problems.append(f'Beat {i} needs named visual subject')
 if abs(prev-dur)>.005:problems.append('Beat timeline does not cover whole video')
 if item.get('payoff_requires') and not set(item['payoff_requires'])<=states:problems.append('Ending depends on missing setup')
 if changes<6:problems.append('Need at least six distinct consequences')
 return {'id':item['id'],'plan_valid':not problems,'errors':problems,'duration':dur,'beats':len(beats),'distinct_changes':changes,'perceptual_review_required':['Can a viewer describe the goal, reveal and ending muted?','Do character faces, hand contact and movement read clearly?','Is each vocal/sound on the matching action?','Is music comfortable in earphones?','Actual audience retention is not predicted by this gate.']}
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args()
 plans=json.loads(a.input.read_text());r=[validate_story(x) for x in plans];a.report.write_text(json.dumps(r,indent=2,ensure_ascii=False));print(json.dumps([(q['id'],q['plan_valid'],q['beats']) for q in r]));assert all(q['plan_valid'] for q in r)
if __name__=='__main__':main()
