"""Data-only V7 storyboard. Reject unrenderable actions, don't fake narrative labels.
All values finite, bounded and allowlisted; no executable code, URLs, file paths."""
import json,math,re
from pathlib import Path
WORLDS=('woodland','crystal_mine','snow_peak','sandstone_ruins','lava_forge','sky_islands','haunted_woods','village','sunken_ruins','city_street','classic_neighborhood','classic_home','superhero_rooftop','industrial_arena','block_frontier')
CAST=('hero','doraemon','motu','patlu','sonic','spongebob','tom','naruto','goku','pikachu','oggy','shinchan','ben10','chhota_bheem','fox','rabbit','slime','golem','bone_guard','moss_spark','bat','pig','wolf','spider')
PROPS=('gem','samosa','laddu','cake','chest','crate','rock','switch','lever','gate','beam','platform','ladder','spikes','lantern','ball','map','coin','cart','door','rope','bridge','barrier','apple','carrot','mimic','trophy','bench')
MOVES=('walk','run','jump','slide','climb','fall','fly','drag','recoil')
ACTIONS=('idle','look','react','talk','cheer','think','block','attack','pickup','drop','give','press','open','push','pull','catch','reveal')+MOVES
EMOTIONS=('neutral','fear','surprise','joy','angry','determined','sad','thinking','embarrassed','talk')
POWERS=('sword','punch','kick','staff','mallet','swatter','air','spin','beam','electric','watch','shock','orb','karate')
MATERIALS=('stone','wood','gravel','dirt','metal','concrete','tile','cloth','snow','ice','asphalt','rooftop','floor')
STATES=('closed','open','off','on','broken','hidden','visible','stunned','defeated')
ID=re.compile(r'^[a-z][a-z0-9_]{0,19}$')
def fail(s):raise ValueError(s)
def ident(x,k):
 if not isinstance(x,str) or not ID.fullmatch(x):fail(k+' invalid ID: use lower_case letters/numbers')
 return x
def label(x,n,k):
 if not isinstance(x,str) or not x.strip() or len(x)>n:fail(k+' must be nonempty text up to '+str(n))
 return x.strip()
def num(x,lo,hi,k):
 if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x) or not lo<=x<=hi:fail(k+f' must be within {lo}..{hi}')
 return round(float(x),3)
def pos(x,k):
 if not isinstance(x,list) or len(x)!=2:fail(k+' expected [x,y]')
 return [num(x[0],45,595,k+' x'),num(x[1],275,812,k+' y')]
def choice(x,opts,k):
 if x not in opts:fail(k+' unsupported: '+str(x))
 return x
def obj(x,keys,k):
 if not isinstance(x,dict) or set(x)-set(keys):fail(k+' unknown fields: '+str(sorted(set(x)-set(keys)) if isinstance(x,dict) else type(x).__name__))
 return x
def arr(x,lo,hi,k):
 if not isinstance(x,list) or not lo<=len(x)<=hi:fail(k+f' length must be {lo}..{hi}')
 return x
