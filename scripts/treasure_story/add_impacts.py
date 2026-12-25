import json,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent;BASE=ROOT.parent/'v3-audio-quality';BANK=ROOT/'bank'
c=json.loads((BANK/'catalog.json').read_text());src=json.loads((ROOT/'impact-sources.json').read_text())
for name,origin,a,b,anchor,dr,pk,group in [('step_wood','step_wood_series',.90,1.11,.039,-31,-18,'footstep'),('stone_hit','stone_hit_src',1.35,1.78,.046,-27,-14,'object'),('air_burst','air_burst_src',0,.76,.03,-27,-14,'object'),('low_hit','low_hit_src',1.72,2.12,.047,-27,-14,'object')]:
 s=src[origin];assert s['license']=='CC0-1.0';dest=BANK/(name+'.wav')
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(a),'-i',str(BASE/'sources'/(origin+'.mp3')),'-t',str(b-a),'-ar','48000','-ac','2',str(dest)],check=True)
 c[name]={'file':dest.name,'source':s,'source_trim':[a,b],'anchor_sec':anchor,'default_rms_db':dr,'max_peak_db':pk,'group':group,'hp_hz':100,'lp_hz':5600,'loop':False,'note':'Practical source recording: '+s['title_description'],'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()}
(BANK/'catalog.json').write_text(json.dumps(c,indent=2));print(len(c))
