# python3 sheet.py out.jpg renderdir prefix f1 f2 ...  -> rows: [source | render], 480x270 each
import sys
from PIL import Image,ImageDraw
out,rd,pre=sys.argv[1:4];fs=[int(x) for x in sys.argv[4:]]
W,H=480,270;img=Image.new('RGB',(W*2,H*len(fs)))
for i,f in enumerate(fs):
  a=Image.open(f'reference/src/s_{f:04d}.png').resize((W,H));img.paste(a,(0,i*H))
  try:b=Image.open(f'{rd}/{pre}{f:04d}.png').convert('RGB').resize((W,H));img.paste(b,(W,i*H))
  except Exception as e:pass
  d=ImageDraw.Draw(img);d.text((6,i*H+4),f'SRC f{f}',fill=(255,255,0));d.text((W+6,i*H+4),f'NEW f{f}',fill=(255,255,0))
img.save(out,quality=88)