def validate(raw,review_mode=False):
 obj(raw,('version','title','story','lesson','scenes','silent','music'), 'plan')
 if raw.get('version')!=7:fail('version must be 7')
 if raw.get('silent',True) is not True:fail('Silent visual storytelling only (nonverbal reaction sounds allowed)')
 if raw.get('music','soft') not in ('soft','none'):fail('music must be soft or none')
 scenes=arr(raw.get('scenes'),5 if not review_mode else 1,12,'scenes')
 out={'version':7,'title':label(raw.get('title'),100,'title'),'story':label(raw.get('story'),1400,'story'),'lesson':label(raw.get('lesson'),200,'lesson'),'silent':True,'music':raw.get('music','soft'),'scenes':[]}
 total=0;prev=None
 for si,s in enumerate(scenes):
  k=f'Scene {si+1}'
  obj(s,('world','seconds','beat','change','transition','material','actors','objects','actions','focus'),k)
  world=choice(s.get('world'),WORLDS,k+' world');sec=num(s.get('seconds'),1.6,7,k+' seconds');sec=round(sec*30)/30;total+=sec
  mat=choice(s.get('material','stone'),MATERIALS,k+' material')
  if si==0 and sec>5.5:fail('First scene must engage and change quickly, maximum 5.5 seconds')
  beat=label(s.get('beat'),260,k+' beat');change=label(s.get('change'),200,k+' change')
  if prev==change:fail(k+' repeats prior story change')
  prev=change
  acts={};props={}
  for a in arr(s.get('actors'),1,5,k+' actors'):
   obj(a,('id','kind','pos','face','emotion','state'),k+' actor');id=ident(a.get('id'),k+' actor'); 
   if id in acts:fail('Duplicate actor '+id)
   acts[id]={'id':id,'kind':choice(a.get('kind'),CAST,k+' kind'),'pos':pos(a.get('pos'),k+' actor pos'),'face':choice(a.get('face',1),(-1,1),k+' face'),'emotion':choice(a.get('emotion','neutral'),EMOTIONS,k+' emotion'),'state':choice(a.get('state','visible'),('visible','hidden','stunned','defeated'),k+' initial actor state')}
  for p in arr(s.get('objects',[]),0,10,k+' objects'):
   obj(p,('id','kind','pos','state','scale','owner'),k+' object');id=ident(p.get('id'),k+' prop')
   if id in props or id in acts:fail('Duplicate object/actor '+id)
   owner=p.get('owner')
   if owner is not None and owner not in acts:fail(k+' object owner missing')
   props[id]={'id':id,'kind':choice(p.get('kind'),PROPS,k+' prop kind'),'pos':pos(p.get('pos'),k+' prop pos'),'state':choice(p.get('state','visible'),STATES,k+' state'),'scale':num(p.get('scale',1),.45,1.6,k+' scale')}
   if owner:props[id]['owner']=owner
  ids=set(acts)|set(props); focus=arr(s.get('focus'),1,5,k+' focus')
  if len(set(focus))!=len(focus) or any(f not in ids for f in focus):fail(k+' focus must contain unique actor/prop IDs')
  events=[];busy={};moving_count=0
  for ev in arr(s.get('actions'),1,12,k+' actions'):
   obj(ev,('actor','verb','at','dur','to','target','emotion','power','effect','recipient','strength','height','material'),k+' action')
   who=ev.get('actor');verb=choice(ev.get('verb'),ACTIONS,k+' verb')
   if who not in acts:fail(k+' action actor missing')
   at=num(ev.get('at'),0,sec-.15,k+' start');du=num(ev.get('dur'),.18,sec,k+' duration')
   if at+du>sec+.003:fail(k+' action exceeds scene')
   for a,b in busy.setdefault(who,[]):
    if at<b-.004 and at+du>a+.004:fail(k+' actions overlap for '+who)
   busy[who].append((at,at+du))
   action={'actor':who,'verb':verb,'at':at,'dur':du,'emotion':choice(ev.get('emotion',acts[who]['emotion']),EMOTIONS,k+' emotion'),'strength':num(ev.get('strength',.65),.12,1,k+' strength'),'material':choice(ev.get('material',mat),MATERIALS,k+' action material')}
   if 'to' in ev:action['to']=pos(ev['to'],k+' to')
   if verb in MOVES or verb in ('push','pull'):
    if 'to' not in action:fail(k+' '+verb+' requires explicit to position')
    moving_count+=1
   target=ev.get('target')
   if target is not None:
    if target not in ids or target==who:fail(k+' unknown target')
    action['target']=target
   if verb in ('attack','pickup','drop','give','press','open','push','pull','drag','catch','reveal','climb','block') and target is None:fail(k+' '+verb+' requires named target')
   if verb in ('pickup','drop','give','press','open','push','pull','drag','catch','reveal','climb') and target not in props:fail(k+' target must be object')
   if verb=='climb' and props[target]['kind']!='ladder':fail(k+' climb needs actual ladder')
   if verb=='attack':
    action['power']=choice(ev.get('power','punch'),POWERS,k+' attack power')
   if 'recipient'in ev:
    if verb!='give' or ev['recipient'] not in acts or ev['recipient']==who:fail(k+' invalid gift recipient')
    action['recipient']=ev['recipient']
   if verb=='give' and 'recipient' not in action:fail(k+' give needs recipient')
   if 'height' in ev:action['height']=num(ev['height'],35,225,k+' jump height')
   if 'effect' in ev:
    effect=arr(ev['effect'],1,3,k+' effect');action['effect']=[]
    if verb not in ('attack','press','open','push','pull','drag','reveal','catch','block'):fail(k+' unsupported effect trigger')
    for e in effect:
     obj(e,('target','state'),k+' effect')
     if e.get('target') not in ids:fail(k+' effect target missing')
     st=choice(e.get('state'),STATES,k+' effect state');action['effect'].append({'target':e['target'],'state':st})
   events.append(action)
  if not any(e['verb'] not in ('idle','look','react','talk','cheer','think') for e in events) and si!=len(scenes)-1:fail(k+' needs a visible action that changes the scene')
  # Validate carrying ownership and physical reach at each event, including moves.
  # World y is foot plane; reach targets are computed in renderer from item anchors.
  # A deliberate long-range projectile can hit targets outside melee reach.
  positions={id:list(a['pos']) for id,a in acts.items()}; owners={id:p.get('owner') for id,p in props.items()}
  for e in sorted(events,key=lambda e:e['at']):
   who=e['actor'];verb=e['verb'];tar=e.get('target');x,y=positions[who]
   if tar in props and verb in ('pickup','press','open','catch','give','drop'):
    if owners[tar] not in (None,who):fail(k+' object already held by another actor')
    if verb in ('give','drop') and owners[tar]!=who:fail(k+' cannot give/drop without pickup or starter owner')
    if verb in ('pickup','press','open','catch') and owners[tar] is None:
     px,py=props[tar]['pos']
     if abs(px-x)>140 or abs(py-y)>235:fail(k+' unreachable '+verb+'; move to the target first')
    if verb in ('pickup','catch'):owners[tar]=who
    if verb=='drop':owners[tar]=None
    if verb=='give':
     if abs(positions[e['recipient']][0]-x)>180:fail(k+' unreachable recipient')
     owners[tar]=e['recipient']
   if 'to'in e:positions[who]=e['to']
  # Require at least one of the documented immediate action/target pairs, not merely prose.
  if si==0 and not any(e['at']<=1.0 and e['verb'] not in ('idle','look','talk','think','cheer') for e in events):fail('Opening needs visible action in first second')
  out['scenes'].append({'world':world,'seconds':sec,'beat':beat,'change':change,'transition':choice(s.get('transition','cut'),('cut','continue'),k+' transition'),'material':mat,'actors':list(acts.values()),'objects':list(props.values()),'actions':sorted(events,key=lambda x:x['at']),'focus':focus})
 if not review_mode and not 24<=total<=60:fail('Total duration must be 24–60s')
 if total>60:fail('Too long')
 return out
