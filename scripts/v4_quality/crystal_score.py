"""Original, low register, sparse background score. Not samples or existing music."""
import argparse,numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
from original_score import add,SR
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
D=30;out=np.zeros((D*SR,2),np.float32)
for t,d,ns in [(0,4,[45,50,57]),(3.5,4,[43,50,55]),(7,5,[46,53,58]),(11.5,4,[48,55,60]),(15.1,4,[43,50,58]),(18.7,4,[45,52,55]),(22.3,4,[48,55,60]),(26,4,[53,57,62])]:
 for j,n in enumerate(ns):add(out,t,d,n,.017 if j==0 else .011,'pad',-.12 if j%2 else .12)
for t,n in [(3.2,49),(5.4,55),(8.8,50),(10.8,53),(13.3,57),(16.6,48),(21.4,50),(24.2,55),(26.8,57),(28.8,60)]:add(out,t,.45,n,.012,'pluck',.1)
out=sosfilt(butter(2,100,'highpass',fs=SR,output='sos'),out,axis=0);out=sosfilt(butter(4,1800,'lowpass',fs=SR,output='sos'),out,axis=0)
out*=np.interp(np.arange(len(out))/SR,[0,.25,1.1,4,10,14,15.5,19,24,26,29.5,30],[.05,.75,.3,.52,.35,.6,.2,.35,.72,.7,.33,0])[:,None]
out*=.11/max(np.max(np.abs(out)),1e-8);write(a.out,SR,np.asarray(out*32767,dtype=np.int16))
