"""Scene-level signature action adapter. Source-only, no private audio/assets.
Use from a story director: animate the character's rig then pass its world
anchors and the visible target to the event. The effect remains attached to
the same hand/cheek/weapon throughout anticipation, contact and recovery.
"""
from dataclasses import dataclass
import math
from ability_trials import TRIALS, LENGTH, IMPACT, effect, positioned
@dataclass(frozen=True)
class SignatureEvent:
 actor:str
 start:float
 contact:float
 end:float
 target:tuple
 def __post_init__(self):
  if self.actor not in TRIALS:raise ValueError('unknown character')
  if not self.start<self.contact<self.end:raise ValueError('timeline must contain anticipation, contact, recovery')
  if len(self.target)!=2 or not all(math.isfinite(v) for v in self.target):raise ValueError('visible world-space target required')
 @property
 def kind(self):return TRIALS[self.actor][1]
 def phase(self,t):
  if t<self.start:return 0.
  if t<self.contact:return 1.63+(2.40-1.63)*(t-self.start)/(self.contact-self.start)
  if t<=self.end:return 2.40+(3.26-2.40)*(t-self.contact)/(self.end-self.contact)
  return 4.8
 def draw(self,d,anchors,t,spin_tip=None):
  if not self.start<=t<=self.end:return {'active':False,'contact':False}
  p=self.phase(t);tip=effect(d,self.actor,anchors['hand'],anchors['head'],self.target,p)
  if self.kind=='foot':tip=anchors['near_foot']
  if self.kind=='spin':
   # A real scene must supply its visible leading edge (no arbitrary teleport).
   if spin_tip is None:raise ValueError('spin trial must provide leading edge')
   tip=spin_tip
  if self.kind=='hand':tip=anchors['hand']
  return {'active':True,'contact':t>=self.contact,'tip':tip,'target_error_world_px':math.dist(tip,self.target)}
 def foley(self):
  # These event types map ONLY to semantically justified catalog recordings.
  # Story director chooses a matching physical contact material, not a generic hit.
  # No music, no fake human cheer and no automatic sound on pose labels.
  relative={'electric':[(-.3,'electric_spark',-3),(0,'switch_real',-4)],
            'beam':[(-.3,'power_on',-5)],'sphere':[(-.3,'power_on',-5)],
            'watch':[(-.3,'power_on',-5),(0.05,'gate',-8)],
            'spin':[(-.4,'cinematic_whoosh',-8)],'sword':[(-.3,'sword_swing',-6)]}
  return [{'time':round(self.contact+off,3),'name':n,'gain':g,'pan':0} for off,n,g in relative.get(self.kind,[]) if self.contact+off>=self.start]
