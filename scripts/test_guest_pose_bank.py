"""No private assets needed for public unit test."""
import io,json,tempfile,zipfile
from pathlib import Path
from PIL import Image
from guest_pose_bank import GuestPoseBank,POSES
from guest_director import Film
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'test.zip';m={'pose_order':list(POSES),'characters':{'sonic':{}}}
 with zipfile.ZipFile(p,'w') as z:
  for pose in POSES:
   i=Image.new('RGBA',(25,40),(0,0,0,0));i.putpixel((12,12),(255,214,76,255))
   b=io.BytesIO();i.save(b,format='PNG')
   path='sonic/'+pose+'.png';z.writestr(path,b.getvalue());m['characters']['sonic'][pose]={'path':path,'width':25,'height':40}
  z.writestr('manifest.json',json.dumps(m))
 bank=GuestPoseBank(p);f=Film(bank,'sonic')
 assert set(k['pose'] for k in f.plan()['guest_pose_timeline'])==set(POSES)
 for t in (0,4.5,6.8,10.5,17.5,22.7,29.96):assert f.render(round(t*30)).size==(720,1280)
print('Guest pose and scene validation passed')
