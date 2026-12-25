"""Original quiet, warm low-register score, created for this story."""
import argparse,numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
from original_score import add,SR
D=54
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();out=np.zeros((D*SR,2),np.float32)
# Original low-register harmony, no sharp bells, imitation or external music.
chords=[(0,5,[45,52,55,60]),(4.5,4,[43,50,53,58]),(8.2,4,[46,53,57,62]),(12,5.2,[48,55,58,63]),(16.5,4,[43,50,55,58]),(20.3,4,[48,55,60,63]),(24,4,[46,53,58,62]),(27.6,4,[43,50,55,58]),(31,4,[44,51,55,60]),(34.8,4,[43,50,54,58]),(38.2,4.4,[48,53,57,60]),(42.3,4,[46,53,57,62]),(46,4,[53,57,60,65]),(49.7,4.3,[48,55,60,64])]
for at,d,ns in chords:
 for j,n in enumerate(ns):add(out,at,d,n,.013 if j<2 else .009,'pad',(-.12 if j%2==0 else .12))
for t,n in [(1.8,51),(3.7,53),(5.2,55),(9.8,48),(13.4,53),(15.4,55),(22.85,58),(25.8,51),(28.8,50),(34.7,46),(39.2,55),(42.2,53),(45.2,57),(47.7,60),(51.3,55),(52.4,58)]:
 add(out,t,.72,n,.012,'pluck',.08)
out=sosfilt(butter(2,100,'highpass',fs=SR,output='sos'),out,axis=0)
out=sosfilt(butter(4,1800,'lowpass',fs=SR,output='sos'),out,axis=0)
tt=np.arange(len(out))/SR;out*=np.interp(tt,[0,.25,1.3,2.9,4.2,8,10,16,18.2,22,24,27,31,35,38,42,44.5,46,49,51.3,53.6,54],[.1,.7,.28,.38,.6,.48,.23,.55,.22,.55,.55,.36,.22,.18,.5,.38,.26,.66,.3,.6,.35,0])[:,None]
out*=.12/max(np.max(np.abs(out)),1e-8);write(a.output,SR,np.asarray(out*32767,dtype=np.int16))
