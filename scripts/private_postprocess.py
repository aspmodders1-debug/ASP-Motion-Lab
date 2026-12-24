"""Replace the soundtrack of an authorized ASP-Motion-Lab artifact with private user Foley.
No external audio sources, synthesis, or publishing. Raw pack stays local."""
from pathlib import Path
import argparse,json,zipfile,subprocess,tempfile,shutil
from mix_user_pack import from_private_pack
def main():
 p=argparse.ArgumentParser();p.add_argument('--artifact',type=Path,required=True);p.add_argument('--pack',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 a.output.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory() as d:
  d=Path(d)
  with zipfile.ZipFile(a.artifact) as z:
   plans=[i for i in z.infolist() if Path(i.filename).name=='Story.json' and i.file_size<2_000_000]
   videos=[i for i in z.infolist() if i.filename.lower().endswith('.mp4') and 0<i.file_size<80_000_000]
   if len(plans)!=1 or len(videos)!=1:raise ValueError('Expected one video and one Story.json in artifact')
   plan=json.loads(z.read(plans[0]))
   if not 30<=plan['duration_seconds']<=50 or not plan.get('sound_cues'):raise ValueError('Plan duration or Foley cue list invalid')
   video=d/'input.mp4'
   with z.open(videos[0]) as src,video.open('wb') as dst:shutil.copyfileobj(src,dst)
  wav=d/'private.wav';from_private_pack(plan,wav,a.report,d/'source',a.pack)
  # Re-encode mobile-friendly file using original visual track and replacement audio only.
  subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-i',str(wav),'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','veryfast','-b:v','810k','-maxrate','1050k','-bufsize','1800k','-c:a','aac','-b:a','112k','-movflags','+faststart','-shortest',str(a.output)],check=True)
  subprocess.run(['ffmpeg','-v','error','-i',str(a.output),'-f','null','-'],check=True)
  info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(a.output)]))
  v=next(s for s in info['streams'] if s['codec_type']=='video')
  assert (v['width'],v['height'],v['avg_frame_rate'])==(720,1280,'30/1')
  assert abs(float(info['format']['duration'])-plan['duration_seconds'])<.2
  assert any(s['codec_type']=='audio' and s.get('codec_name')=='aac' for s in info['streams'])
  assert a.output.stat().st_size<5*1024*1024,'Mobile file too large'
  print('Verified:',plan.get('title'),plan['duration_seconds'],a.output.stat().st_size,'bytes')
if __name__=='__main__':main()
