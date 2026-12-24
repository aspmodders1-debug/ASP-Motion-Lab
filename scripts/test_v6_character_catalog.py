"""Smoke test and optional contact sheets for all original catalog assets."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops
from v6_character_catalog import CREATURES,PROPS,draw_creature,draw_prop

def canvas():
    im=Image.new("RGB",(320,260),(242,232,212))
    d=ImageDraw.Draw(im)
    return im,d

def check():
    count=0
    for names,render in ((CREATURES,draw_creature),(PROPS,draw_prop)):
        assert len(set(names))==len(names)
        for name in names:
            im,d=canvas();base=im.copy()
            render(d,160,215,0.25,name,scale=.95,face=1)
            bbox=ImageChops.difference(im,base).getbbox()
            assert bbox and bbox[0]>0 and bbox[1]>0 and bbox[2]<320 and bbox[3]<260,(name,bbox)
            im2,d2=canvas();render(d2,160,215,1.75,name,scale=.95,face=-1)
            assert ImageChops.difference(im2,base).getbbox(),name
            im3,d3=canvas()
            if render is draw_creature:render(d3,160,215,1.75,name,scale=.95,face=1,moving=True)
            else:render(d3,160,215,1.75,name,scale=.95,state=True)
            assert ImageChops.difference(im3,base).getbbox(),name
            count+=1
    for name in ("bee","bat","dragon","squid","fox","horse"):
        a,da=canvas();b,db=canvas()
        draw_creature(da,160,215,0.13,name,moving=True)
        draw_creature(db,160,215,.43,name,moving=True)
        assert ImageChops.difference(a,b).getbbox(),name
    print(f"PASS: {len(CREATURES)} creatures + {len(PROPS)} props; {count*3} asset frames, both facings and variants.")

def sheet(names,render,out,title):
    cols=5 if render is draw_creature else 6
    cw,ch=236,205
    rows=(len(names)+cols-1)//cols
    im=Image.new("RGB",(cols*cw,rows*ch+58),(23,40,47))
    d=ImageDraw.Draw(im)
    try:
        titlefont=ImageFont.truetype("DejaVuSans-Bold.ttf",26)
        small=ImageFont.truetype("DejaVuSans-Bold.ttf",13)
    except OSError:
        titlefont=small=ImageFont.load_default()
    d.text((18,15),title,font=titlefont,fill=(255,233,190))
    for i,name in enumerate(names):
        col,row=i%cols,i//cols;x0=col*cw;y0=58+row*ch
        d.rounded_rectangle((x0+5,y0+4,x0+cw-5,y0+ch-5),radius=7,fill=(233,227,208),outline=(143,164,148),width=2)
        # Lit stage behind asset, no borrowed game texture.
        d.rectangle((x0+7,y0+ch-40,x0+cw-7,y0+ch-28),fill=(159,176,142))
        d.ellipse((x0+35,y0+ch-46,x0+cw-35,y0+ch-30),fill=(144,153,132))
        scale=.78 if name in ("tall_watcher","tree","forest_mage") else .92 if name in ("golem","block_explorer","block_farmer","merchant","armored_guard","dragon") else 1.08
        render(d,x0+cw/2,y0+ch-37,.47,name,scale=scale)
        d.rectangle((x0+7,y0+ch-27,x0+cw-7,y0+ch-7),fill=(46,67,68))
        label=name.replace("_"," ").title(); bb=d.textbbox((0,0),label,font=small)
        d.text((x0+(cw-bb[2])/2,y0+ch-24),label,font=small,fill=(249,241,216))
    im.save(out,quality=94,optimize=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path)
    a=p.parse_args();check()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=True)
        sheet(CREATURES,draw_creature,a.out/"original-voxel-characters.jpg",f"ASP Motion Lab | {len(CREATURES)} original supporting characters")
        sheet(PROPS,draw_prop,a.out/"original-voxel-props.jpg",f"ASP Motion Lab | {len(PROPS)} original scene props & materials")
