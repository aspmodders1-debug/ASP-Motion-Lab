"""Add explicitly licensed human reaction recordings without voice cloning."""
import json,hashlib,subprocess,shutil
from pathlib import Path
import numpy as np
from scipy.io.wavfile import read,write
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent/'v3-audio-quality'
BANK=ROOT/'bank'
shutil.copytree(BASE/'bank',BANK,dirs_exist_ok=True)
c=json.loads((BANK/'catalog.json').read_text());src=json.loads((ROOT/'voice-sources.json').read_text())
# Tight trims of actual spoken reactions, no artificial pitch or tempo changes.
for name,origin,a,b in [('fear_a','reaction_fear',1.43,1.92),('fear_b','reaction_fear',9.08,9.65),('surprise','reaction_gasp',0,.417),('wow','reaction_wow',0,.40),('yay','reaction_yay',0,.76),('yeah','reaction_yeah',.065,.68),('group_cheer','reaction_group',.05,1.8)]:
 s=src[origin]
 if s.get('license')!='CC0-1.0':raise ValueError('not verified')
 dest=BANK/(name+'.wav')
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(a),'-i',str(BASE/'sources'/(origin+'.mp3')),'-t',str(b-a),'-af','highpass=f=105,lowpass=f=5500','-ar','48000','-ac','2',str(dest)],check=True)
 r,x=read(dest);assert len(x)>4000 and np.max(np.abs(x.astype(float)))>100
 c[name]={'file':dest.name,'source':s,'source_trim':[a,b],'anchor_sec':.02,'default_rms_db':-26 if name!='group_cheer' else -29,'max_peak_db':-14,'group':'vocal','hp_hz':110,'lp_hz':5500,'loop':False,'note':'Human recorded '+name+'; use only at visible corresponding reaction; no clone or artificial vocal','sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
(BANK/'catalog.json').write_text(json.dumps(c,indent=2));print(len(c),'verified recordings in private working bank')
