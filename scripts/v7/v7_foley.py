"""Offline, practical CC0 recorded Foley with action-specific layer timing.
No synthetic vocals, game-extracted sounds or music. Optional separately
authorized original score is quiet/ducked. NumPy + ffmpeg only."""
from pathlib import Path
from collections import defaultdict
import argparse,base64,hashlib,io,json,math,subprocess,wave,zipfile
import numpy as np
RATE=48000
DEFAULT_BANK=Path(__file__).resolve().parent/'bank_v7.zip'
def db(x):return 20*math.log10(max(1e-12,float(x)))
def amp(x):return 10**(float(x)/20)
def peak(x):return float(np.max(abs(x))) if len(x) else 0.
def rms(x):return float(np.sqrt(np.mean(np.asarray(x,dtype=np.float64)**2))) if len(x) else 0.
def decode(data):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i','pipe:0','-vn','-f','f32le','-ar',str(RATE),'-ac','1','-'],input=data)
    return np.frombuffer(raw,'<f4').copy()
def rs(x,n):
    n=max(1,int(n));return np.interp(np.linspace(0,len(x)-1,n),np.arange(len(x)),x).astype(np.float32)
def eq(x,hp=90,lp=6800):
    if len(x)<2:return x
    z=np.pad(x,(480,480));f=np.fft.rfftfreq(len(z),1/RATE)
    h=np.clip((f-hp*.65)/max(1,hp*.35),0,1);l=np.clip((lp*1.18-f)/max(1,lp*.18),0,1)
    g=(.5-.5*np.cos(np.pi*h))*(.5-.5*np.cos(np.pi*l))
    return np.fft.irfft(np.fft.rfft(z)*g,len(z))[480:-480].astype(np.float32)
