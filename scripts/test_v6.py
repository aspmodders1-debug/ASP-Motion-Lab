"""Check six genuinely different causal plots, visuals, and authored audio cue contract."""
from v6_meaningful import make,FPS,TEMPLATES
from v6_foley_fallback import fallback_plan
from mix_user_pack import EVENTS,SILENT_PREFIXES,AMBIGUOUS_CUES
from PIL import ImageChops
from pathlib import Path
import zipfile
def main():
 bank=Path(__file__).resolve().parents[1]/'assets'
 with zipfile.ZipFile(bank/'v4-sfx.zip') as z:
  names={Path(n).stem for n in z.namelist() if n.endswith('.ogg')}
 names|={p.stem for p in (bank/'sfx').glob('*.ogg')}
 ids=[];genres=set();worlds=set()
 for episode in range(1,13):
  m,f=make(77,episode,'daily')
  assert m['version']=='6.2'
  assert m['frames']==38*FPS and m['duration_seconds']==38
  assert m['cause_and_effect'] and m['plot_id'] and m['lesson']
  assert all(0<=x['time']<38 for x in m['sound_cues'])
  assert all(x['name'] in names for x in fallback_plan(m)['sound_cues'])
  # Each authored cue must map to real recorded sound or be intentionally silent.
  for x in m['sound_cues']:
   k=x['name'];assert k.startswith('stone') or k in EVENTS or k.startswith(SILENT_PREFIXES) or k in AMBIGUOUS_CUES or k=='wheel', f'Unmapped authored event: {k}'
  ids.append(m['plot_id']);genres.add(m['genre']);worlds.add(m['world'])
  if episode<=6:
   prev=None
   for sec in [0,5,10,16,23,30,36]:
    im=f(sec*FPS);assert im.size==(720,1280)
    assert len(im.getcolors(720*1280))>500
    if prev:assert ImageChops.difference(im,prev).getbbox()
    prev=im
 assert len(TEMPLATES)==6
 assert len(set(ids[:6]))==6
 assert not (set(ids[:3]) & set(ids[3:6]))
 assert ids[:6]==ids[6:12], 'Expected six authored slots then visual variants'
 assert {'action','learning','comedy'}<=genres
 print('V6.2: 6 real causal plot IDs, distinct adjacent batches, 3 genres, 12 variants, sampled motion and explicit cue map verified')
if __name__=='__main__':main()
