from v6_meaningful import make,FPS,TEMPLATES
from PIL import ImageChops
import zipfile
from pathlib import Path
def main():
    asset=Path(__file__).resolve().parents[1]/'assets'
    with zipfile.ZipFile(asset/'v4-sfx.zip') as z:
        names={Path(n).stem for n in z.namelist() if n.endswith('.ogg')}
    names|={p.stem for p in (asset/'sfx').glob('*.ogg')}
    lessons=set();worlds=set()
    for n in range(1,13):
        m,f=make(77,n,'daily')
        assert m['version']=='6.1' and 'voxel perspective' in m['visuals']
        assert m['frames']==38*FPS and m['duration_seconds']==38
        assert m['cause_and_effect'] and m['lesson']
        assert all(0<=x['time']<38 and x['name'] in names for x in m['sound_cues'])
        lessons.add(m['lesson']);worlds.add(m['world'])
        if n<=3:
            prev=None
            for sec in [0,5,9,17,23,27,31,36]:
                im=f(sec*FPS)
                assert im.size==(720,1280)
                assert len(im.getcolors(720*1280))>500, "Texture and shading details missing"
                if prev: assert ImageChops.difference(im,prev).getbbox()
                prev=im
    assert len(lessons)==3
    assert len(worlds)>=9
    print('V6.1: all three distinct choreographies, sampled frame motion, 12 episode variants, Foley assets verified')
if __name__=='__main__':main()