GUIDE="""You are a SILENT VISUAL STORY DIRECTOR. Produce JSON ONLY, version 7. Make the user's exact story goal and ending understandable without dialogue or text. Unsupported things MUST be honestly adapted using supported actors, objects and verbs; never make up a verb. Do NOT just describe an action in beat text: the actors/objects/action timeline are what will be rendered. Initial positions are stage world pixels x=45..595, feet/base y=275..812 (ground 812). No off-stage characters. Use deliberate cuts when environment changes, but maintain geography/ownership/character identity. Start in a visible problem in the first second. Keep each 2–5s beat causal: attempt -> obstacle -> reaction -> result, not random action. 5–12 scenes, 24–60 total seconds. One clear goal and an earned (funny, emotional or lesson) payoff. Face/gesture expresses emotion; no speech, subtitles, or music needed for comprehension. Each actor's simultaneous actions cannot overlap. Walk/run/jump/slide/climb/fall/fly/drag/recoil/push/pull need explicit to=[x,y]. Climb target must be ladder. Attack target and power allowed. For each action at/dur are scene-relative seconds, actual event; effect changes an actual named object/actor at contact. For pickup, press, open, catch move actor within 140px horizontally before action. Initial owner specifies prop in hand; pickup attaches prop to actual hand until drop/give, give needs recipient. Target-bearing verbs require existing actor/object IDs; pickup/drop/give/press/open/catch/reveal/climb/drag/push/pull target objects; attack/block may target characters or objects. Include actual reaction event for other actor, explicit action instead of story text. Objects are placed at base (floor normally); use platform/ladder for higher positions. Keep staged groups separated and visible; focus lists required actors/objects for current shot. Music is 'soft' or 'none'. The renderer creates Foley from physical events and only nonverbal human reactions, not random sound labels. Avoid uninterrupted walking or same fight repeated.
"""
GUIDE+=f"Worlds: {list(WORLDS)}\nCast: {list(CAST)}\nObjects: {list(PROPS)}\nActions: {list(ACTIONS)}\nEmotions: {list(EMOTIONS)}\nPowers: {list(POWERS)}\nMaterials: {list(MATERIALS)}\nEffect states: {list(STATES)}\n"
GUIDE+='Schema: {"version":7,"title":"...", "story":"full intended story", "lesson":"...", "silent":true,"music":"soft","scenes":[{"world":"city_street","seconds":4,"beat":"What is visually shown","change":"New situation/result","transition":"cut","material":"concrete","actors":[{"id":"h","kind":"hero","pos":[150,812],"face":1,"emotion":"neutral"}],"objects":[{"id":"c","kind":"chest","pos":[245,812],"state":"closed","scale":1}],"actions":[{"actor":"h","verb":"run","at":0,"dur":1,"to":[195,812],"emotion":"determined"},{"actor":"h","verb":"open","at":1.2,"dur":1,"target":"c","emotion":"surprise","effect":[{"target":"c","state":"open"}]}],"focus":["h","c"]}]}'
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();out=validate(json.loads(a.input.read_text()))
 if a.output:a.output.write_text(json.dumps(out,ensure_ascii=False))
 print(out['title'],len(out['scenes']),sum(s['seconds'] for s in out['scenes']))
if __name__=='__main__':main()
