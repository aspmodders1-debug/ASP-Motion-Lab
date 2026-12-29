"""Create exact-length Hindi narration, large Devanagari captions and original non-musical sound effects."""
import argparse, asyncio, array, json, math, random, shutil, subprocess, wave
from pathlib import Path
P=argparse.ArgumentParser()
P.add_argument('--episode',default=str(Path(__file__).with_name('episode.json')))
P.add_argument('--out',default='audio')
P.add_argument('--voice',default='hi-IN-MadhurNeural')
P.add_argument('--engine',choices=['auto','edge','espeak','silent'],default='auto')
P.add_argument('--sfx-dir',default=str(Path(__file__).with_name('sfx')),
               help='Part 59 SFX folder; real effects are mixed in when files exist')
a=P.parse_args()
out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
ep=json.loads(Path(a.episode).read_text(encoding='utf8')); segs=ep['segments']; sr=48000
def ff(*args): subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)
def duration(p):
    raw=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(p)],text=True)
    return float(raw.strip())
def timestamp(t):
    h=int(t//3600);m=int(t//60)%60;s=int(t)%60;cs=round((t-int(t))*100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'
def wave_write(path,vals):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes(vals.tobytes())
def voice_tempo(rate):
    # atempo in portable 0.5..2 chain.
    parts=[]
    while rate>2: parts.append(2);rate/=2
    while rate<.5: parts.append(.5);rate/=.5
    parts.append(rate)
    return ','.join(f'atempo={v:.8f}' for v in parts)
assert ep['duration']==54 and segs[0]['start']==0 and segs[-1]['end']==54
assert all(abs(x['end']-y['start'])<1e-6 for x,y in zip(segs,segs[1:]))
async def edge_gen(text,path):
    import edge_tts
    await asyncio.wait_for(edge_tts.Communicate(text,a.voice,rate='+4%').save(str(path)),timeout=40)
def synth(text,idx,engine):
    if engine=='edge':
        dest=out/f'raw-{idx:02}.mp3'
        asyncio.run(edge_gen(text,dest));return dest
    if engine=='espeak':
        if not shutil.which('espeak-ng'): raise RuntimeError('Install espeak-ng for offline fallback')
        dest=out/f'raw-{idx:02}.wav'
        subprocess.run(['espeak-ng','-v','hi','-s','145','-w',str(dest),text],check=True)
        return dest
    raise ValueError(engine)
# Never mix two different voices: fallback switches the entire episode.
engine=a.engine
if engine!='silent':
    candidates=['edge','espeak'] if engine=='auto' else [engine]
    for choice in candidates:
        try:
            raw=[synth(s['speech'],i,choice) for i,s in enumerate(segs)]
            engine=choice;break
        except Exception as e:
            print(f'{choice} failed: {e}',flush=True)
    else: raise RuntimeError('No working Hindi narrator. Install edge-tts or espeak-ng.')
else: raw=[]
print('VOICE_ENGINE='+engine)
(out/'voice-engine.txt').write_text(engine+'\n')
narr=array.array('h',[0])*round(sr*ep['duration'])
for i,s in enumerate(segs):
    if engine=='silent': continue
    length=s['end']-s['start']; lead=.075;tail=.075
    actual=duration(raw[i]);available=length-lead-tail
    rate=max(1.0,actual/available)
    if rate>1.25: print(f'WARNING segment {i} voice speed adjustment {rate:.2f}x; review intelligibility')
    dst=out/f'part-{i:02}.wav'
    filt=voice_tempo(rate)+f',aresample={sr},adelay={int(lead*1000)},apad,atrim=duration={length:.6f}'
    ff('-i',raw[i],'-af',filt,'-ar',sr,'-ac',1,'-c:a','pcm_s16le',dst)
    with wave.open(str(dst),'rb') as w:
        vals=array.array('h'); vals.frombytes(w.readframes(w.getnframes()))
    start=round(s['start']*sr);end=round(s['end']*sr)
    n=min(len(vals),end-start);narr[start:start+n]=vals[:n]
wave_write(out/'narration.wav',narr)
# Original procedural foley (no soundtrack or copied effects). Quiet puffs, clunks, jet hiss.
rng=random.Random(2718); vals=array.array('h',[0])*len(narr)
def effect(at,length,kind,amp):
    start=round(at*sr);N=min(round(length*sr),len(vals)-start)
    low=0.
    for i in range(max(0,N)):
        t=i/sr;q=i/max(1,N-1);noise=rng.uniform(-1,1);low=.97*low+.03*noise
        if kind=='clunk':
            sample=math.exp(-t*20)*(math.sin(2*math.pi*115*t)+.25*noise)
        elif kind=='swish':
            sample=math.sin(math.pi*q)**2*(noise-low)*.48
        else:
            sample=(.72*low+.10*noise)*math.sin(math.pi*q)**.8
        v=vals[start+i]+round(sample*amp*32767)
        vals[start+i]=max(-32768,min(32767,v))
for when in [5.2,8.2,8.6,11,11.38,14]: effect(when-.075,.22,'clunk',.14)
for when in [0,3,5.2,8.8,11.6,15,19.5,24,29,36,41,47]:
    effect(when,.33,'swish',.13)
effect(15,9,'jet',.28);effect(36,11,'jet',.34);effect(47,7,'jet',.20)
wave_write(out/'sfx.wav',vals)
# Real Part 59 sound effects (Abhiraj's Drive), placed on the action frames.
# Missing files are skipped, so the procedural layer above always remains.
# Cue: (file, start_seconds, max_seconds, volume)
sfx_cues=[('woosh1.mp3',0.0,0.9,0.55),          # hook: plane dives in
          ('whoosh-swoosh.wav',2.6,1.2,0.40),   # camera pull-back
          ('pop1.wav',5.1,0.5,0.60),            # fuselage seats
          ('pop1.wav',8.1,0.5,0.60),            # wings attach
          ('pop1.wav',10.9,0.5,0.60),           # engines attach
          ('pop1.wav',13.9,0.5,0.60),           # tail attaches
          ('ui-long-zoom.wav',15.0,1.1,0.45),   # engine cutaway zoom
          ('ui-long-zoom.wav',24.0,1.1,0.45),   # wing model zoom
          ('ting.mp3',32.0,1.2,0.50),           # lift arrow appears
          ('whoosh-swoosh.wav',40.5,1.6,0.50),  # take-off
          ('crowd-cheer.mp3',48.0,5.5,0.35)]    # finale celebration
sfx_dir=Path(a.sfx_dir); real=[]
for i,(name,at,length,vol) in enumerate(sfx_cues):
    src=sfx_dir/name
    if not src.exists():
        print(f'SFX missing, skipped: {src}'); continue
    dst=out/f'real-sfx-{i:02}.wav'
    ff('-i',src,'-af',f'atrim=duration={length},aresample={sr},volume={vol},'
       f'adelay={int(at*1000)},apad,atrim=duration={ep["duration"]}',
       '-ar',sr,'-ac',1,'-c:a','pcm_s16le',dst)
    real.append(dst)
print(f'REAL_SFX_USED={len(real)}/{len(sfx_cues)} from {sfx_dir}')
inputs=['-i',out/'narration.wav','-i',out/'sfx.wav']
for p in real: inputs+=['-i',p]
labels='[0:a]volume=1.15[v];[1:a]volume=0.65[s]'
mixins='[v][s]'
for i in range(len(real)):
    labels+=f';[{i+2}:a]volume=1.0[r{i}]'; mixins+=f'[r{i}]'
ff(*inputs,'-filter_complex',
   f'{labels};{mixins}amix=inputs={2+len(real)}:normalize=0,alimiter=limit=0.92[a]',
   '-map','[a]','-ar',sr,'-ac',1,'-c:a','pcm_s16le',out/'mix.wav')
# Subtitle renderer shapes Hindi text with installed Noto Sans Devanagari + libass.
header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,Noto Sans Devanagari,80,&H00FFFFFF,&H0075FFFC,&H00142035,&H600A1020,-1,0,0,0,100,100,0,0,1,7,4,2,60,60,222,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
lines=[]
for s in segs:
    # Captions follow scene and narration, not auto-transcribed English.
    lines.append(f"Dialogue: 0,{timestamp(s['start'])},{timestamp(s['end'])},Main,,0,0,0,,{s['caption']}")
(out/'captions.ass').write_text(header+'\n'.join(lines)+'\n',encoding='utf8')
def srt_stamp(t):
    ms=round(t*1000)
    return f'{ms//3600000:02}:{(ms//60000)%60:02}:{(ms//1000)%60:02},{ms%1000:03}'
full_srt='\n\n'.join(f"{i+1}\n{srt_stamp(s['start'])} --> {srt_stamp(s['end'])}\n{s['speech']}" for i,s in enumerate(segs))
(out/'narration-hi.srt').write_text(full_srt+'\n',encoding='utf8')
print('Hindi narration, sound effects and captions ready at',out)
