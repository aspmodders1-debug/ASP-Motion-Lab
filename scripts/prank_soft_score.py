"""Original locally composed horror-comedy score, quiet and unobtrusive.
No music samples or existing melodies. Suspense in first half; playful harmonic
turn at reveal, brief interruption for comic crash, warm relief at ending.
"""
import sys,math,argparse
from pathlib import Path
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'v3-production'))
try:
 from original_score import add,SR
except ImportError:
 from original_score_v3 import add,SR
D=36.
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 out=np.zeros((round(D*SR),2),dtype=np.float32)
 # Quiet suspended minor voicings, then brighter playful chords. Original note choices.
 chords=[(0,3.4,[45,52,55,60],.017),(2.7,3.6,[46,53,57,62],.015),(5.8,3.2,[43,50,53,58],.014),(8.3,3.4,[44,51,55,59],.013),(11.1,2.1,[48,53,57,62],.012),
 (12.6,3.8,[53,57,60,64],.019),(15.8,3.8,[50,55,59,62],.017),(19.0,3.1,[48,55,60,64],.018),(22.4,2.5,[45,53,57,61],.012),(24.5,3.6,[50,55,58,62],.016),(28.0,4.7,[53,57,62,65],.019)]
 for start,d,notes,amp in chords:
  for j,n in enumerate(notes):add(out,start,d,n,amp*(1 if j<2 else .65),'pad',[-.24,.26,-.3,.3][j])
 # Suspense whispers via low sparse plucks, no horror scream/fake vocal.
 for t in [.15,1.05,2.1,3.36,4.68,5.35,6.72,8.13,9.75,10.78]:
  add(out,t,.28,40+(int(t*3)%4),.014,'pluck',0)
 for at,mid,amp in [(.45,70,.022),(1.65,63,.020),(3.05,67,.017),(4.35,72,.018),(6.2,64,.016),(7.7,69,.014),(9.22,62,.014),(10.68,65,.014)]:
  add(out,at,.72,mid-12,amp*.30,'pad',(-1 if int(at)%2==0 else 1)*.2)
 # Playful original plucked bass/staccato foil following the reveal, with no
 # continuous loud drums. Distinct comic timing near the fall.
 notes=[(12.7,72),(13.04,76),(13.43,69),(14.18,74),(14.62,67),(15.2,71),(16.22,77),(16.64,74),(17.3,69),(18.32,72),(18.72,75),(19.15,71),(19.56,67),(20.04,74),(20.48,70),(20.91,77),(21.42,71),(21.86,66),(23.40,65),(24.12,70),(24.91,73),(26.14,69),(27.16,76),(28.75,72),(29.16,77),(29.78,74),(30.43,69),(31.25,76),(32.1,72)]
 for j,(at,n) in enumerate(notes):add(out,at,.6,n-12,.018*(1 if j%3==0 else .72),'pluck',(-1 if j%2 else 1)*.23)
 for t in np.arange(12.9,21.8,.80):add(out,float(t),.32,48+(int(t)%3==0)*2,.013,'pluck',-.14)
 for t in np.arange(28.4,32.5,.76):add(out,float(t),.33,53,.012,'pluck',.1)
 # Gentle cinematic room tail and EQ, no harsh hi-frequency or rumble.
 dry=out.copy()
 for delay,gain in [(0.043,.13),(.086,.075),(.173,.045),(.239,.025)]:
  k=round(delay*SR);out[k:]+=dry[:-k,::-1]*gain
 out=sosfilt(butter(2,86,btype='highpass',fs=SR,output='sos'),out,axis=0)
 out=sosfilt(butter(4,1900,btype='lowpass',fs=SR,output='sos'),out,axis=0)
 tt=np.arange(len(out))/SR;out*=np.interp(tt,[0,.35,4,6.5,9,11.4,12.7,15.5,18.2,21.8,22.4,23.4,26.7,28.2,30.9,32.5,33,36],[.1,.52,.65,.35,.31,.20,.68,.56,.55,.60,.08,.27,.35,.62,.54,.22,0,0])[:,None]
 out*=.12/max(np.max(np.abs(out)),1e-8);write(a.output,SR,np.int16(np.clip(out,-.98,.98)*32767))
 print('original horror-comedy music stem',D,'seconds',round(20*np.log10(np.sqrt(np.mean(out**2))),2),'dBFS RMS')
if __name__=='__main__':main()
