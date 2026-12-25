"""Original cue for a 38-second forest mystery, procedural instrumental only.
No samples, external tracks, artist imitation or protected melodies.
Designed for quiet dialogue-free SFX mix; exported as separate 48 kHz stereo stem.
"""
import math, argparse
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
SR=48000
D=38
rng=np.random.default_rng(710028)
def f(m):return 440*2**((m-69)/12)
def env(t,d,a=.015,r=.20):
 return np.clip(t/a,0,1)*np.clip((d-t)/r,0,1)
def add(out,at,d,mid,amp,kind='pad',pan=0):
 n=round(d*SR);t=np.arange(n)/SR;freq=f(mid)
 theta=2*np.pi*freq*t
 if kind=='pad':
  # Low warm bowed texture, slow evolving partials rather than bass rumble.
  s=(.58*np.sin(theta+0.52*np.sin(2*np.pi*.29*t))+.23*np.sin(theta*2.002+.3*np.sin(2*np.pi*.17*t))+.11*np.sin(theta*3)+.055*np.sin(theta*4.01))
  s*=env(t,d,min(.65,d/3),min(1.1,d/3))*(.84+.16*np.sin(2*np.pi*.39*t+mid))
 elif kind=='bell':
  s=(np.sin(theta)+.22*np.sin(theta*2.01)+.09*np.sin(theta*3.98)) * np.exp(-3.2*t) * env(t,d,.007,.23)
 elif kind=='pluck':
  s=(.73*np.sin(theta)+.20*np.sin(2*theta)+.10*np.sin(3*theta)+.04*np.sin(4*theta))*np.exp(-5.6*t)*env(t,d,.008,.12)
 else:
  s=(np.sin(theta)+.13*np.sin(2.1*theta))*np.exp(-9*t)*env(t,d,.007,.10)
 gain=np.array([math.sqrt((1-pan)/2), math.sqrt((1+pan)/2)])
 i=round(at*SR);j=min(len(out),i+n)
 if j>i:out[i:j]+=s[:j-i,None]*amp*gain
def create(path,paced=False):
 if paced:
  from pacing_v12 import scale_time as tm,DURATION
 else:tm=lambda x:x;DURATION=D
 out=np.zeros((round(DURATION*SR),2),dtype=np.float32)
 # separate harmonic movements follow visual causality: travel, stop, unease, reveal, relief.
 chords=[(0,5,[50,57,60,65],.022),(4,5,[46,53,57,60],.019),(8,5,[47,53,58,62],.019),(12,5,[45,52,55,59],.018),(16,5,[46,50,56,61],.022),(20,5,[45,52,58,62],.021),(24,5,[50,57,60,64],.014),(28,5,[53,57,60,65],.020),(32,5,[55,62,65,69],.018),(35,3,[53,60,65,69],.019)]
 for start,d,notes,amp in chords:
  for i,n in enumerate(notes):add(out,tm(start),tm(start+d)-tm(start),n,amp*(1 if i<2 else .67),'pad',[-.18,.2,-.4,.4][i])
 # Quiet, original angular two/three-note gestures, intentionally spaced away from impacts.
 for at,mid,amp in [(1.25,74,.031),(2.02,69,.018),(3.2,77,.023),(6.2,72,.017),(7.8,68,.022),(10.9,65,.018),(12.8,70,.018),(15.3,67,.023),(17.0,73,.025),(19.1,66,.021),(21.45,71,.022),(23.2,65,.016),(27.3,72,.025),(28.05,76,.025),(29.4,74,.022),(31.1,79,.025),(32.4,77,.020),(34.4,72,.021),(36.1,77,.020)]:
  add(out,tm(at),min(1.1,DURATION-tm(at)),mid,amp,'bell',(-1 if int(at)%2==0 else 1)*.18)
 # Gentle pulses, not overpowering or sub-heavy.
 for at in np.arange(.35,6.5,.80):add(out,tm(float(at)),.42,45,.018,'pluck',0)
 for at in np.arange(13.2,23.5,.88):add(out,tm(float(at)),.35,48+(int(at)%3==0)*2,.014,'pluck',-.08)
 for at in np.arange(30.2,37.7,.76):add(out,tm(float(at)),.45,53,.012,'pluck',.08)
 # Natural roomy tail. High-pass and warm low-pass.
 dry=out.copy()
 for delay,gain in [(0.041,.14),(0.078,.11),(0.115,.08),(0.181,.055),(0.257,.03)]:
  k=round(delay*SR);out[k:]+=dry[:-k,::-1]*gain
 out=sosfilt(butter(2,82,btype='highpass',fs=SR,output='sos'),out,axis=0)
 out=sosfilt(butter(2,3900,btype='lowpass',fs=SR,output='sos'),out,axis=0)
 # External mixer controls exact foley ducking; stem itself has scene-appropriate dynamics.
 tt=np.arange(len(out))/SR
 shape=np.interp(tt,[tm(z) for z in [0,.35,4,6,9,13,17,21,23,24,27,31,35,37,38]],[0,.72,.77,.32,.45,.40,.68,.65,.20,.16,.58,.72,.62,.4,0])
 out*=shape[:,None]
 peak=max(np.abs(out).max(),1e-8)
 out*=.31/peak
 write(path,SR,np.int16(np.clip(out,-.98,.98)*32767))
 print('original score stem',path,'duration',DURATION,'peak',round(20*np.log10(np.max(np.abs(out))),2),'rms',round(20*np.log10(np.sqrt(np.mean(out**2))),2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--paced',action='store_true');a=p.parse_args();create(a.output,a.paced)
