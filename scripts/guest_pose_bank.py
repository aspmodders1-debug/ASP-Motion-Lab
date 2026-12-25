"""Private reference-sheet pose renderer. Never bundles user image assets."""
from pathlib import Path
import io,json,zipfile,math
from PIL import Image,ImageOps
POSES=('IDLE','WALK','RUN','JUMP','SLIDE','CLIMB','ATTACK','TALK')
SIGNATURES={'sonic':'blue spin dash','spongebob':'foam-glove karate chop','tom':'wooden mallet','naruto':'blue energy sphere','goku':'blue energy beam','pikachu':'lightning bolts','oggy':'fly swatter','shinchan':'karate kick','ben10':'glowing watch','doraemon':'air cannon/mallet','motu':'energy punch','patlu':'wooden stick','chhota_bheem':'golden shockwave punch'}
class GuestPoseBank:
 def __init__(self,path):
  self.images={};self.metrics={}
  with zipfile.ZipFile(path) as z:
   if sum(x.file_size for x in z.infolist())>75_000_000:raise ValueError('Private pose bank too large')
   m=json.loads(z.read('manifest.json'));self.names=tuple(m['characters'])
   if set(m['pose_order'])!=set(POSES):raise ValueError('Invalid pose order')
   for name,poses in m['characters'].items():
    if name not in SIGNATURES or set(poses)!=set(POSES):raise ValueError('Unknown guest or missing pose')
    for p,item in poses.items():
     if item['path']!=f'{name}/{p}.png':raise ValueError('Invalid asset path')
     im=Image.open(io.BytesIO(z.read(item['path']))).convert('RGBA')
     if im.size!=(item['width'],item['height']) or max(im.size)>800:raise ValueError('Invalid dimensions')
     self.images[(name,p)]=im
    self.metrics[name]=self.images[name,'IDLE'].height
 def draw(self,im,name,pose,x,y,face=1,standing_height=120,tilt=0):
  if name not in self.names:raise ValueError(f'Missing private reference sheet: {name}')
  if pose not in POSES:raise ValueError(f'Invalid pose {pose}')
  src=self.images[name,pose];s=standing_height/self.metrics[name]
  sprite=src.resize((round(src.width*s),round(src.height*s)),Image.Resampling.LANCZOS)
  if face<0:sprite=ImageOps.mirror(sprite)
  if tilt:sprite=sprite.rotate(tilt,resample=Image.Resampling.BICUBIC,expand=True)
  im.paste(sprite,(round(x-sprite.width/2),round(y-sprite.height)),sprite)
