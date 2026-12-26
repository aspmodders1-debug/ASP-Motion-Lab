"""Original unobtrusive instrumental bed, no samples, recognizable music or AI provider.
Created directly for this established programmatic video workflow. No music if plan says none."""
import wave,math
from pathlib import Path
import numpy as np
RATE=48000
def score(plan,out):
 dur=sum(round(s['seconds']*30)/30 for s in plan['scenes']);n=round(dur*RATE);buf=np.zeros((n,2),np.float32)
 chords=((43,50,55),(46,53,58),(48,55,60),(45,52,57),(50,55,62),(48,53,60))
 # sparse low-register pads and muted pulses; action mix may duck further.
 at=0.
 for i,sc in enumerate(plan['scenes']):
  d=sc['seconds'];start=round(at*RATE);count=min(n-start,round((d+.2)*RATE));t=np.arange(count)/RATE
  if count<=0:continue
  env=np.minimum(t/max(.16,min(.55,d/4)),1)*np.clip((d+.2-t)/.65,0,1)
  intensity=.64 if any(e['emotion']=='fear' or e['verb']=='attack' for e in sc['actions']) else .88
  for j,m in enumerate(chords[i%len(chords)]):
   f=440*2**((m-69)/12);p=2*np.pi*f*t
   # All harmonics stay below 1.8k, soft envelope, no piercing bells or transient drums.
   s=(np.sin(p+.18*np.sin(2*np.pi*.31*t))+.16*np.sin(p*2.003)+.035*np.sin(p*3))*env*intensity*.017
   pan=(-.10 if j%2==0 else .10);buf[start:start+count,0]+=s*math.sqrt(.5-pan);buf[start:start+count,1]+=s*math.sqrt(.5+pan)
  at+=d
 peak=np.max(abs(buf))
 if peak>0:buf*=.10/peak
 with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(np.rint(buf*32767).clip(-32768,32767).astype('<i2').tobytes())
