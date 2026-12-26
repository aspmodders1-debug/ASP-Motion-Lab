from pathlib import Path
import json
from plan_v7 import validate
F=812
def A(id,kind,x,y=F,face=1,emotion='neutral',state='visible'):return dict(id=id,kind=kind,pos=[x,y],face=face,emotion=emotion,state=state)
def O(id,kind,x,y=F,state='visible',scale=1,owner=None):
 d=dict(id=id,kind=kind,pos=[x,y],state=state,scale=scale)
 if owner:d['owner']=owner
 return d
def E(actor,verb,at,dur,to=None,target=None,emotion='neutral',power=None,effect=None,recipient=None,material=None,height=None):
 a=dict(actor=actor,verb=verb,at=at,dur=dur,emotion=emotion)
 for k,v in [('to',to),('target',target),('power',power),('effect',effect),('recipient',recipient),('material',material),('height',height)]:
  if v is not None:a[k]=v
 return a
def S(world,sec,beat,change,actors,objects,actions,focus,material='concrete',transition='cut'):
 return dict(world=world,seconds=sec,beat=beat,change=change,transition=transition,material=material,actors=actors,objects=objects,actions=actions,focus=focus)
def R(target,state):return dict(target=target,state=state)
# Hero sees a fox trapped by a cart pushed by a frightened stone guardian.
# The Hero stops the cart, fights only defensively, then helps the guardian.
city={'version':7,'title':'Strength Is for Helping','story':'A frightened iron guardian pushes a runaway delivery cart toward a small fox. Yellow Hero stops it, faces the guardian, chooses kindness instead of taking revenge and helps the guardian open a jammed gate. All three go home together.','lesson':'Real strength protects others. Do not judge someone before seeing why they are afraid.','silent':True,'music':'soft','scenes':[
 S('city_street',4.8,'A cart is rolling towards a fox cornered at a barrier. Hero sees it and sprints to help.','Fox endangered by rolling cart',
 [A('h','hero',95),A('g','golem',310),A('f','fox',555,face=-1)],
 [O('cart','cart',402),O('wall','barrier',590)],
 [E('g','push',0,3.3,[370,F],'cart','fear',material='metal'),E('f','react',.7,2.7,emotion='fear'),E('h','run',.15,3.8,[180,F],emotion='determined'),E('h','react',4.0,.6,emotion='fear')],
 ['h','cart','f']),
 S('city_street',5,'Hero jumps next to the cart, pulls it back before it reaches the fox; the fox jumps clear.','Cart stopped and fox saved',
 [A('h','hero',180),A('g','golem',370,face=-1),A('f','fox',555,face=-1)],
 [O('cart','cart',462),O('wall','barrier',590)],
 [E('h','jump',0,1.5,[421,F],emotion='determined',height=206),E('h','pull',1.65,2.0,[355,F],'cart','determined',material='metal'),E('g','walk',1.6,1.9,[160,F],emotion='fear'),E('f','jump',2.1,1.5,[510,F],emotion='joy',height=100),E('h','look',3.9,.8,target='f',emotion='joy')],
 ['h','cart','f']),
 S('city_street',4.8,'The scared guardian lunges. Hero blocks rather than attacking the fox and uses one controlled sword strike. Guardian staggers.','Guardians attack stopped',
 [A('h','hero',300),A('g','golem',473,face=-1),A('f','fox',555,face=-1)],
 [O('cart','cart',130),O('wall','barrier',590)],
 [E('g','attack',0,1.55,target='h',emotion='angry',power='punch',material='stone'),E('h','block',.35,1.2,target='g',emotion='determined'),E('h','walk',1.6,.4,[350,F],emotion='determined'),E('h','attack',2.05,1.5,target='g',emotion='determined',power='sword',material='metal',effect=[R('g','stunned')]),E('h','react',3.75,.85,emotion='surprise')],
 ['h','g','f']),
 S('city_street',5,'Hero notices the guardian is frightened, finds a dropped apple and gives it to the guardian rather than fighting again.','Hero chooses to help the guardian',
 [A('h','hero',350),A('g','golem',525,face=-1,emotion='fear'),A('f','fox',567,face=-1)],
 [O('apple','apple',375),O('cart','cart',120)],
 [E('g','react',0,2.2,emotion='sad'),E('h','pickup',.1,1.05,target='apple',emotion='thinking'),E('h','walk',1.25,1.2,[415,F],emotion='neutral'),E('h','give',2.5,1.6,target='apple',recipient='g',emotion='joy'),E('g','react',3.0,1.6,emotion='joy')],
 ['h','g','apple']),
 S('city_street',5.2,'Guardian lifts the jammed gate by working the lever, so Hero and fox can pass safely.','Guardian repays kindness by freeing the exit',
 [A('h','hero',415),A('g','golem',510,face=-1,emotion='joy'),A('f','fox',570,face=-1)],
 [O('gate','gate',580,state='closed'),O('lever','lever',480,state='off'),O('apple','apple',510,owner='g')],
 [E('g','press',0,1.45,target='lever',emotion='determined',effect=[R('gate','open')]),E('g','walk',1.5,1.25,[250,F],emotion='joy'),E('h','run',2.3,1.5,[548,F],emotion='joy'),E('f','jump',1.8,1.4,[552,F],emotion='joy',height=45),E('h','cheer',4,1,emotion='joy')],
 ['g','gate','h']),
 S('classic_neighborhood',5.2,'In safety the guardian and Hero share a snack with the fox. Fox steals the spare piece, a harmless surprise.','Kindness earns friendship and a comic payoff',
 [A('h','hero',190),A('g','golem',470,face=-1),A('f','fox',306,face=1)],
 [O('apple','apple',190,owner='h'),O('carrot','carrot',416),O('bench','bench',530)],
 [E('h','walk',0,.8,[245,F],emotion='joy'),E('h','give',.85,1.5,target='apple',recipient='f',emotion='joy'),E('g','pickup',.2,1.2,target='carrot',emotion='joy'),E('f','run',2.4,1.05,[353,F],emotion='joy'),E('g','react',2.4,.8,emotion='surprise'),E('h','cheer',3.5,1.5,emotion='joy')],
 ['h','f','g'],material='dirt')
]}
# Distinct silent humor in a block forest: the "monster" is hungry, not evil.
horror={'version':7,'title':'The Hungry Chest','story':'A birthday picnic chest seems alive in a block forest. Hero and Doraemon fear a monster, investigate, find a lonely hungry fox and share food. The fox cheekily steals the last samosa.','lesson':'Do not judge by appearances; share food and be kind.','silent':True,'music':'soft','scenes':[
 S('block_frontier',4.5,'A chest lid jumps open; Hero recoils. Doraemon arrives as the chest shakes.','A mysterious moving chest appears',
 [A('h','hero',186),A('d','doraemon',85),A('f','fox',438,face=-1,state='hidden')],
 [O('c','mimic',432,state='closed'),O('food','samosa',310)],
 [E('h','run',0,1.3,[288,F],emotion='determined'),E('h','react',1.4,2,emotion='fear'),E('d','run',.25,2.5,[185,F],emotion='surprise'),E('f','push',.8,2,[510,F],'c',emotion='fear',effect=[R('c','open')],material='wood')],
 ['h','c','d'],material='dirt'),
 S('block_frontier',4.5,'Chest slides away. Doraemon and Hero follow the sound; small crumbs hint that it is hungry.','Chest escapes and a food clue appears',
 [A('h','hero',288),A('d','doraemon',185),A('f','fox',510,state='hidden')],
 [O('c','mimic',504,state='open'),O('food','samosa',310)],
 [E('f','push',0,1.9,[552,F],'c',emotion='fear',material='wood'),E('h','run',0,1.85,[412,F],emotion='determined'),E('d','run',.2,1.9,[290,F],emotion='determined'),E('h','look',2.05,1.8,target='food',emotion='thinking')],
 ['h','c','food'],material='dirt'),
 S('block_frontier',4.7,'Hero safely opens the chest. The creature inside is just a scared fox.','The monster is actually a hungry fox',
 [A('h','hero',412),A('d','doraemon',290),A('f','fox',544,face=-1,state='hidden')],
 [O('c','chest',540,state='closed'),O('food','samosa',360)],
 [E('h','walk',0,1,[474,F],emotion='determined'),E('h','open',1.1,1.8,target='c',emotion='surprise',effect=[R('c','open'),R('f','visible')]),E('f','jump',2.0,1.7,[500,F],emotion='fear',height=65),E('d','react',2.65,1.8,emotion='surprise')],
 ['h','c','f'],material='dirt'),
 S('block_frontier',5,'Doraemon picks up food. Hero calms the fox, and Doraemon shares the snack.','Kindness replaces fear',
 [A('h','hero',474),A('d','doraemon',314),A('f','fox',500,face=-1)],
 [O('c','chest',540,state='open'),O('food','samosa',334)],
 [E('d','pickup',0,1.2,target='food',emotion='thinking'),E('d','walk',1.3,1.3,[438,F],emotion='joy'),E('d','give',2.75,1.7,target='food',recipient='f',emotion='joy'),E('h','look',.6,2,target='f',emotion='joy')],
 ['h','d','f'],material='dirt'),
 S('woodland',5.3,'In the forest picnic the fox walks away with the food; Hero and Doraemon laugh.','Funny friendship payoff',
 [A('h','hero',174),A('d','doraemon',309),A('f','fox',434)],
 [O('food','samosa',434,owner='f'),O('c','chest',530,state='open')],
 [E('f','run',0,3,[549,F],emotion='joy'),E('h','react',.2,1.3,emotion='surprise'),E('d','react',.4,1.5,emotion='surprise'),E('h','cheer',2,2.8,emotion='joy'),E('d','cheer',2.1,2.6,emotion='joy')],
 ['h','d','f'],material='dirt')
]}
for nm,pl in [('city-rescue',city),('hungry-chest',horror)]:
 p=validate(pl);Path(__file__).with_name(nm+'.json').write_text(json.dumps(p,indent=2,ensure_ascii=False));print(nm,sum(x['seconds'] for x in p['scenes']))
