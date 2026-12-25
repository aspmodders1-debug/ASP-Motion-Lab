"""Scene-aware, conservative Foley+score mixer. Mix existing lawful recordings only.
No composition, no synthetic impact/ambience, no arbitrary sounds for ambiguous cues.
"""
from pathlib import Path
import argparse,json,subprocess,math
from collections import defaultdict
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.ndimage import maximum_filter1d,gaussian_filter1d
RATE=48000
HERE=Path(__file__).resolve().parent
db=lambda x:float(20*np.log10(max(float(x),1e-10)))
amp=lambda x:10.**(float(x)/20.)
def decode(p):
 data=subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-vn','-f','f32le','-ar',str(RATE),'-ac','2','-'])
 return np.frombuffer(data,'<f4').reshape(-1,2).copy()
def rms(a):return float(np.sqrt(np.mean(a.astype(np.float64)**2))) if len(a) else 0.
def peak(a):return float(np.max(np.abs(a))) if len(a) else 0.
def save(path,a):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 import wave
 with wave.open(str(path),'wb') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE)
  w.writeframes(np.rint(a*32767).clip(-32768,32767).astype('<i2').tobytes())
def smooth_eq(a,hp,lp):
 if not len(a):return a
 # Butterworth slopes suppress rumble/ear-fatiguing hiss, preserve audible transients.
 if hp>0:a=sosfilt(butter(2,hp,'highpass',fs=RATE,output='sos'),a,axis=0)
 if 0<lp<RATE/2:a=sosfilt(butter(2,lp,'lowpass',fs=RATE,output='sos'),a,axis=0)
 return a.astype(np.float32)
def fade(a,head=.014,tail=.09):
 a=a.copy();h=min(round(RATE*head),len(a)//3);q=min(round(RATE*tail),len(a)//3)
 if h:a[:h]*=np.sin(np.linspace(0,np.pi/2,h,dtype=np.float32))[:,None]
 if q:a[-q:]*=np.cos(np.linspace(0,np.pi/2,q,dtype=np.float32))[:,None]
 return a
def active_rms(a):
 # Ignore file-encoded silence; don't over-normalize an isolated transient.
 n=960;m=len(a)//n*n
 if m==0:return rms(a)
 block=np.sqrt(np.mean(a[:m].reshape(-1,n,2).astype(np.float64)**2,axis=(1,2)))
 if not len(block) or float(max(block))<=1e-9:return rms(a)
 b=block[block>float(max(block))*amp(-18)]
 return float(np.sqrt(np.mean(b**2))) if len(b) else rms(a)
def lev(a,level,ceiling,continuous=False,max_up=12):
 z=rms(a) if continuous else active_rms(a)
 p=peak(a)
 if z<1e-9 or p<1e-9:return a,0
 g=min(amp(max_up),amp(level)/z,amp(ceiling)/p)
 return (a*g).astype(np.float32),db(g)
def tile_crossfade(x,n,cross=.35):
 # Equal-power crossfade for room tone / steady idle. Never loop transients.
 if n<=len(x):return x[:n].copy()
 if not len(x):return np.zeros((n,2),np.float32)
 k=min(round(RATE*cross),len(x)//4)
 if k<=1:return np.tile(x,(math.ceil(n/len(x)),1))[:n]
 y=x.copy()
 while len(y)<n:
  p=np.linspace(0,np.pi/2,k,dtype=np.float32)
  y[-k:]=y[-k:]*np.cos(p)[:,None]+x[:k]*np.sin(p)[:,None]
  y=np.concatenate((y,x[k:]),axis=0)
 return y[:n].copy()
def pan(a,v,v_end=None):
 # Balanced mild spatialization, never hard left or right. Preserve stereo field.
 v=np.clip(float(v),-.7,.7)
 if v_end is None:vv=v
 else:vv=np.linspace(v,float(np.clip(v_end,-.7,.7)),len(a),dtype=np.float32)
 g=np.stack((np.sqrt(1-vv*.6),np.sqrt(1+vv*.6)),axis=-1)
 return a*g
def put(dst,x,at):
 off=round(at*RATE);skip=max(0,-off);start=max(0,off);count=min(len(dst)-start,len(x)-skip)
 if count>0:dst[start:start+count]+=x[skip:skip+count]
 return start,count
def ffmpeg_loudness(p):
 q=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(p),'-af','loudnorm=I=-20:TP=-2:LRA=9:print_format=json','-f','null','-'],capture_output=True,text=True)
 if q.returncode:raise RuntimeError(q.stderr[-1200:])
 data=q.stderr[q.stderr.rfind('{'):q.stderr.rfind('}')+1]
 return json.loads(data)
