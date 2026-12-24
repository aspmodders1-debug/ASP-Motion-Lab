"""Action-based Foley editing from Abhiraj-provided recordings.
No new synthesized audio or music. Source files remain private.
"""
import argparse, json, subprocess, math, wave, hashlib, os, base64, zipfile
from pathlib import Path
import numpy as np
RATE=48000
# Each event gets matching source effect, volume, maximum duration and optional lead.
# Footsteps / character vocal reactions retain uploaded Minecraft source cuts.
MAP={
 'tap': [('click.wav',-12,.35,0),('digital tick.wav',-20,.50,0)],
 'latch':[('click.wav',-13,.3,0),('gear.wav',-21,.45,0)],
 'gate':[('gear.wav',-14,.65,0),('metalic riser.wav',-23,1.00,-.30),('low hit.wav',-21,.60,.38)],
 'gear':[('gear.wav',-16,.60,0),('digital texture.wav',-23,.25,.10)],
 'metal':[('low hit.wav',-17,.55,0),('glitch-2.wav',-22,.45,.06)],
 'catch':[('woop.wav',-18,.45,0)],
 'landing':[('low hit.wav',-17,.6,0)],
 'growth':[('soft pulse.wav',-22,.9,0),('ding.wav',-18,.65,.23)],
 'wood':[('click.wav',-19,.18,0)],
 'water':[],
}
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
 old=decode(old_source);old={k:old[round(a*RATE):round(b*RATE)].copy() for k,(a,b) in OLD.items()}
 n=round(plan['duration_seconds']*RATE);m=np.zeros((n,2),np.float32);notes=[]
 def add(t,name,a,db,pan=0,limit=None,origin='new uploaded WAV'):
  t=max(0,t);a=a.copy()
  if limit:a=a[:round(limit*RATE)]
  if not len(a):return
  a*=10**(db/20)/(np.max(abs(a))+1e-8)
  z=min(round(.009*RATE),len(a)//3);q=min(round(.065*RATE),len(a)//3)
  if z:a[:z]*=np.linspace(0,1,z)[:,None]
  if q:a[-q:]*=np.linspace(1,0,q)[:,None]
  a*=np.array([math.sqrt(1-pan),math.sqrt(1+pan)],np.float32)
  st=round(t*RATE);length=min(len(a),n-st)
  if length>0:m[st:st+length]+=a[:length];notes.append({'time':round(t,3),'file':name,'origin':origin,'gain_db':db,'duration':round(length/RATE,3)})
 def new(t,name,db,maxlen=None,pan=0):add(t,name,src[name],db,pan,maxlen)
 def prior(t,name,db,maxlen=None,pan=0):add(t,name,old[name],db,pan,maxlen,'uploaded Minecraft SFX sample')
 # Low-level real cave sample only in a cave; deliberate silence elsewhere.
 if any(x.get('ambience')=='room' for x in plan.get('scene_timing',[])):
  for t in range(1,int(plan['duration_seconds'])-2,9):prior(t,'cave',-30,3)
 step=0
 for cue in plan['sound_cues']:
  t,k,pan=cue['time'],cue['name'],cue.get('pan',0)
  if k.startswith('stone'):
   prior(t,'step'+str(step%9),-20,.30,pan);step+=1
  elif k.startswith(('gasp','hmm','scream')):
   prior(t,'huh'+str((step%3)+1),-14,.7,pan)
   if k.startswith('hmm'):new(t+.19,'low pluck.wav',-25,.28,pan)
  elif k.startswith('yay'):
   new(t,'woop 2.wav',-18,.46,pan);new(t+.38,'ding.wav',-21,.75,pan)
  elif k=='water':prior(t,'splash',-15,.85,pan)
  elif k in MAP:
   for sample,db,dur,lead in MAP[k]:new(t+lead,sample,db,dur,pan)
  else:
   # No irrelevant substitute or randomly-seeded artificial effect.
   continue
 # Authored special effects tied to plot events only.
 if plan['template']==2:
  new(5.2,'digital pulse .wav',-19,.4,-.2)
  new(6.0,'glitch.wav',-17,.65,.1)
  new(16.6,'digital tick.wav',-19,.5,.2)
  new(18.05,'glitch-2.wav',-19,.45,.1)
  new(22.7,'electronic riser.wav',-23,.65,0)
  new(23.95,'ding.wav',-13,.92,0)
  new(27.0,'swoosh.wav',-17,.35,.1)
  prior(31.2,'chest',-12,1.0,.2)
  new(31.8,'digital sweep.wav',-22,.7,.2)
 elif plan['template']==1:
  prior(2.5,'chest',-12,1.0)
  new(10.8,'low pluck.wav',-20,.45)
  new(26.6,'soft pulse.wav',-18,.8)
  new(30.5,'ding.wav',-14,.9)
 elif plan['template']==0:
  new(6.6,'digital pulse .wav',-21,.45)
  new(18.6,'glitch.wav',-17,.7)
  new(23,'metalic riser 2.wav',-23,1.1)
  new(26,'ding.wav',-14,.9)
  prior(30.5,'chest',-12,1)
 pk=float(np.max(abs(m)));m*=min(1,10**(-2/20)/(pk+1e-8))
 with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes((m*32767).clip(-32768,32767).astype('<i2').tobytes())
 report.write_text(json.dumps({'duration':plan['duration_seconds'],'audio_sources':'Only two sets of user-provided recordings; no music or synthesized additions.','source_catalog':CATEGORIES,'cues':sorted(notes,key=lambda v:v['time']),'peak_db':round(float(20*np.log10(np.max(abs(m)))),2)},indent=2))
 print('29 sources,',len(notes),'timed cues,',len(set(x['file'] for x in notes if x['origin']=='new uploaded WAV')),'distinct new effects used, peak',round(float(20*np.log10(np.max(abs(m)))),2),'dB')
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
