"""Single entry point used by local tests and GitHub Custom Story V7 workflow.
Modes: supported native JSON, optional AI-assisted free text, or authored autos.
No silent fallback on custom input; user sees specific validation failure."""
import argparse,json,os,subprocess,sys,random
from pathlib import Path
from plan_v7 import validate
from score_v7 import score
from v7_foley import mix
HERE=Path(__file__).resolve().parent
def check(cmd):subprocess.run(cmd,check=True)
def run(plan,out,seed):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 plan=validate(plan);(out/'Director-Plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2))
 check([sys.executable,str(HERE/'render_v7.py'),str(out/'Director-Plan.json'),'--output',str(out/'Story-Preview.jpg'),'--manifest',str(out/'Story.json'),'--preview','--seed',str(seed)])
 check([sys.executable,str(HERE/'render_v7.py'),str(out/'Director-Plan.json'),'--output',str(out/'silent.mp4'),'--manifest',str(out/'Story.json'),'--seed',str(seed)])
 manifest=json.loads((out/'Story.json').read_text());music=None
 if plan['music']=='soft':
  music=out/'original-score.wav';score(plan,music)
 mixed=out/'mix.wav'
 report=mix(manifest['sound_cues'],manifest['duration_seconds'],mixed,out/'Sound-QA.json',music=music,strict=True)
 check(['ffmpeg','-v','error','-y','-i',str(out/'silent.mp4'),'-i',str(mixed),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out/'Story-Video.mp4')])
 q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out/'Story-Video.mp4')],text=True))
 v=next(s for s in q['streams'] if s['codec_type']=='video')
 assert (v['width'],v['height'],v['avg_frame_rate'])==(720,1280,'30/1')
 assert any(s['codec_type']=='audio' and s['codec_name']=='aac' for s in q['streams'])
 assert int(v['nb_frames'])==manifest['frames']
 assert abs(float(q['format']['duration'])-manifest['duration_seconds'])<.15
 check(['ffmpeg','-v','error','-i',str(out/'Story-Video.mp4'),'-f','null','-'])
 q['review_gate']={'technical_decode':'passed','human_review':'required before publishing','limitations':['Cannot infer audience retention or silent comprehension merely from meters.','Review actual motion, each character identity, audio timing and earphone comfort.','Custom story must use the supported action library and supplied cast/objects.']}
 (out/'QA.json').write_text(json.dumps(q,indent=2))
 for p in [out/'silent.mp4',mixed,music]:
  if p and p.exists():p.unlink()
 print('Created validated V7 video and QA. Human review remains required.')
 return manifest
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=['auto','story','plan'],required=True);p.add_argument('--story-file',type=Path);p.add_argument('--plan-file',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--seed',type=int,default=31);p.add_argument('--example',choices=['city-rescue','hungry-chest']);a=p.parse_args()
 if a.mode=='plan':
  if not a.plan_file:raise SystemExit('Supply a valid V7 JSON plan')
  plan=json.loads(a.plan_file.read_text())
 elif a.mode=='story':
  if not a.story_file:raise SystemExit('Enter a story')
  from director_v7 import make
  plan=make(a.story_file.read_text())
 else:
  paths=[HERE/'city-rescue.json',HERE/'hungry-chest.json'];path=HERE/(a.example+'.json') if a.example else paths[a.seed%len(paths)];plan=json.loads(path.read_text())
 run(plan,a.out,a.seed)
if __name__=='__main__':main()
