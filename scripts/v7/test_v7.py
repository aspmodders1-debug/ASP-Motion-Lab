"""Preflight schema, authored physical contacts and actual action consequences.
These checks are technical and do not claim viewer interest or listening."""
import copy,json,math
from pathlib import Path
from plan_v7 import validate
from render_v7 import Scene
HERE=Path(__file__).resolve().parent
def require_invalid(p):
 try:validate(p)
 except ValueError:return
 raise AssertionError('invalid plan was accepted')
def test():
 files=['city-rescue.json','hungry-chest.json'];reports=[]
 for file in files:
  p=validate(json.loads((HERE/file).read_text()))
  bad=copy.deepcopy(p);bad['scenes'][0]['actions'][0]['verb']='teleport';require_invalid(bad)
  bad=copy.deepcopy(p);bad['scenes'][0]['actions'][0]['target']='unknown';require_invalid(bad)
  bad=copy.deepcopy(p);bad['scenes'][0]['actions'][0]['to']=[-1,20000];require_invalid(bad)
  bad=copy.deepcopy(p);bad['scenes'][0]['actions'][0]['dur']=90;require_invalid(bad)
  total_contacts=0;maxerr=0;changes=0
  for j,s in enumerate(p['scenes']):
   sc=Scene(s,j)
   for u in (.10,.55,.90):assert sc.draw(s['seconds']*u).size==(720,1280)
   for e in sc.events:
    if e['verb'] in ('pickup','press','open','give','catch'):
     for u in (.54,.58,.62):sc.draw(e['at']+e['dur']*u,audit=True)
    if e.get('effect'):
     impact=e['at']+.58*e['dur'];objects,states,_=sc.objects_at(impact+.001)
     for r in e['effect']:
      actual=objects[r['target']]['state'] if r['target'] in objects else states[r['target']]
      assert actual==r['state'];changes+=1
   total_contacts+=len(sc.contact_audit);maxerr=max(maxerr,max((q['error_px'] for q in sc.contact_audit),default=0))
  assert maxerr<=8,(file,maxerr)
  reports.append(dict(plan=file,scenes=len(p['scenes']),actual_contact_samples=total_contacts,max_contact_error_px=maxerr,executed_effect_changes=changes))
 print(json.dumps(reports,indent=2))
if __name__=='__main__':test()
