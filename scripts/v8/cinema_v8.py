"""Spec-first wordless action renderer: V8 shot timing, physical cue sheet and QA.
Run with sibling scripts/v7 or ASP_V7_DIR. No API, no generated executable story code.
"""
import argparse, json, math, os, sys, subprocess, wave
from pathlib import Path
HERE=Path(__file__).resolve().parent
v7=Path(os.environ.get('ASP_V7_DIR',HERE.parent/'v7'))
if not v7.is_dir():v7=HERE.parent/'v7-engine'/'public'
sys.path.insert(0,str(v7))
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageEnhance
from plan_v7 import validate
from camera import frame as safe_crop
from stage_v8 import Scene,actor_height,FPS, E, cl, hit_particles
from v7_foley import mix, save_wave, measure, amp, peak, rms, db, eq, fade, RATE
from score_v7 import score
VOCALS={'fear','wow','yay','yeah','surprise','cheer','laugh','group_cheer','fear_a','fear_b','laugh_a','gasp','scared','happy','celebrate'}
MODES={'WIDE_ESTABLISH':(.65,.8),'TRACK_MID':(1.,1.15),'CLOSE_IMPACT':(1.35,1.75),'LOW_HERO':(.95,1.25)}
BEATS=['HOOK','CLEVER_FIRST_TRY','BACKFIRE','TEAMWORK_CLIMAX','PAYOFF_TAG']
def fail(msg):raise ValueError(msg)
def validate_spec(spec):
 if spec.get('version')!=8 or spec.get('wordless') is not True or spec.get('fps')!=30 or spec.get('aspect_ratio')!='9:16':fail('V8 only: wordless 9:16 at 30fps')
 p=validate(spec['action_plan']);d=sum(s['seconds'] for s in p['scenes']);
 if not 30<=d<=60 or abs(d-spec['duration_sec'])>.02:fail('Duration must be 30–60 seconds and match action plan')
 beats=spec['beats'];ends=[0,.10,.30,.55,.85,1.0]
 if len(beats)!=5:fail('Five story beats required')
 for i,b in enumerate(beats):
  if b['name']!=BEATS[i] or abs(b['start_sec']-d*ends[i])>.04 or abs(b['end_sec']-d*ends[i+1])>.04:fail('Beat timing invalid')
 starts=np.cumsum([0]+[s['seconds'] for s in p['scenes']]);last=0
 for s in spec['shots']:
  a,b=s['time_range_sec'];i=s['scene_index'];cam=s['camera'];lo,hi=MODES[cam['type']]
  if abs(a-last)>.01 or b<=a or b-a>2.5001:fail('Camera coverage gap, overlap or >2.5s shot')
  if not 0<=i<len(p['scenes']) or a<starts[i]-.01 or b>starts[i+1]+.01:fail('Shot crosses stage scene boundary')
  if not lo-.0001<=cam['zoom_start']<=hi+.0001 or not lo-.0001<=cam['zoom_end']<=hi+.0001:fail('Shot zoom out of range')
  if cam['zoom_start']==cam['zoom_end'] and cam['pan_world_px'][0]==cam['pan_world_px'][1]:fail('Static camera keyframe')
  if not cam['subject_ids'] or not set(cam['subject_ids'])<=set(x['id'] for x in p['scenes'][i]['actors']+p['scenes'][i]['objects']):fail('Unknown camera subject')
  j=s['animation_juice'];
  if not (3<=j['anticipation_frames']<=6 and 1<=j['smear_frames']<=2 and 3<=j['hitstop_frames']<=5 and j['flash_frames']==1):fail('Physics outside director rules')
  last=b
 if abs(last-d)>.01:fail('Shot timeline incomplete')
 for a,b in spec['audio_layers']['silence_drops']:
  if not 0<=a<b<=d or not .299<=b-a<=.501:fail('Music silence must be .3–.5s')
 return p,starts