def fade(x,h=.006,b=.04):
    x=x.copy();a=min(len(x)//3,round(h*RATE));q=min(len(x)//3,round(b*RATE))
    if a:x[:a]*=np.sin(np.linspace(0,np.pi/2,a))**2
    if q:x[-q:]*=np.cos(np.linspace(0,np.pi/2,q))**2
    return x
def fit_friction(x,n):
    # Match visible friction span. Only continuous friction may be crossfaded.
    if n<=len(x):return rs(x,n) if n>=len(x)*.45 else x[:n]
    z=rs(x,min(n,int(len(x)*1.3)));base=z.copy()
    if len(z)>=n:return z[:n]
    k=min(2640,len(z)//4)
    if k<1:return np.resize(z,n)
    th=np.linspace(0,np.pi/2,k)
    while len(z)<n:z=np.concatenate([z[:-k],z[-k:]*np.cos(th)+base[:k]*np.sin(th),base[k:]])
    return z[:n].astype(np.float32)
def pan(x,a=0,b=None):
    a=np.clip(float(a),-.65,.65);b=a if b is None else np.clip(float(b),-.65,.65);p=np.linspace(a,b,len(x))
    return np.column_stack((x*np.sqrt(1-p*.55),x*np.sqrt(1+p*.55))).astype(np.float32)
def measure(path):
    p=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af','loudnorm=I=-22:TP=-3:LRA=9:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
    return json.loads(p.stderr[p.stderr.rfind('{'):p.stderr.rfind('}')+1])
def save_wave(path,x):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(np.rint(x*32767).clip(-32768,32767).astype('<i2').tobytes())
class Bank:
    def __init__(self,path=DEFAULT_BANK):
        p=Path(path);raw=p.read_bytes()
        if p.suffix=='.b64':raw=base64.b64decode(raw)
        self.z=zipfile.ZipFile(io.BytesIO(raw));self.c=json.loads(self.z.read('catalog.json'));self.cache={};self.count=defaultdict(int)
        for k,s in self.c.items():
            if s.get('source',{}).get('license')!='CC0-1.0':raise ValueError(f'Unverified public recording: {k}')
            if hashlib.sha256(self.z.read(s['file'])).hexdigest()!=s['clip_sha256']:raise ValueError(f'Clip checksum mismatch: {k}')
    def choose(self,k,actor):
        options=[k] if k in self.c else sorted(x for x in self.c if x.startswith(k+'_'))
        if not options:raise ValueError(f'No recording for {k}')
        i=self.count[(k,actor)];self.count[(k,actor)]+=1;return options[i%len(options)],i
    def source(self,name):
        if name not in self.cache:
            s=self.c[name];x=decode(self.z.read(s['file']));n=round(s['duration']*RATE)
            if len(x)>n:x=x[:n]
            elif len(x)<n:x=np.pad(x,(0,n-len(x)))
            self.cache[name]=eq(x,float(s.get('hp_hz',90)),min(7000,float(s.get('lp_hz',6800))))
        return self.cache[name]
SURFACES={
 'stone':'stone','concrete':'stone','brick':'stone','rock':'stone','asphalt':'stone','rooftop':'stone','cobblestone':'stone',
 'gravel':'gravel','dirt':'gravel','grass':'gravel','sand':'gravel','forest':'gravel','soil':'gravel','earth':'gravel',
 'wood':'wood','plank':'wood','ladder':'wood','floor':'floor','tile':'floor','linoleum':'floor','hardfloor':'floor',
 'metal':'metal','steel':'metal','iron':'metal','snow':'snow','ice':'snow'}
ALIASES={
 'step_stone':('step','stone'),'stone_step':('step','stone'),'step_gravel':('step','gravel'),'gravel_step':('step','gravel'),'forest_step':('step','gravel'),
 'step_wood':('step','wood'),'step_metal':('step','metal'),'step_floor':('step','floor'),'step_snow':('step','snow'),
 'landing':('land','stone'),'land_stone':('land','stone'),'land_wood':('land','wood'),'land_gravel':('land','gravel'),
 'low_hit':('punch','body'),'sword_hit':('sword_clash','metal'),'metal_clash':('sword_clash','metal'),
 'cinematic_whoosh':('dodge','air'),'whoosh':('dodge','air'),'swoosh':('dodge','air'),'swipe':('dodge','air'),
 'attack_swing':('sword_swing','air'),'body_impact':('body_hit','body'),'fall':('land',None),
 'floor_hit':('wall_hit','floor'),'ground_hit':('wall_hit',None),'impact':('wall_hit',None),'hit':('wall_hit',None),
 'scared':('fear',None),'gasp':('surprise',None),'happy':('cheer',None),'celebrate':('cheer',None),
 'pickup_gem':('pickup','stone'),'door':('door_creak',None),'switch':('switch_real',None),'meow':('kitten_meow',None)}
DIRECT={'stone_hit','metal_hit','chain','door_creak','gate','gear','switch_real','latch','electric_spark','air_burst','branch_snap','kitten_meow','wood_shift','wow','yay','yeah','surprise','fear_a','fear_b','group_cheer','laugh_a'}
def resolve(ev):
    name=str(ev.get('name',ev.get('event',ev.get('type','')))).strip().lower().replace('-','_');mat=ev.get('material',ev.get('surface'))
    if name in ALIASES:
        name,default=ALIASES[name]
        if mat is None:mat=default
    return name,None if mat is None else str(mat).strip().lower().replace(' ','')
def material_group(name,m):
    if m in SURFACES:return SURFACES[m]
    raise ValueError(f'{name} needs explicit supported surface; got {m!r}')
def recipe(ev):
    """Each layer: (source selector, contact offset, peak dBFS, speed, mode).
    Different gesture/contact, varied practical layers. No random stock impact."""
    name,mat=resolve(ev);s=(float(np.clip(float(ev.get('strength',.65)),0,1))-.65)*6
    speed=.92+.08*float(np.clip(float(ev.get('speed',1)),.6,1.6))
    if name in ('step','jump','land','slide','drag','wall_hit','pickup'):
        if name=='wall_hit' and mat in ('body','skin','cloth','fabric'):return name,'body',[('low_hit',0,-16+s,.86,'hit'),('cloth',.035,-27+s,1,'hit')]
        g=material_group(name,mat)
        step={'stone':'step_stone','gravel':'step_gravel','wood':'step_wood','floor':'floor_step','metal':'metal_step','snow':'snow_step'}[g]
        hit={'stone':'stone_hit','gravel':'step_gravel','wood':'wood_hit_real','floor':'floor_step','metal':'metal_hit','snow':'snow_step'}[g]
        if name=='step':return name,g,[(step,0,-21+s,speed,'hit')]
        if name=='jump':return name,g,[(step,0,-22+s,1.15,'hit'),('cloth',.01,-25+s,1.14,'hit')]
        if name=='land':
            l=[(step,0,-17+s,.9,'hit'),('cloth',.026,-25+s,1,'hit')]
            if g in ('stone','floor','metal','wood'):l.insert(0,('landing',0,-17+s,.88,'hit'))
            return name,g,l
        if name in ('slide','drag'):
            fr={'stone':'grit_drag' if name=='slide' else 'stone_drag','gravel':'grit_drag','wood':'wood_shoe_slide' if name=='slide' else 'wood_shift','floor':'shoe_slide','metal':'metal_drag','snow':'snow_drag'}[g]
            l=[(fr,0,-19+s,.94,'friction')]
            if name=='slide':
                l.append(('cloth',0,-25+s,.95,'hit'))
                if g in ('stone','gravel'):l.append(('shoe_slide',.015,-26+s,1,'friction'))
            return name,g,l
        if name=='pickup':return name,g,[(hit,0,-27+s,1.16,'short')]
        return name,g,[(hit,0,-15+s,.95,'hit'),('low_hit',.018,-20+s,.78,'hit')]
    if name in ('dodge','dash','roll','cape','cloth','fly','flight'):
        if name in ('cape','cloth'):return name,'fabric',[('cloth',0,-24+s,1.02,'hit')]
        l=[('air_whoosh',-.04,-21+s,speed*1.1,'air'),('cloth',.01,-27+s,1.18,'hit')]
        if name=='roll':l.append(('low_hit',.04,-24+s,1.04,'hit'))
        return name,'air+fabric',l
    if name in ('punch','kick','body_hit','block','parry','uppercut','slam','wood_hit'):
        mat=mat or ('wood' if name=='wood_hit' else 'body')
        if mat not in ('body','skin','cloth','fabric','stone','metal','wood','concrete','brick','steel','iron','rock'):raise ValueError(f'Unsupported {name} target {mat!r}')
        k='low_hit' if mat in ('body','skin','cloth','fabric') else 'stone_hit' if mat in ('stone','rock','concrete','brick') else 'metal_hit' if mat in ('metal','steel','iron') else 'wood_hit_real'
        if name=='punch':l=[('air_whoosh',-.09,-29+s,1.18,'short'),(k,0,-15+s,1.06,'hit'),('cloth',.018,-27+s,1.1,'short')]
        elif name=='kick':
            l=[('air_whoosh',-.12,-24+s,.97,'air'),('low_hit',0,-15+s,.84,'hit'),('cloth',.04,-25+s,.92,'hit')]
            if k!='low_hit':l.append((k,0,-17+s,.94,'hit'))
        elif name=='uppercut':l=[('air_whoosh',-.11,-25+s,.86,'air'),(k,0,-16+s,.83,'hit'),('low_hit',.035,-24+s,.88,'hit')]
        elif name=='slam':l=[(k,0,-13+s,.79,'hit'),('low_hit',.025,-19+s,.72,'hit')]
        elif name in ('block','parry'):l=[(k,0,-18+s,1.12,'short'),('cloth',-.04,-27+s,1.17,'short')]
        else:l=[(k,0,-17+s,.88,'hit'),('cloth',.025,-27+s,.92,'short')]
        return name,mat,l
    if name=='sword_swing':return name,'weapon_air',[('sword_swing',0,-18+s,speed,'air')]
    if name=='sword_clash':return name,'metal',[('sword_clash',0,-14+s,1,'hit'),('metal_hit',.021,-23+s,1.06,'hit')]
    if name=='fear':return name,'recorded_person',[('fear',0,-17+s,1,'voice')]
    if name in ('cheer','laugh'):return name,'recorded_person',[(('yay' if name=='cheer' else 'laugh_a'),0,-18+s,1,'voice')]
    if name=='reward':
        # Celebration is not inferred automatically from holding an object. Reward
        # cue denotes visual physical item reveal; use separate cheer event for faces.
        return name,'small object reveal',[('latch',0,-28+s,1.14,'short')]
    if name in DIRECT:
        vocal=name in ('wow','yay','yeah','surprise','fear_a','fear_b','group_cheer','laugh_a')
        return name,('recorded_person' if vocal else 'recorded_object'),[(name,0,(-18 if vocal else -20)+s,1,'voice' if vocal else 'hit')]
    if name=='air_blast':return name,'recorded_air',[('air_burst',0,-17+s,1,'hit')]
    raise ValueError(f'Unrecognized Foley event {name!r}; use matching event, no arbitrary replacement.')
def mix(events,duration_seconds,wav_path,report_path,bank_path=None,music=None,strict=True):
    """Mix timed events. Time is visible contact, not clip start.
    For slide/drag, duration is visible friction span; strength 0..1.
    Optional externally provided, authorized/original score is kept far below action."""
    D=float(duration_seconds)
    if not math.isfinite(D) or not 0<D<=180:raise ValueError('duration must be >0 and <=180s')
    n=round(D*RATE);dst=np.zeros((n,2),np.float32);ducks=np.zeros(n,np.float32);B=Bank(bank_path or DEFAULT_BANK)
    log=[];errors=[]
    for idx,evt in sorted(enumerate(events),key=lambda kv:float(kv[1].get('time',kv[1].get('t',-1)))):
      try:
        t=float(evt.get('time',evt.get('t',-1)));actor=str(evt.get('actor','scene'))
        if not math.isfinite(t) or not 0<=t<D:raise ValueError('event outside timeline')
        name,material,layers=recipe(evt);duration=float(evt.get('duration',.5))
        if not math.isfinite(duration) or not .06<=duration<=6:raise ValueError('cue duration must be .06..6s')
        relative=float(np.clip(float(evt.get('gain',0)),-9,3));elayers=[];mixed=[]
        for key,offset,target,rate,mode in layers:
            k,i=B.choose(key,actor);spec=B.c[k];x=B.source(k).copy();anchor=float(spec.get('anchor_sec',0));pitch=1.
            if mode!='voice':
                pitch=float(np.clip(rate*(1+[-.035,.012,.024,-.012][i%4]),.73,1.28));x=rs(x,round(len(x)/pitch));anchor/=pitch
            if mode=='friction':x=fit_friction(x,round(duration*RATE));anchor=min(.065,anchor)
            elif mode=='short':x=x[:min(len(x),round((anchor+.23)*RATE))]
            elif mode=='air':
                m=round(min(.65,max(.14,duration*.82))*RATE);m=int(np.clip(m,int(len(x)*.58),int(len(x)*1.35)));anchor*=m/max(1,len(x));x=rs(x,m)
            x=fade(x,.004 if mode not in ('friction','voice') else .012,.055 if mode not in ('friction','voice') else .085)
            level=min(-10.,target+relative);x*=min(amp(24),amp(level)/max(peak(x),1e-8));x=pan(x,evt.get('pan',0),evt.get('pan_end'))
            start=round((t+offset-anchor)*RATE);skip=max(0,-start);start=max(0,start);count=min(n-start,len(x)-skip)
            if count<=0:raise ValueError(f'Cue layer outside timeline {key}')
            mixed.append((start,count,x[skip:skip+count]))
            elayers.append({'clip':k,'source':spec['source']['source'],'license':'CC0-1.0','semantic_source':spec['source'].get('title_description',spec.get('note','')),
               'mode':mode,'contact_offset_s':round(offset,4),'source_anchor_s':round(anchor,4),'mix_start_s':round(start/RATE,5),
               'head_trim_s':round(skip/RATE,5),'mixed_seconds':round(count/RATE,4),'rate_multiplier':round(pitch,4),'peak_dbfs':round(db(peak(x)),2)})
        for start,count,x in mixed:dst[start:start+count]+=x
        l0=max(0,round((t-.04)*RATE));l1=min(n,round((t+max(.18,min(duration,.7))+.18)*RATE))
        if l1>l0:
            xx=np.arange(l0,l1)/RATE;v=np.clip((xx-(t-.04))/.04,0,1)*np.clip((l1/RATE-xx)/.18,0,1)
            ducks[l0:l1]=np.maximum(ducks[l0:l1],v*(5 if name in ('punch','kick','sword_clash','land','slam','wall_hit','fear','cheer','group_cheer') else 2.2))
        log.append({'index':idx,'event':name,'material':material,'actor':actor,'time':t,'duration':duration,'layers':elayers})
      except Exception as e:
        errors.append({'index':idx,'cue':evt,'error':str(e)})
        if strict:raise ValueError(f'Event {idx}: {e}') from e
    # Keep the physical actions audible on a phone, without lifting the score.
    # Conservative fixed gain capped by the SFX-only peak; no loudness-normalize upward.
    foley_gain=min(amp(4.5),amp(-7)/max(peak(dst),1e-8));dst*=foley_gain
    music_info=None
    if music:
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(music),'-vn','-f','f32le','-ar',str(RATE),'-ac','2','-'])
        x=np.frombuffer(raw,'<f4').reshape(-1,2).copy()[:n]
        if len(x)<n:x=np.pad(x,((0,n-len(x)),(0,0)))
        x=np.column_stack([eq(x[:,j],75,6000) for j in range(2)])
        x*=min(amp(-3),amp(-38)/max(rms(x),1e-8),amp(-24)/max(peak(x),1e-8))
        x*=np.power(10,-ducks/20)[:,None]
        x=np.column_stack([fade(x[:,j],.3,.3) for j in range(2)])
        music_info={'score_supplied':Path(music).name,'rms_dbfs':round(db(rms(x)),2),'peak_dbfs':round(db(peak(x)),2),'max_duck_db':round(float(ducks.max()),2)}
        dst+=x
    scale=min(1.,amp(-4)/max(peak(dst),1e-8));dst*=scale;dst=np.column_stack([fade(dst[:,j],.006,.04) for j in range(2)])
    save_wave(wav_path,dst);meas=measure(wav_path);tp=float(meas['input_tp'])
    if math.isfinite(tp) and tp>-3.5:
        correction=amp(-3.7-tp);dst*=correction;scale*=correction;save_wave(wav_path,dst);meas=measure(wav_path)
    qa={'bank_clips':len(B.c),'bank_public_cc0_only':True,'duration_seconds':D,'sample_count':n,
        'events_requested':len(events),'events_mixed':len(log),'layers_mixed':sum(len(x['layers']) for x in log),
        'foley_gain_db':round(db(foley_gain),3),'master_attenuation_db':round(db(scale),3),'peak_dbfs':round(db(peak(dst)),3),'rms_dbfs':round(db(rms(dst)),3),
        'loudness_lufs':meas['input_i'],'true_peak_dbtp':meas['input_tp'],'music':music_info,'unknown_or_invalid_events':errors,'events':log,
        'limitations':'Mechanical anchors and level meters checked; actual visual sync depends on authored contact events. Perceived realism and comfort need listening review. Physical Foley proxies, not game-extracted effects or cloned voices.'}
    Path(report_path).write_text(json.dumps(qa,indent=2,ensure_ascii=False));return qa
def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',required=True,type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--bank',type=Path);p.add_argument('--music',type=Path);p.add_argument('--allow-unmatched',action='store_true')
    a=p.parse_args();plan=json.loads(a.plan.read_text());r=mix(plan.get('sound_cues',plan.get('events',[])),plan['duration_seconds'],a.out,a.report,a.bank,a.music,strict=not a.allow_unmatched)
    print(json.dumps({k:v for k,v in r.items() if k not in ('events','limitations')},ensure_ascii=False))
if __name__=='__main__':main()
