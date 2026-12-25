"""Private pacing test: compress slow anticipation only; event timeline remains aligned.
No imported music or source-reference footage. Works on the original rendered V11.
"""
import json, subprocess, argparse
from pathlib import Path
# Start/end in the original and target frame count at 30fps. 38s -> 33.1s.
PARTS=[(0,4.1,123),(4.1,7.7,66),(7.7,9.1,42),(9.1,14.3,108),(14.3,18.4,123),(18.4,20.1,33),(20.1,30.5,312),(30.5,34.8,90),(34.8,38,96)]
DURATION=sum(p[2] for p in PARTS)/30
def scale_time(t):
 elapsed=0.
 for a,b,n in PARTS:
  if t<=b+1e-7:return elapsed+(t-a)/(b-a)*n/30
  elapsed+=n/30
 return DURATION
def map_plan(p):
 p=json.loads(json.dumps(p));p['duration_seconds']=DURATION;p['pacing_source_duration_seconds']=38;p['pacing_segments']=PARTS
 for key in ('sound_cues','music_envelope'):
  for row in p[key]:
   row['source_time']=row['time'];row['time']=round(scale_time(row['time']),4)
 for key in ('ambience','shots'):
  for row in p[key]:
   row['start']=round(scale_time(row['start']),4);row['end']=round(scale_time(row['end']),4)
 # Preserve significant foley contacts. Filter adjacent duplicate footfalls of same pan lane,
 # only if mapped below the mixer's 130ms repeat guard.
 out=[];seen={}
 for row in sorted(p['sound_cues'],key=lambda row:row['time']):
  lane=(row['name'],round(row.get('pan',0),1));limit=.13 if row['name'].startswith('step_') else .09
  if row['time']-seen.get(lane,-100)<limit:continue
  seen[lane]=row['time'];out.append(row)
 p['sound_cues']=out
 return p
def pace_video(src,dest):
 filters=[];labels=[]
 for i,(a,b,n) in enumerate(PARTS):
  fac=n/30/(b-a)
  filters.append(f'[0:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)*{fac:.12f},fps=30,tpad=stop_mode=clone:stop_duration=0.10,trim=end_frame={n},setpts=N/(30*TB)[v{i}]');labels.append(f'[v{i}]')
 filters.append(''.join(labels)+f'concat=n={len(labels)}:v=1:a=0[out]')
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],check=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--video',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output-plan',type=Path,required=True);a=p.parse_args()
 a.output_plan.write_text(json.dumps(map_plan(json.loads(a.plan.read_text())),indent=2));pace_video(a.source,a.video)
 print('paced duration',DURATION)
