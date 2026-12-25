from PIL import Image,ImageChops
from guest_joint_rig import draw_guest,DESIGNS,POSE
from guest_story import StoryFilm,STORIES
for name in DESIGNS:
 for p in POSE:
  a=Image.new('RGB',(300,300),'#40555f');b=a.copy()
  draw_guest(a,name,150,250,1,p,p,0,.1,140)
  draw_guest(b,name,150,250,1,p,p,0,.45,140)
  assert ImageChops.difference(a,b).getbbox(),(name,p)
for genre in STORIES:
 for name in DESIGNS:
  f=StoryFilm(name,genre)
  for t in (0,6,12,18,24,29.9):assert f.render(round(t*30)).size==(720,1280)
print('nine rigs and five non-combat genres validated')