class Director:
 def __init__(self,spec,starts):self.spec=spec;self.starts=starts
 def shot(self,i,t):
  a=self.starts[i]+t
  return next((s for s in self.spec['shots'] if s['scene_index']==i and s['time_range_sec'][0]-1e-5<=a<s['time_range_sec'][1]-1e-5),[s for s in self.spec['shots'] if s['scene_index']==i][-1])
 def freeze(self,sc,t):
  for e in sc.events:
   if e['verb']!='attack' or e['strength']<.65:continue
   impact_frame=round((e['at']+.58*e['dur'])*FPS);impact=impact_frame/FPS;delta_frame=round(t*FPS)-impact_frame;dt=delta_frame/FPS
   if 0<=delta_frame<14:
    # Actual pose time stops for exactly four frames; then eases back to real time.
    if delta_frame<4:return impact,(impact,dt,e['strength'])
    q=(dt-4/FPS)/(.46-4/FPS);return impact+dt*E(q),(impact,dt,e['strength'])
  return t,None
 def jump_scale(self,u,d):
  pre=min(.18,4/FPS/d);post=min(.12,3/FPS/d)
  if u<pre:
   w=math.sin(math.pi*u/pre);return 1+.19*w,1-.19*w
  if u<pre+.18:
   w=math.sin(math.pi*cl((u-pre)/.18));return 1-.15*w,1+.18*w
  if u>1-post:
   w=math.sin(math.pi*cl((u-1+post)/post));return 1+.21*w,1-.20*w
  return 1.,1.
 def composite_actor(self,im,layer,x,y,sx,sy):
  bb=layer.getbbox()
  if not bb:return
  if sx==sy==1:im.alpha_composite(layer);return
  crop=layer.crop(bb).resize((max(1,round((bb[2]-bb[0])*sx)),max(1,round((bb[3]-bb[1])*sy))),Image.Resampling.BICUBIC)
  im.alpha_composite(crop,(round(x+(bb[0]-x)*sx),round(y+(bb[1]-y)*sy)))
 def stage_back(self,im,shot,t,objects):
  # Three distinct planes: distant fogged silhouettes (counter-scroll relative to play plane),
  # native textured stage + props, and separately composited foreground in frame().
  mood=shot['lighting'];colors={'curious':(30,80,86),'danger':(79,33,63),'climax':(19,83,105),'relief':(43,77,62)};c=colors[mood]
  g=Image.new('RGBA',im.size,(0,0,0,0));d=ImageDraw.Draw(g)
  d.rectangle((0,0,640,812),fill=(*c,33));d.rectangle((0,0,640,410),fill=(*c,47))
  # Parallax far pipes and hazy facade glass. Restricted to upper scene so no actor obscured.
  pan=shot['camera']['pan_world_px'];gt=self.starts[shot['scene_index']]+t;a,b=shot['time_range_sec'];q=E(cl((gt-a)/(b-a)));offset=.8*((1-q)*pan[0]+q*pan[1])
  for k in range(6):
   x=int(k*145-50+offset);d.rectangle((x,125,x+56,395),fill=(17,27,49,48));d.rectangle((x+9,162,x+18,375),fill=(130,162,175,20))
  for px,py in ((88,560),(548,560)):
   col=(255,175,80) if mood in ('curious','relief') else (248,68,66) if mood=='danger' else (54,210,239)
   d.ellipse((px-70,py-70,px+70,py+70),fill=(*col,19));d.ellipse((px-29,py-29,px+29,py+29),fill=(*col,30))
  im=Image.alpha_composite(im,g)
  # Real visible cell enclosure. Side gate is the ONLY opening; back bars are darker
  # and behind the fox so the character stays legible. Clear goal at first glance.
  if 'gate' in objects:
   d=ImageDraw.Draw(im);gp=objects['gate'];xx,yy=gp['pos'];top=yy-208*gp['scale'];right=630
   d.rectangle((xx+22,top,right,yy-2),fill=(22,35,44,255),outline=(104,123,127),width=3)
   for ax in range(int(xx+43),right,34):
    d.line((ax,top,ax,yy),fill=(66,88,94),width=6);d.line((ax-2,top,ax-2,yy),fill=(119,143,143),width=1)
   d.rectangle((xx-24,top-12,right+4,top+6),fill=(94,111,115),outline=(27,43,53),width=3)
   d.rectangle((right-12,top,right+5,yy),fill=(76,94,100),outline=(23,39,51),width=3)
   # Lock indicator at gate, green once power successfully reaches the switch.
   col=(101,229,149) if gp['state']=='open' else (235,86,74)
   d.ellipse((xx-16,top-10,xx+6,top+10),fill=(35,48,52),outline=(176,188,185),width=2);d.ellipse((xx-11,top-5,xx+1,top+5),fill=col)
  # Visible cable connects floor switch to portcullis, explicitly grounds cause/effect.
  if 'switch' in objects and 'gate' in objects:
   d=ImageDraw.Draw(im);s=objects['switch'];g0=objects['gate'];x,y=s['pos'];xx,yy=g0['pos'];c=(114,236,161) if s['state']=='on' else (159,76,55)
   d.line([(x,y-5),(x,y+9),(xx,y+9),(xx,yy-12)],fill=(33,42,48),width=9,joint='curve');d.line([(x,y-5),(x,y+9),(xx,y+9),(xx,yy-12)],fill=c,width=3,joint='curve')
  return im
 def attack_juice(self,im,origin,target,e,u,t,log):
  # two actual frames immediately before impact; directional bright smear arc.
  imp=round((e['at']+.58*e['dur'])*FPS);fr=round(t*FPS)
  if imp-2<=fr<imp:
   d=ImageDraw.Draw(im);x,y=origin;tx,ty=target;dx,dy=tx-x,ty-y;cx=x+dx*.45;cy=y+dy*.45
   d.line([(x-dx*.15,y-22),(cx,cy-18),(tx,ty),(cx,cy+17)],fill='#e8f9c8',width=6,joint='curve');d.line([(x-dx*.15,y-22),(cx,cy-18),(tx,ty)],fill='#faffff',width=2,joint='curve');log.append({'type':'smear','frame':fr,'actor':e['actor']})
 def frame(self,im,boxes,shot,i,t,impact,log):
  a,b=shot['time_range_sec'];gt=self.starts[i]+t;q=E(cl((gt-a)/(b-a)));cam=shot['camera'];zoom=cam['zoom_start']+(cam['zoom_end']-cam['zoom_start'])*q
  width=480/zoom;x0=min(z.x0 for z in boxes);x1=max(z.x1 for z in boxes);y0=min(z.y0 for z in boxes);y1=max(z.y1 for z in boxes)
  pn=cam['pan_world_px'];drift=pn[0]+(pn[1]-pn[0])*q+2.2*math.sin(gt*3.1);actualw=max(width,x1-x0+24,(y1-y0+24)*9/16)
  # Extra 4px camera breathing is continuous, except permitted four-frame hitstop.
  if impact:_,dt,s=impact;sh=cam['impact_shake_px']*math.exp(-dt*13)*s;shake_x=sh*math.sin(dt*83);shake_y=sh*.45*math.cos(dt*71)
  else:dt=-1;shake_x=shake_y=0
  hint=((x0+x1)/2+drift+shake_x,min((y0+y1)/2,y1-actualw/(9/16)*.22)+(16 if cam['type']=='LOW_HERO' else 0)+shake_y)
  crop,ok=safe_crop(boxes,*im.size,preferred_width=actualw,margin=12,center_hint=hint)
  if not ok:fail('Camera cannot fit authored subjects')
  result=im.crop(crop).resize((720,1280),Image.Resampling.BILINEAR)
  # Separate foreground layer at 1.3 times play-plane drift, edge silhouettes and dust.
  fore=Image.new('RGBA',result.size,(0,0,0,0));d=ImageDraw.Draw(fore);ox=drift*1.3
  d.polygon([(0,0),(15+ox,0),(6+ox,320),(0,400)],fill=(8,16,28,115));d.polygon([(720,0),(704+ox,0),(715+ox,370),(720,480)],fill=(7,15,25,103))
  for k in range(14):
   x=(k*137+ox*2+gt*2.8)%720;y=(k*191-gt*(12+k%3*3))%1280;r=1+k%3
   d.ellipse((x-r,y-r,x+r,y+r),fill=(247,199,127,65))
  result=Image.alpha_composite(result,fore)
  if impact and round(dt*FPS)==0:result=Image.blend(result,Image.new('RGBA',result.size,(255,247,221,255)),.26)
  log.append({'frame':round(gt*FPS),'shot':shot['shot_id'],'crop':list(crop),'zoom_requested':round(zoom,4),'actual_zoom':round(480/(crop[2]-crop[0]),4),'fit':ok,'hitstop':bool(impact and 0<=round(dt*FPS)<4),'flash':bool(impact and round(dt*FPS)==0),'shake':[round(shake_x,3),round(shake_y,3)]})
  return result

