import sys
from PIL import Image,ImageDraw
# grid.py out.jpg img1 img2 ...  -> 10% grid overlays, 2 per row
ims=sys.argv[2:];W,H=640,360;cols=2;rows=(len(ims)+1)//2
S=Image.new('RGB',(W*cols,H*rows))
for i,p in enumerate(ims):
    im=Image.open(p).convert('RGB').resize((W,H));d=ImageDraw.Draw(im)
    for k in range(1,10):
        d.line((k*W//10,0,k*W//10,H),fill=(0,255,0) if k!=5 else (255,0,0));d.line((0,k*H//10,W,k*H//10),fill=(0,255,0) if k!=5 else (255,0,0))
    d.text((3,3),p.split('/')[-1],fill=(255,255,0))
    S.paste(im,((i%cols)*W,(i//cols)*H))
S.save(sys.argv[1],quality=85)