def stats(a):
 n=4800;m=(len(a)//n)*n
 blocks=np.sqrt(np.mean(a[:m].reshape(-1,n,2).astype(np.float64)**2,axis=(1,2))) if m else np.zeros(0)
 return dict(rms_db=round(db(rms(a)),2),peak_db=round(db(peak(a)),2),silent_100ms_below45_percent=round(100*float(np.mean(blocks<amp(-45))),2) if len(blocks) else None,silent_100ms_below55_percent=round(100*float(np.mean(blocks<amp(-55))),2) if len(blocks) else None,active_100ms_median_db=round(db(np.median(blocks)),2) if len(blocks) else None,active_100ms_p95_db=round(db(np.percentile(blocks,95)),2) if len(blocks) else None)
VARIANTS={'step_stone':'step_stone_','step_gravel':'step_gravel_','cloth':'cloth_','branch_snap':'branch_snap_','sword_swing':'sword_swing_','wood_shift':('wood_shift','wood_shift_2')}
ALIASES={'gravel_step':'step_gravel','forest_step':'step_gravel','stone_step':'step_stone','bike_start':'motorcycle_start','bike_idle':'motorcycle_idle','bike_stop':'motorcycle_stop','bike_rev':'motorcycle_rev','bike_pass':'motorcycle_pass','brake_gravel':'bike_brake','tree_snap':'branch_snap','log_drag':'wood_shift','door':'door_creak','switch':'headlamp_switch','tap':'headlamp_switch','headlight_switch':'headlamp_switch','electric':'electric_spark','meow':'kitten_meow','sword_hit':'sword_clash','metal_clash':'sword_clash'}
# In particular, impact, step, whoosh, TALK, happy/cheer, and thought are not mapped
# generically. The renderer/storyboard should provide explicit material/object cues.
def mix(plan,out,report,music=None,bank=HERE/'bank',stems=None,strict=False):
 n=round(float(plan['duration_seconds'])*RATE)
 if n<=0 or n>RATE*600:raise ValueError('duration out of range')
 bank=Path(bank); catalog=json.loads((bank/'catalog.json').read_text())
 tracks={tag:np.zeros((n,2),np.float32) for tag in ('foley','engine','ambience','music')}
 decoded={};counts=defaultdict(int);cue_log=[];skip=[];amb_log=[];ducks=np.zeros(n,np.float32);last={}
 def source(k):
  if k not in decoded:
   s=catalog[k];decoded[k]=smooth_eq(decode(bank/s['file']),s['hp_hz'],s['lp_hz'])
  return decoded[k]
 def resolve(k,lane):
  if k in VARIANTS:
   v=VARIANTS[k];options=sorted(q for q in catalog if q.startswith(v)) if isinstance(v,str) else list(v)
   options=[q for q in options if q in catalog]
   if not options:return None
   c=counts[(k,lane)];counts[(k,lane)]+=1;return options[c%len(options)]
  return k if k in catalog else None
 def release_duck(t,hold,amount):
  if amount<=0:return
  left=max(0,round((t-.045)*RATE));right=min(n,round((t+hold+.27)*RATE))
  if right<=left:return
  xx=np.arange(left,right)/RATE
  rise=np.clip((xx-(t-.045))/.045,0,1)
  dec=np.clip((t+hold+.27-xx)/.27,0,1)
  ducks[left:right]=np.maximum(ducks[left:right],amount*np.minimum(rise,dec))
 for cue in sorted(plan.get('sound_cues',[]),key=lambda c:float(c['time'])):
  t=float(cue['time']);event=str(cue['name']).lower();k=ALIASES.get(event,event)
  if not math.isfinite(t) or not 0<=t<n/RATE:
   skip.append(dict(time=t,event=event,reason='outside timeline'));continue
  lane=str(cue.get('actor',round(float(cue.get('pan',0)),1)))
  key=resolve(k,lane)
  if not key or catalog[key]['group']=='ambience':
   skip.append(dict(time=t,event=event,reason='requires explicit matching recording/material, never arbitrary substitution'));continue
  spec=catalog[key]
  dkey=(k,lane)
  if t-last.get(dkey,-100)<(.13 if spec['group']=='footstep' else .09):
   skip.append(dict(time=t,event=event,reason='duplicate same actor/object transient'));continue
  x=source(key).copy()
  anchor=float(spec['anchor_sec'])
  if spec['loop']:
   if 'duration' not in cue:
    skip.append(dict(time=t,event=event,reason='continuous engine idle needs explicit duration'));continue
   x=tile_crossfade(x,round(max(.1,min(25,float(cue['duration'])))*RATE),.12)
   anchor=0
  elif 'duration' in cue:
   x=x[:round(max(anchor+.08,min(len(x)/RATE,float(cue['duration'])))*RATE)]
  if not len(x):continue
  # Relative gain adjustment in dB, not an absolute peak; cap extreme entries.
  gain=max(-14.,min(4.,float(cue.get('gain',0))))
  target=spec['default_rms_db']+gain
  cap=min(-10.,spec['max_peak_db']+max(0,gain))
  x,g=lev(x,target,cap,continuous=spec['loop'])
  x=fade(x,.012 if spec['group']!='engine' else .06,.09 if not spec['loop'] else .22)
  x=pan(x,cue.get('pan',0),cue.get('pan_end'))
  track='engine' if spec['group']=='engine' else 'foley'
  start,num=put(tracks[track],x,t-anchor)
  if num<=0:continue
  last[dkey]=t
  default_duck=(.6 if spec['group']=='cloth' else 1.5 if spec['group']=='footstep' else 4.1 if spec['group']=='animal' else 4.6 if track=='engine' and not spec['loop'] else 4.4 if k in ('electric_spark','headlamp_switch','branch_snap') else 2.9)
  start_duck=t-min(anchor,.35) if track=='engine' else t
  hold=min(1.15 if track=='engine' else .55,max(.12,len(x)/RATE-anchor))
  release_duck(start_duck,hold,min(5.5,max(0.,float(cue.get('duck_db',default_duck)))))
  cue_log.append(dict(time=round(t,4),event=event,asset=key,source=spec['source'],start_sec=round(start/RATE,4),anchor_sec=round(anchor,4),duration_sec=round(num/RATE,4),target_active_rms_db=target,measured_rms_db=round(db(rms(x)),2),measured_peak_db=round(db(peak(x)),2),gain_applied_db=round(g,2),semantic_note=spec['note']))
 if strict and skip:raise ValueError(f'{len(skip)} skipped cues: {skip}')
 # Scene-level environment, only when named explicitly by storyboard, never default.
 ambience=sorted(plan.get('ambience',[]),key=lambda cue:float(cue['start']))
 groups=[]
 for cue in ambience:
  key=cue['name'];a=float(cue['start']);b=float(cue['end'])
  if key not in catalog or catalog[key]['group']!='ambience':raise ValueError(f'Unknown ambience: {key}')
  if not 0<=a<b<=n/RATE+1e-4:raise ValueError('Invalid ambience interval')
  if key=='stream' and not cue.get('visible_source',False):raise ValueError('A stream bed requires a visible scene source, not generic background noise')
  if groups and groups[-1][-1]['name']==key and abs(a-float(groups[-1][-1]['end']))<.02 and 'offset' not in cue:
   groups[-1].append(cue)
  else:groups.append([cue])
 for group in groups:
  first,last=group[0],group[-1]
  key=first['name'];a=float(first['start']);b=float(last['end']);spec=catalog[key];x=source(key)
  if first.get('offset',0)>0:x=x[round(float(first['offset'])*RATE):]
  x=tile_crossfade(x,round((b-a)*RATE))
  # Normalize base once per continuous source. Blend scene-level gain, not restart file.
  x,_=lev(x,-39.,min(-24.,spec['max_peak_db']),continuous=True,max_up=5.)
  levels=[min(-39.,float(c.get('level_db',spec['default_rms_db']))) for c in group]
  envelope_points=[(a,levels[0])]
  for j in range(1,len(group)):
   t=float(group[j]['start']);r=min(.4,(float(group[j]['end'])-t)/3,(t-float(group[j-1]['start']))/3)
   envelope_points.extend([(t-r,levels[j-1]),(t+r,levels[j])])
  envelope_points.append((b,levels[-1]))
  e=np.interp(a+np.arange(len(x),dtype=np.float32)/RATE,[q[0] for q in envelope_points],[q[1] for q in envelope_points])
  x*=np.power(10,(e+39.)/20)[:,None]
  x=fade(x,float(first.get('fade_in',.55)),float(last.get('fade_out',.55)))
  put(tracks['ambience'],x,a)
  for cue,level in zip(group,levels):
   t0,t1=float(cue['start']),float(cue['end'])
   y=x[max(0,round((t0-a)*RATE)):round((t1-a)*RATE)]
   amb_log.append(dict(name=key,start=t0,end=t1,target_rms_db=level,measured_rms_db=round(db(rms(y)),2),peak_db=round(db(peak(y)),2),source=spec['source'],continuous_group=len(group)>1))
 # When scenes overlap crossfade, limit the summed bed separately too.
 ar=rms(tracks['ambience'])
 if ar>amp(-39):tracks['ambience']*=amp(-39)/ar
 tracks['ambience']*=np.power(10,-ducks*.30/20)[:,None]
 music_info=None
 if music:
  x=decode(music)
  d0=len(x)/RATE
  # Preserve composition's natural dynamics; scale only according to cue envelope.
  if len(x)<n:x=np.pad(x,((0,n-len(x)),(0,0)))
  else:x=x[:n]
  x=smooth_eq(x,65,12500)
  # Absolute envelope amplitude reference level relative to whole score RMS.
  base=max(rms(x),1e-9)
  envelope=sorted([(float(c['time']),min(-20.,max(-50.,float(c['gain_db'])))) for c in plan.get('music_envelope',[{'time':0,'gain_db':-23}])])
  if not envelope:envelope=[(0,-23)]
  e=np.interp(np.arange(n,dtype=np.float32)/RATE,[c[0] for c in envelope],[c[1] for c in envelope])
  a=np.minimum(amp(8),np.power(10,e/20)/base)
  tracks['music']=fade(x*a[:,None]*np.power(10,-ducks/20)[:,None],.25,.42)
  # Music peak cap; real variation and score dynamics intact.
  p=peak(tracks['music'])
  if p>amp(-7):tracks['music']*=amp(-7)/p
  music_info=dict(path=Path(music).name,source_duration=d0,input_rms_db=round(db(base),2),envelope_db=envelope,max_duck_db=round(float(np.max(ducks)),2),duration_mismatch=abs(d0-n/RATE)>.1)
 final=sum(tracks.values())
 # No compression pumping or automatic normalization to excessive loudness.
 # Optional gentle final level correction, hard maximum +3dB. True peak measured.
 final=fade(final,.012,.055)
 master=min(1.,amp(-2.5)/max(peak(final),1e-9))
 final*=master
 save(out,final)
 measurement=ffmpeg_loudness(out)
 lu=float(measurement['input_i']);tp=float(measurement['input_tp'])
 if math.isfinite(lu) and math.isfinite(tp):
  wanted=min(-19.,max(-24.,float(plan.get('target_lufs',-21.))))
  adjust=min(3.,wanted-lu,-2.1-tp)
  if adjust<-.08 or (plan.get('gentle_master_gain',True) and adjust>.08):
   f=amp(adjust);final*=f;master*=f;save(out,final);measurement=ffmpeg_loudness(out)
 actual_tp=float(measurement['input_tp'])
 if math.isfinite(actual_tp) and actual_tp>-2.0:
  f=amp(-2.1-actual_tp);final*=f;master*=f;save(out,final);measurement=ffmpeg_loudness(out)
 if stems:
  stems=Path(stems);stems.mkdir(parents=True,exist_ok=True)
  for k,x in tracks.items():save(stems/(k+'.wav'),fade(x,.012,.055)*master)
 for row in cue_log:
  at=round(row['time']*RATE)
  lo=max(0,at-round(.04*RATE));hi=min(n,at+round(.26*RATE))
  signal=tracks['foley'][lo:hi]+tracks['engine'][lo:hi]
  score=tracks['music'][lo:hi]+tracks['ambience'][lo:hi]
  row['contact_window_peak_margin_vs_bed_db']=round(db(peak(signal))-db(peak(score)),2)
  row['contact_window_rms_margin_vs_bed_db']=round(db(rms(signal))-db(rms(score)),2)
  row['contact_window_review']=('meter review: short transient may be masked' if row['contact_window_peak_margin_vs_bed_db']<-3 else 'transient audible on meter; listen against picture')
 payload=dict(version='foley-v3',duration_seconds=n/RATE,source_policy='Only verified CC0 nonmusical recordings and supplied private sounds; score supplied separately; no Foley synthesis, no generic replacement effects',cues=cue_log,skipped_cues=skip,ambience=amb_log,music=music_info,master_gain_db=round(db(master),2),mix_stats=stats(final),stem_stats={k:stats(v*master) for k,v in tracks.items()},ffmpeg_loudness=measurement,quality_limits='Metering verifies duration, clipping, bed level and silence only; subjective timing/realism requires comparison with rendered animation and real listening. No quality percentage claim.')
 Path(report).write_text(json.dumps(payload,indent=2,allow_nan=False))
 print(json.dumps({k:payload[k] for k in ('mix_stats','stem_stats','ffmpeg_loudness')},indent=2))
 print(len(cue_log),'matched cues;',len(skip),'skipped; true peak',measurement['input_tp'],'dBTP')
 return payload
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--music',type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--bank',type=Path,default=HERE/'bank');p.add_argument('--stems',type=Path);p.add_argument('--strict',action='store_true')
 a=p.parse_args();mix(json.loads(a.plan.read_text()),a.out,a.report,a.music,a.bank,a.stems,a.strict)
if __name__=='__main__':main()