def audio(spec,plan,scenes,starts,out):
 cues=[];heavy=[]
 for i,sc in enumerate(scenes):
  for q in sc.cues:
   q={**q,'time':round(starts[i]+q['time'],3)}
   if q['name'] in VOCALS:fail('Vocal cue not allowed')
   cues.append(q)
  for e in sc.events:
   if e['verb']=='attack' and e['strength']>=.65:
    t=round((starts[i]+e['at']+.58*e['dur'])*FPS)/FPS;heavy.append(t)
    cues.append({'time':min(spec['duration_sec']-.06,t+.09),'actor':e['actor'],'name':'metal_hit','material':'metal','strength':.24,'gain':-9,'duration':.12,'pan':0})
 cues.sort(key=lambda q:q['time']);d=spec['duration_sec'];n=round(d*RATE)
 # Export actual timed cues BEFORE drawing a single frame.
 sheet={'duration_sec':d,'ambience':{'from':0,'to':d,'description':'original low room tone, distant ventilation; no vocal clips','target_rms_dbfs':-34},'foley':cues,'heavy_65_hz_transients_sec':heavy,'bgm':spec['audio_layers']['bgm_progression'],'music_silence_drops':spec['audio_layers']['silence_drops']}
 (out/'Audio-Sheet.json').write_text(json.dumps(sheet,indent=2))
 music=out/'music.wav';score(plan,music)
 def readwav(p):
  with wave.open(str(p),'rb') as w:return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(np.float32)/32768
 x=readwav(music)
 for a,b in spec['audio_layers']['silence_drops']:
  aa=round(a*RATE);bb=round(b*RATE);r=round(.045*RATE);x[max(0,aa-r):aa]*=np.linspace(1,0,min(r,aa))[:,None];x[aa:bb]=0;x[bb:min(n,bb+r)]*=np.linspace(0,1,min(r,n-bb))[:,None]
 save_wave(music,x)
 foley=out/'foley.wav';report=mix(cues,d,foley,out/'Foley-QA.json',music=music,strict=True);y=readwav(foley)
 if any(layer['mode']=='voice' for e in report['events'] for layer in e['layers']):fail('Voice layer detected')
 # Original procedural ambient room-tone SFX, not music; filtered low-pass and continuous.
 rng=np.random.default_rng(91);noise=rng.normal(0,1,n).astype(np.float32);amb=eq(noise,70,650);amb*=amp(-34)/max(rms(amb),1e-8);amb=fade(amb,.32,.25);y+=np.column_stack([amb,amb])*.78
 for tt in heavy:
  count=round(.22*RATE);t=np.arange(count)/RATE;thump=np.sin(2*np.pi*65*t)*np.exp(-t*23)*np.minimum(t/.008,1)*amp(-27);s=round(tt*RATE);k=min(count,n-s);y[s:s+k]+=thump[:k,None]
 y*=min(1,amp(-4)/max(peak(y),1e-9));save_wave(out/'mix.wav',y)
 m=measure(out/'mix.wav');(out/'Sound-QA.json').write_text(json.dumps({'no_voice':True,'foley_events':len(cues),'original_bgm':True,'ambience_rms_dbfs':round(db(rms(amb)),2),'silence_drops':spec['audio_layers']['silence_drops'],'heavy_sub_events':len(heavy),'loudness_lufs':m['input_i'],'true_peak_dbtp':m['input_tp'],'listening_review':'not verified by human'},indent=2));return sheet

