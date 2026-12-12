"""Match the submitted still (tick 5543) to the old 4.8s cut and to the new master."""
from PIL import Image,ImageFont,ImageDraw
from compare import DEST
import sys
from pathlib import Path

def pair(old,new):
    w,h=960,540
    out=Image.new('RGB',(2*w+4,h+66),'#14181e')
    font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',25)
    clock=ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc',22)
    for i,(p,label) in enumerate(((old,'上一版'),(new,'修正后'))):
        im=Image.open(p).convert('RGB')
        x=i*(w+4)
        out.paste(im.resize((w,h),Image.Resampling.LANCZOS),(x,66))
        d=ImageDraw.Draw(out)
        d.text((x+24,35),label,font=font,fill=('#e3e8ed','#ffce8c')[i],anchor='lm')
        d.text((x+w-24,35),'01:32.383     /     5543',font=clock,fill='#bdc7d0',anchor='rm')
        if i:im.save(DEST/'alignment/5543.jpg',quality=96,subsampling=0)
    out.save(DEST/'alignment/shot-5543.jpg', quality=96,subsampling=0)
if __name__=='__main__':pair(*sys.argv[1:])
