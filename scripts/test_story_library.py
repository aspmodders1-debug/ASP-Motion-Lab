import unittest
from story_library import selection, mk, MECHANICS
from PIL import Image
class LibraryTests(unittest.TestCase):
    def test_coverage(self):
        for stream in ('daily','manual'):
            selected=[selection(i,stream) for i in range(1,3751)]
            self.assertEqual(len(set(selected)),3750)
            self.assertEqual(len(set(x[:3] for x in selected[:250])),250)
            for i in range(0,3750,3):
                batch=selected[i:i+3]
                self.assertEqual(len(set(x[0] for x in batch)),len(batch))
    def test_all_scenes(self):
        for i in range(1,251):
            plan,draw=mk(i,i,'daily','#ffc152','#65e0cb')
            self.assertIn(plan['story_type'],MECHANICS)
            for t in (0,.8,5,10,14,17,21,25,28,31.9):
                im=draw(t)
                self.assertIsInstance(im,Image.Image)
                self.assertEqual(im.size,(360,640))
if __name__=='__main__':unittest.main()
