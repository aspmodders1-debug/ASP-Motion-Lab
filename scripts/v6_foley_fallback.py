"""Conservative use of the bundled recorded Foley, never substitute random voices.
Used on public GitHub when the private user bank is not connected."""
import copy
from v4_foley import mix as mix_recordings
MAPPING={
 'tap':'tap','switch':'tap','pressure_plate':'tap','click':'tap','latch':'latch',
 'gate':'gate','gear':'gear','mechanism':'gear','metal':'metal','impact':'thunk',
 'landing':'landing','wood':'wood','door':'gate','door_open':'gate','chest':'latch',
 'box_open':'latch','water':'water','splash':'water','reward':'chime','unlock_success':'chime',
 'pickup_gem':'tap','whoosh':'whoosh','swoosh':'whoosh','fast_motion':'whoosh',
 'cinematic_motion':'whoosh','electronic_failure':None,'glitch':None,'glitch2':None,
 'power_on':'robot','scan':None,'ui_texture':None,'panel_tick':'tap',
 'electronic_rise':None,'mechanical_rise':'gear','mechanical_rise2':'gear',
 'quiet_pulse':None,'tension_pulse':None,'timer':None,'timer_long':None,'counting':None,
 'typing':None,'camera_shutter':None,'camera_flash':None,'camera_capture':None,
 'notification':None,'comic_pop':'pop','comic_pop2':'pop','comic_roll':None,
 'cave_ambience':'room','door_close':'gate','jump':'jump','chain':'chain','wheel':'wheel',
 'buzz':'buzz','rung':'rung','step1':'step1','step2':'step2','step3':'step3',
}
SILENT=('gasp','hmm','scream','yay','cheer','laugh')
def fallback_plan(plan):
 q=copy.deepcopy(plan);cues=[]
 for c in q.get('sound_cues',[]):
  k=c['name'];name=k if k.startswith('stone') else MAPPING.get(k)
  if k.startswith(SILENT) or not name:continue
  cc=dict(c,name=name)
  # Preserve intentional gain. Never add unrelated effects or voice clips.
  cues.append(cc)
 q['sound_cues']=cues
 return q
def mix(plan,output):return mix_recordings(fallback_plan(plan),output)
