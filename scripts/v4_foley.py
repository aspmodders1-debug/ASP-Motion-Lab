"""Mix previously recorded licensed sounds, no synthesis or music."""
import numpy as np, subprocess, wave, zipfile, math
from pathlib import Path
SR=48000
def mix(plan,output):
 bank=Path(__file__).resolve().parents[1]/'assets';n=round(plan['duration_seconds']*SR);m=np.zeros((n,2),np.float32);voice=np.zeros_like(m);duck=np.ones(n,np.float32);samples={}
 def decode(raw):
  return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-f','f32le','-ar',str(SR),'-ac','2','-'],input=raw),'<f4').reshape(-1,2).copy()
 with zipfile.ZipFile(bank/'v4-sfx.zip') as z:
  for filename in z.namelist():
   if filename.endswith('.ogg'):samples[Path(filename).stem]=decode(z.read(filename))
 for p in (bank/'sfx').glob('*.ogg'):
  if p.stem not in samples:samples[p.stem]=decode(p.read_bytes())
 samples['crystal']=samples['chime']
 def put(dest,a,idx):
  if idx<0:a=a[-idx:];idx=0
  q=min(len(a),n-idx)
  if q>0:dest[idx:idx+q]+=a[:q]
 # Environmental bed uses a real recording per location/stage, with gentle fades.
 for st in plan.get('scene_timing',[]):
  start,stop=st['start'],min(st['end'],plan['duration_seconds'])
  if start>=stop:continue
  a=samples[st['ambience']].copy()[:round((stop-start)*SR)]
  a*=10**(-34/20)/(np.sqrt(np.mean(a*a))+1e-8)
  f=min(round(.15*SR),len(a)//3)
  a[:f]*=np.linspace(0,1,f)[:,None];a[-f:]*=np.linspace(1,0,f)[:,None]
  put(m,a,round(start*SR))
 for c in plan['sound_cues']:
  t=c['time'];name=c['name']
  if t>=plan['duration_seconds']:continue
  if name not in samples:raise ValueError('Missing cue asset: '+name)
  a=samples[name].copy();v=name.startswith(('yay_','hmm_','gasp_','scream_'))
  level=c['gain'] if c.get('gain') is not None else -18
  a*=10**(level/20)/(np.max(abs(a))+1e-8);pan=max(-.85,min(.85,c.get('pan',0)))
  a*=np.array([math.sqrt(1-pan),math.sqrt(1+pan)],np.float32)
  st=round(t*SR);dest=voice if v else m;put(dest,a,st)
  for delay,g in ((.03,.10),(.075,.065),(.13,.035)):put(dest,a[:,::-1]*g,st+round(delay*SR))
  if v:
   left=max(0,st-round(.05*SR));right=min(n,st+len(a)+round(.12*SR));env=np.ones(right-left,np.float32)*.8
   nfade=min(len(env)//3,round(.05*SR));env[:nfade]=np.linspace(1,.8,nfade);env[-nfade:]=np.linspace(.8,1,nfade)
   duck[left:right]=np.minimum(duck[left:right],env)
 out=m*duck[:,None]+voice
 peak=float(np.max(abs(out)))
 if peak<.0001:raise RuntimeError('No audible Foley')
 out*=min(1.18,.79/peak)
 with wave.open(str(output),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((out*32767).astype('<i2').tobytes())
