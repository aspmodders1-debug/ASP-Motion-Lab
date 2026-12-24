import unittest,zipfile
from pathlib import Path
from v4_adventure import selection,frame_stage,make,FAMILIES,TWIST_STAGES,WORLDS
class V4Tests(unittest.TestCase):
 def test_schedule(self):
  for stream in ('daily','manual'):
   seen=[selection(i,stream) for i in range(1,3751)]
   self.assertEqual(len(set(seen)),3750)
   self.assertEqual(len(set(x[:3] for x in seen[:250])),250)
   for i in range(0,3750,3):self.assertEqual(len(set(x[0] for x in seen[i:i+3])),3)
 def test_every_mechanic(self):
  bank=Path(__file__).resolve().parents[1]/'assets'
  with zipfile.ZipFile(bank/'v4-sfx.zip') as z:assets={Path(x).stem for x in z.namelist() if x.endswith('.ogg')}
  assets|={x.stem for x in (bank/'sfx').glob('*.ogg')};assets.add('crystal')
  mechanics=sorted({s for family in FAMILIES for s in family[2]}|set(TWIST_STAGES)|{'final'})
  for i,kind in enumerate(mechanics):
   for ending in ((0,1,2,3,4) if kind=='final' else (0,)):
    frame,cues=frame_stage(42+i,kind,i%15,i%5,i%10,i,kind=='final',ending,((253,181,74),(75,213,208)))
    self.assertTrue(all(e['name'] in assets for e in cues))
    for t in (.1,1.5,3.4,5.9):self.assertEqual(frame(t).size,(720,1280))
 def test_episode(self):
  for i in (1,8,19,52,251):
   p,f=make(i,i,'daily')
   self.assertEqual(len(p['worlds']),len(set(p['worlds'])))
   self.assertEqual(len(p['stages']),7)
   self.assertTrue(30<=p['duration_seconds']<=50)
   self.assertTrue(len(p['sound_cues'])>30)
   self.assertEqual(f(0).size,(720,1280));self.assertEqual(f(p['frames']-1).size,(720,1280))
if __name__=='__main__':unittest.main()
