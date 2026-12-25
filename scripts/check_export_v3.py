#!/usr/bin/env python3
"""Technical QA for private draft. Not a substitute for human audiovisual review.
Usage: python check_export.py video.mp4 [expected_duration_seconds] 
Optional: --report path.json. Reads only local source; never sends files.
"""
import argparse, json, subprocess, re, numpy as np, pathlib
def run(*args): return subprocess.check_output(args)
def probe(path):
    return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)))
def check(path,duration):
    data=probe(path); v=next(x for x in data['streams'] if x['codec_type']=='video'); aud=next((x for x in data['streams'] if x['codec_type']=='audio'),None)
    fr=lambda s: float(s.split('/')[0])/float(s.split('/')[1])
    actual=float(data['format']['duration']); fps=fr(v['avg_frame_rate']); width,height=int(v['width']),int(v['height'])
    fatal=[]; soft=[]
    if abs(actual-duration)>0.11:fatal.append('Unexpected duration')
    if abs(width/height-9/16)>.002:fatal.append('Aspect not vertical 9:16')
    if fps<29.97:fatal.append('FPS below 30')
    if width<720:fatal.append('Below 720 portrait width')
    if aud is None:fatal.append('No audio track')
    decode=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(path),'-f','null','-'],capture_output=True)
    if decode.returncode:fatal.append('Decode failed: '+decode.stderr.decode(errors='replace')[:300])
    raw=run('ffmpeg','-v','error','-i',str(path),'-vf','fps=5,scale=90:160','-an','-f','rawvideo','-pix_fmt','rgb24','-')
    frames=np.frombuffer(raw,dtype=np.uint8).reshape(-1,160,90,3).astype(np.float32)
    diff=(np.abs(np.diff(frames,axis=0)).mean((1,2,3)))
    dark=np.mean(frames.mean(3)<5,axis=(1,2))
    blank_idx=np.where(dark>.98)[0]
    if len(blank_idx)>0:soft.append(f'{len(blank_idx)/5:.1f}s near black at 5fps; inspect intentionally dark shots')
    runs=[];start=None
    for i,x in enumerate(diff):
        if x<.3 and start is None:start=i
        if x>=.3 and start is not None:
            if i-start>=9:runs.append([round(start/5,2),round(i/5,2)])
            start=None
    if start is not None and len(diff)-start>=9:runs.append([round(start/5,2),round(len(diff)/5,2)])
    if runs:soft.append('Near-static >1.8s windows; inspect whether deliberate: '+str(runs))
    audio_report=None
    if aud:
        pcm=np.frombuffer(run('ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar','24000','-f','f32le','-'),dtype='<f4')
        n=2400; a=pcm[:len(pcm)//n*n].reshape(-1,n)
        rms=20*np.log10(np.maximum(1e-8,np.sqrt(np.mean(a*a,axis=1))))
        ff=subprocess.run(['ffmpeg','-hide_banner','-i',str(path),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True)
        summary=ff.stderr[ff.stderr.rfind('Summary:'):]
        m=re.search(r'I:\s*([\-0-9.]+) LUFS',summary); tp=re.search(r'Peak:\s*([\-0-9.]+) dBFS',summary)
        integrated=float(m.group(1)) if m else None; true_peak=float(tp.group(1)) if tp else None
        below45=round(float(np.mean(rms<-45))*100,1)
        audio_report={'mono_rms_dBFS':round(float(20*np.log10(np.sqrt(np.mean(pcm*pcm))+1e-8)),2),
                      'mono_100ms_below_-45dBFS_percent':below45,'integrated_LUFS':integrated,'true_peak_dBTP':true_peak,
                      'channels':aud['channels'],'100ms_rms_percentiles':{str(i):round(float(np.percentile(rms,i)),1) for i in [10,50,90]}}
        if true_peak is not None and true_peak>-1:soft.append('True peak above -1 dBTP, check limiter and perceived comfort')
        if integrated is not None and (integrated>-14 or integrated<-23):soft.append('Integrated loudness outside conservative initial review window (-23..-14 LUFS); inspect scene/mix, not automatic normalize')
        if below45>20:soft.append('Many near-silent audio windows; inspect whether intended or missing stems')
    return {'file':str(path),'format':{'width':width,'height':height,'fps':fps,'duration':actual,'vcodec':v['codec_name'],'audio_codec':aud.get('codec_name') if aud else None},'decode_ok':not decode.returncode,
            'visual':{'sampled_frames':len(frames),'mean_interframe_abs_change':float(diff.mean()),'near_static_runs':runs,'near_black_times_s':[round(x/5,2) for x in blank_idx.tolist()]},
            'audio':audio_report,'fatal_errors':fatal,'inspect_manually':soft,
            'human_review_required':['silent comprehension','action-object causality','character identity & limb/foot contact','actual audio timing/comfort','music not intrusive','payoff']}
def main():
    p=argparse.ArgumentParser();p.add_argument('video',type=pathlib.Path);p.add_argument('duration',type=float,nargs='?',default=38);p.add_argument('--report',type=pathlib.Path)
    a=p.parse_args(); r=check(a.video,a.duration); s=json.dumps(r,indent=2); print(s)
    if a.report:a.report.write_text(s)
    raise SystemExit(bool(r['fatal_errors']))
if __name__=='__main__':main()
