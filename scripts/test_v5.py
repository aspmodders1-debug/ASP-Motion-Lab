import json, unittest
from pathlib import Path
from v5_plan import validate
from v4_adventure import make
BASE=Path(__file__).resolve().parents[1]
class Director(unittest.TestCase):
    def setUp(self): self.plan=json.loads((BASE/'examples/v5-demo.json').read_text())
    def test_plan_and_frames(self):
        p=validate(self.plan);m,frame=make(13,1,'manual',p)
        self.assertEqual(m['stages'],[x['action'] for x in p['scenes']])
        self.assertEqual(m['duration_seconds'],36.0)
        self.assertEqual(m['version'],'5.0')
        for i in [0,150,400,720,1050]:
            self.assertEqual(frame(i).size,(720,1280))
        self.assertTrue(m['sound_cues'])
    def test_rejects_invalid(self):
        for field,value in [('action','shell'),('world',99),('seconds',-5),('seconds',float('nan'))]:
            p=json.loads(json.dumps(self.plan));p['scenes'][0][field]=value
            with self.assertRaises(ValueError):validate(p)
        p=self.plan;p['scenes'][-1]['action']='mine'
        with self.assertRaises(ValueError):validate(p)
    def test_ignores_extra_keys(self):
        p=self.plan;p['command']='evil'; p['scenes'][0]['command']='evil'
        v=validate(p)
        self.assertNotIn('command',v)
        self.assertNotIn('command',v['scenes'][0])
if __name__=='__main__':unittest.main()
