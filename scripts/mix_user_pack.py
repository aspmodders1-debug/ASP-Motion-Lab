"""Action-based Foley editing from Abhiraj-provided recordings.
No new synthesized audio or music. Source files remain private.
"""
import argparse, json, subprocess, math, wave, hashlib, os, base64, zipfile
from pathlib import Path
import numpy as np
RATE=48000
# Each event gets matching source effect, volume, maximum duration and optional lead.
# Footsteps / character vocal reactions retain uploaded Minecraft source cuts.
# Map explicit authored actions only; no template-specific times and no fake vocals.
EVENTS={
 'tap':('new','click.wav',-13,.19), 'switch':('new','click.wav',-13,.19),
 'pressure_plate':('new','click.wav',-14,.19), 'click':('new','click.wav',-15,.19),
 'latch':('new','click.wav',-14,.19), 'gate':('new','gear.wav',-15,.61),
 'gear':('new','gear.wav',-16,.60), 'mechanism':('new','gear.wav',-17,.60),
 'metal':('new','low hit.wav',-19,.50), 'impact':('new','low hit.wav',-15,.72),
 'landing':('new','low hit.wav',-19,.42), 'wood':('new','click.wav',-22,.16),
 'door':('old','door',-16,.38), 'door_open':('old','door',-16,.38),
 'chest':('old','chest',-13,.53), 'box_open':('old','chest',-13,.53),
 'water':('old','splash',-15,.73), 'splash':('old','splash',-14,.73),
 'reward':('new','ding.wav',-17,1.03), 'unlock_success':('new','ding.wav',-18,.97),
 'pickup_gem':('new','low pluck.wav',-23,.38), 'whoosh':('new','swoosh.wav',-21,.39),
 'swoosh':('new','swoosh.wav',-21,.39), 'fast_motion':('new','swoosh.wav',-19,.39),
 'cinematic_motion':('new','whoosh cine.wav',-22,1.40),
 'electronic_failure':('new','glitch.wav',-19,.76), 'glitch':('new','glitch.wav',-19,.76),
 'glitch2':('new','glitch-2.wav',-20,.57),
 'power_on':('new','digital pulse .wav',-20,.58), 'scan':('new','digital sweep.wav',-22,1.28),
 'ui_texture':('new','digital texture.wav',-23,.23),
 'panel_tick':('new','digital tick.wav',-20,.60),
 'electronic_rise':('new','electronic riser.wav',-23,1.54),
 'mechanical_rise':('new','metalic riser.wav',-22,1.78),
 'mechanical_rise2':('new','metalic riser 2.wav',-22,1.72),
 'quiet_pulse':('new','soft pulse.wav',-23,.83),
 'tension_pulse':('new','low pulse.wav',-26,.83),
 'timer':('new','tiktik2.wav',-28,.75), 'timer_long':('new','tiktik.wav',-29,1.91),
 'counting':('new','counting.wav',-24,1.48),
 'typing':('new','typing sound.wav',-21,1.91),
 'camera_shutter':('new','camera shutter.wav',-18,.23),
 'camera_flash':('new','camera flash.wav',-21,1.70),
 'camera_capture':('new','camera & shutter combined.wav',-20,1.42),
 'notification':('new','massage.wav',-22,.9),
 'comic_pop':('new','woop.wav',-24,.34), 'comic_pop2':('new','woop 2.wav',-24,.35),
 'comic_roll':('new','traaaa.wav',-25,1.07),
 'cave_ambience':('old','cave',-31,2.0),
}
SILENT_PREFIXES=('gasp','hmm','scream','yay','cheer','laugh')
AMBIGUOUS_CUES={'catch','growth','idle','surprise','thought','reaction'}
CATEGORIES={
 'click.wav':'Switch / click','digital tick.wav':'Panel / switch','digital texture.wav':'Electronic interface','digital pulse .wav':'Power / pulse',
 'digital sweep.wav':'Transition / scan','gear.wav':'Machine / mechanism','glitch.wav':'Failure / glitch','glitch-2.wav':'Failure / glitch',
 'low hit.wav':'Impact','low pluck.wav':'Thought / small reaction','low pulse.wav':'Tension / pulse','soft pulse.wav':'Quiet activation',
 'ding.wav':'Success / discovery','woop.wav':'Pickup / reaction','woop 2.wav':'Reaction / pickup','swoosh.wav':'Quick motion','whoosh cine.wav':'Cinematic motion',
 'metalic riser.wav':'Mechanical anticipation','metalic riser 2.wav':'Mechanical anticipation','electronic riser.wav':'Electronic anticipation',
 'typing sound.wav':'Typing (only when shown)','tiktik.wav':'Tick / timing','tiktik2.wav':'Tick / timing','traaaa.wav':'Transition / roll',
 'counting.wav':'Counting / timer','camera shutter.wav':'Camera (only when shown)','camera flash.wav':'Camera (only when shown)','camera & shutter combined.wav':'Camera (only when shown)','massage.wav':'Notification / message (filename as supplied)',
}
OLD={'chest':(7.43,8.76),'eat':(3.62,5.40),'xp':(2.32,3.14),'door':(5.46,7.36),'fall':(8.82,9.57),'splash':(9.64,11.14),'cave':(24.39,27.86),'huh1':(27.92,28.73),'huh2':(28.80,29.70),'huh3':(29.76,30.53)}
for i,t in enumerate([20.72,21.08,21.47,21.87,22.27,22.68,23.02,23.42,23.82]):OLD['step'+str(i)]=(t,t+.30)
def decode(p):
 return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-ar',str(RATE),'-ac','2','-']),'<f4').reshape(-1,2).astype(np.float32)