def main():
 a=argparse.ArgumentParser();a.add_argument('spec',type=Path);a.add_argument('--out',type=Path,required=True);a.add_argument('--preview',action='store_true');args=a.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True);spec=json.loads(args.spec.read_text());p,starts=validate_spec(spec);D=Director(spec,starts);scenes=[Scene(s,i,31) for i,s in enumerate(p['scenes'])]
 for s in scenes:s.director=D
 (out/'Director-Plan.json').write_text(json.dumps(spec,indent=2));audio(spec,p,scenes,starts,out)
 # Preflight contact and one frame per shot before full encode.
 for s in scenes:
  for e in s.events:
   if e['verb'] in ('pickup','press','open','give','catch'):
    for u in (.54,.58,.62):s.draw(e['at']+e['dur']*u,audit=True)
  if any(x['error_px']>8 for x in s.contact_audit):fail('Hand contact fails')
 shots=spec['shots'];sheet=Image.new('RGB',(4*180,math.ceil(len(shots)/4)*320));d=ImageDraw.Draw(sheet)
 for j,sh in enumerate(shots):
  k=sh['scene_index'];t=sum(sh['time_range_sec'])/2-starts[k];im=scenes[k].draw(t,True).convert('RGB').resize((180,320));x=j%4*180;y=j//4*320;sheet.paste(im,(x,y));d.rectangle((x,y,x+180,y+17),fill='#273a3c');d.text((x+3,y+2),f'{sh["time_range_sec"][0]:.1f}s {sh["camera"]["type"]}',fill='white')
 sheet.save(out/'Story-Preview.jpg',quality=94)
 if args.preview:print('Preflight passed, preview saved');return
 for s in scenes:s.camera_log.clear();s.physics_log.clear();s.contact_audit.clear()
 ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','30','-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-an',str(out/'silent.mp4')],stdin=subprocess.PIPE)
 for s in scenes:
  for fr in range(round(s.s['seconds']*FPS)):ff.stdin.write(s.draw(fr/FPS,True).convert('RGB').tobytes())
  print('Scene',s.index+1,'complete',flush=True)
 ff.stdin.close();assert ff.wait()==0
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(out/'silent.mp4'),'-i',str(out/'mix.wav'),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out/'Story-Video.mp4')],check=True)
 subprocess.run(['ffmpeg','-v','error','-i',str(out/'Story-Video.mp4'),'-f','null','-'],check=True)
 cam=[q for s in scenes for q in s.camera_log];phys=[q for s in scenes for q in s.physics_log];ct=[q for s in scenes for q in s.contact_audit];assert len(cam)==round(spec['duration_sec']*FPS) and all(q['fit'] for q in cam)
 # Measure unchanged integer crop run length from real frames, excluding cuts.
 run=1;maxrun=1
 for a,b in zip(cam,cam[1:]):
  run=run+1 if a['crop']==b['crop'] and a['shot']==b['shot'] else 1;maxrun=max(maxrun,run)
 if maxrun>75:fail('Static crop exceeds 2.5 seconds')
 heavy_count=sum(e['verb']=='attack' and e['strength']>=.65 for s in scenes for e in s.events)
 if sum(x['flash'] for x in cam)!=heavy_count or sum(x['hitstop'] for x in cam)!=4*heavy_count:fail('Impact frame timing failed')
 qa={'frames':len(cam),'shots':len(shots),'max_static_crop_seconds':round(maxrun/FPS,3),'max_contact_error_px':max([q['error_px'] for q in ct],default=0),'contact_samples':len(ct),'hitstop_frames':sum(x['hitstop'] for x in cam),'flash_frames':sum(x['flash'] for x in cam),'smear_frames':sum(x['type']=='smear' for x in phys),'jump_transform_frames':sum(x['type']=='jump_scale' for x in phys),'camera':cam,'physics':phys,'video_decode':'pass','human_comprehension_and_listening':'requires review'}
 (out/'QA.json').write_text(json.dumps(qa,indent=2));print({k:v for k,v in qa.items() if k not in ('camera','physics')})
if __name__=='__main__':main()
