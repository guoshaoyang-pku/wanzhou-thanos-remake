# compare.py framesdir outdir frames... -> stacked ref (top) / render (bottom) jpgs + optional page
import sys,os
from PIL import Image,ImageDraw
fd,od=sys.argv[1],sys.argv[2]; fr=[int(x) for x in sys.argv[3:]]; os.makedirs(od,exist_ok=True)
for f in fr:
    r=Image.open('ref/f%04d.jpg'%f).resize((960,540)); p='%s/f%04d.png'%(fd,f)
    b=Image.open(p).convert('RGB') if os.path.exists(p) else Image.new('RGB',(960,540))
    S=Image.new('RGB',(960,1080)); S.paste(r,(0,0)); S.paste(b,(0,540)); d=ImageDraw.Draw(S)
    d.rectangle((0,0,140,18),fill=(0,0,0)); d.text((4,3),'REF f%d'%f,fill=(255,255,0)); d.rectangle((0,540,140,558),fill=(0,0,0)); d.text((4,543),'SEG6 f%d'%f,fill=(0,255,255))
    S.save('%s/cmp_f%04d.jpg'%(od,f),quality=85)