def prep(a):
 pk=np.max(np.abs(a));ix=np.where(np.max(np.abs(a),axis=1)>max(pk*.018,1e-6))[0]
 if len(ix):a=a[max(0,ix[0]-int(.012*RATE)):min(len(a),ix[-1]+int(.12*RATE)+1)]
 return a
def run(plan,source_dir,old_source,out,report):
 src={p.name:prep(decode(p)) for p in source_dir.glob('*.wav')}
 for p in source_dir.glob('*.wav.ogg'):src[p.name[:-4]]=prep(decode(p))
 missing=set(CATEGORIES)-set(src)
 if missing:raise ValueError('Missing uploaded sound file: '+repr(missing))
 old_raw=decode(old_source);cuts=dict(OLD)
 cuts.update({'chest':(7.43,7.92),'door':(5.46,5.84),'splash':(9.72,10.42)})
 old={k:prep(old_raw[round(a*RATE):round(b*RATE)].copy()) for k,(a,b) in cuts.items()}
 n=round(plan['duration_seconds']*RATE);m=np.zeros((n,2),np.float32);notes=[];skipped=[]
 last={};step_idx={}
 def add(t,name,a,db,pan=0,limit=None,origin='new uploaded WAV',event=''):
  if not 0<=t<n/RATE:return False
  a=a.copy()
  if limit is not None:a=a[:round(limit*RATE)]
  if not len(a):return False
  peak=float(np.max(abs(a)))
  if peak<1e-6:return False
  a*=min(10**(12/20),10**(db/20)/(peak+1e-8))
  z=min(round(.002*RATE),len(a)//5);q=min(round(.048*RATE),len(a)//4)
  if z:a[:z]*=np.linspace(0,1,z)[:,None]
  if q:a[-q:]*=np.linspace(1,0,q)[:,None]
  pan=max(-.65,min(.65,float(pan)))
  a*=np.array([math.sqrt((1-pan)/(1+abs(pan))),math.sqrt((1+pan)/(1+abs(pan)))],np.float32)
  st=round(t*RATE);length=min(len(a),n-st)
  if length<=0:return False
  m[st:st+length]+=a[:length]
  measured=float(20*np.log10(max(1e-9,np.max(abs(a[:length])))))
  notes.append({'time':round(t,3),'event':event,'file':name,'origin':origin,'gain_db':db,'measured_peak_db':round(measured,2),'duration':round(length/RATE,3)})
  return True
 for cue in sorted(plan.get('sound_cues',[]),key=lambda x:float(x['time'])):
  t=float(cue['time']);k=str(cue['name']).lower();pan=float(cue.get('pan',0))
  if not np.isfinite(t) or not 0<=t<n/RATE:
   skipped.append({'time':t,'event':k,'reason':'out of timeline'});continue
  lane=round(pan,1)
  if k.startswith(SILENT_PREFIXES) or k in AMBIGUOUS_CUES:
   skipped.append({'time':t,'event':k,'reason':'gesture/ambiguous action; silence preferable to artificial voice or random electronic effect'});continue
  is_step=k.startswith('stone') or k in ('step','footstep','footsteps')
  if is_step:
   idx=step_idx.get(lane,0);step_idx[lane]=idx+1
   spec=('old','step'+str(idx%9),-20,.27)
  else:spec=EVENTS.get(k)
  if spec is None:
   skipped.append({'time':t,'event':k,'reason':'no matching licensed/provided effect'});continue
  bank,name,cap,limit=spec
  dedup_key=('step' if is_step else name,lane)
  minimum=.105 if is_step else .14
  if t-last.get(dedup_key,-100)<minimum:
   skipped.append({'time':t,'event':k,'reason':'duplicate transient at the same location'});continue
  db=min(cap,float(cue.get('gain',cap)))
  if is_step:db-=((idx%3)-1)*.65
  if add(t,name,(src if bank=='new' else old)[name],db,pan,limit,'new uploaded WAV' if bank=='new' else 'uploaded Minecraft SFX sample',k):last[dedup_key]=t
 pk=float(np.max(abs(m))) if n else 0
 if pk>10**(-3/20):m*=10**(-3/20)/pk
 out_file=out if hasattr(out,'write') else str(out)
 with wave.open(out_file,'wb') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes((m*32767).clip(-32768,32767).astype('<i2').tobytes())
 peak_db=round(float(20*np.log10(max(1e-9,np.max(abs(m))))),2) if n else -180.0
 payload={'duration':plan['duration_seconds'],'audio_sources':'Only user-provided recordings; no music or synthesized additions.','source_catalog':CATEGORIES,'cues':notes,'skipped_cues':skipped,'peak_db':peak_db,'natural_cheer':'No verified natural nonverbal cheer available; gesture remains silent; explicit reward has a distinct object sound.'}
 report.write_text(json.dumps(payload,indent=2))
 print('29 sources,',len(notes),'matched cues,',len(skipped),'deliberately silent; peak',peak_db,'dBFS')
 return payload
def from_private_pack(plan,output,report,workdir,private_pack):
 """Read the user's authorized private repository ZIP in the ephemeral render job."""
 workdir=Path(workdir);workdir.mkdir(parents=True,exist_ok=True)
 private_pack=Path(private_pack)
 with zipfile.ZipFile(private_pack) as z:
  expected={'source/'+name+'.ogg' for name in CATEGORIES}|{'user-source.ogg'}
  if set(z.namelist())!=expected:raise RuntimeError('Invalid private sound pack contents')
  if sum(i.file_size for i in z.infolist())>100_000_000:raise RuntimeError('Private sound pack too large')
  z.extractall(workdir)
 run(plan,workdir/'source',workdir/'user-source.ogg',output,report)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True,type=Path);p.add_argument('--sources',required=True,type=Path);p.add_argument('--old-source',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--report',required=True,type=Path);a=p.parse_args();run(json.loads(a.plan.read_text()),a.sources,a.old_source,a.output,a.report)
