import sys
from PIL import Image, ImageDraw
src,out=sys.argv[1],sys.argv[2]
im=Image.open(src).convert('RGB').resize((1920,1080)); d=ImageDraw.Draw(im)
for x in range(0,1920,120): d.line([(x,0),(x,1080)],fill=(0,255,0)); d.text((x+3,3),str(x),fill=(0,255,0))
for y in range(0,1080,120): d.line([(0,y),(1920,y)],fill=(0,255,0)); d.text((3,y+3),str(y),fill=(0,255,0))
im.resize((1280,720)).save(out,quality=85)
