import sys,os
from PIL import Image,ImageDraw
# sheet.py out.jpg start end step [cols] [dir]
out,a,b,s=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]); cols=int(sys.argv[5]) if len(sys.argv)>5 else 6
d=sys.argv[6] if len(sys.argv)>6 else 'ref'
fr=list(range(a,b+1,s)); W,H=320,180; rows=(len(fr)+cols-1)//cols
S=Image.new('RGB',(W*cols,H*rows))
for i,f in enumerate(fr):
    p='%s/f%04d.jpg'%(d,f)
    if not os.path.exists(p): continue
    im=Image.open(p).resize((W,H)); dr=ImageDraw.Draw(im); dr.rectangle((0,0,52,14),fill=(0,0,0)); dr.text((2,1),str(f),fill=(255,255,0))
    S.paste(im,((i%cols)*W,(i//cols)*H))
S.save(out,quality=85)
