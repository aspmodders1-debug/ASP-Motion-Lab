"""Render and verify nine working world stages/actors and camera fit cases."""
from pathlib import Path
import json,hashlib,math,sys
from PIL import Image,ImageDraw,ImageStat
from worldkit import world_frame,THEMES,W,H,F
from camera import Box,frame,apply
from treasure import hero_draw
from guest_joint_rig import draw_guest
from v6_character_catalog import draw_creature
C=Path(__file__).resolve().parent
def make(theme,t):
 im=world_frame(theme,t,77)
 hi=hero_draw(im,184,F,t,'IDLE','POINT',.5,1,weapon=False)
 gi=draw_guest(im,'doraemon',342,F,1,'IDLE','CHEER',.5,t,height=174)
 d=ImageDraw.Draw(im);draw_creature(d,475,F,t,'fox',1.1,face=-1)
 subjects=[Box(112,hi['head'][1]-45,247,F+8),Box(277,gi['head'][1]-48,412,F+9),Box(421,F-88,555,F+7)]
 crop,ok=frame(subjects,W,H,preferred_width=520,center_hint=(320,F-145))
 assert ok,theme
 return apply(im,subjects,preferred_width=520,center_hint=(320,F-145)),crop
def main():
 outs=[];s=Image.new('RGB',(240*3,426*3));d=ImageDraw.Draw(s)
 for i,theme in enumerate(THEMES):
  a,crop=make(theme,0.1);b,_=make(theme,1.3)
  assert a.size==(720,1280) and b.size==a.size
  assert a.tobytes()!=b.tobytes()
  sig=hashlib.sha256(a.tobytes()).hexdigest()
  outs.append({'theme':theme,'crop':crop,'size':list(a.size),'source_render_sha256':sig,'animated_frames_differ':True,'required_subjects_fit':True})
  a.convert('RGB').save(C/(theme+'-render.jpg'),quality=91)
  s.paste(a.resize((240,426)),(i%3*240,i//3*426));d.rectangle((i%3*240,i//3*426,i%3*240+240,i//3*426+21),fill='#16252d');d.text((i%3*240+6,i//3*426+3),theme,fill='white')
 # Stress test different positions and target widths. Subjects have to be physically within stage.
 tests=0
 for x in range(70,571,25):
  for y in range(310,850,50):
   for gap in [0,90,180]:
    b=[Box(x-45,y-140,x+45,y)]
    if x+gap+30<W:b.append(Box(x+gap-25,y-110,x+gap+30,y))
    crop,ok=frame(b,W,H,preferred_width=350,center_hint=(x,y))
    assert ok,(b,crop);tests+=1
 assert len({x['source_render_sha256'] for x in outs})==len(THEMES)
 s.save(C/'worlds-with-characters.jpg',quality=95)
 report={'world_render_samples':outs,'camera_fit_cases':tests,'quality_limit':'Actual human character recognition, earphone comfort, and viewer retention remain review questions, not measured by this test.'}
 (C/'world-camera-qa.json').write_text(json.dumps(report,indent=2))
 print(len(outs),'distinct worlds;',tests,'camera containment tests passed')
if __name__=='__main__':main()
