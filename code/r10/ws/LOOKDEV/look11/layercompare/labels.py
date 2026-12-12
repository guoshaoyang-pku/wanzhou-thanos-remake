"""Rasterize the Chinese labels without distributing any fonts."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
here=Path(__file__).parent
destination=Path(sys.argv[1]);destination.mkdir(parents=True,exist_ok=True)
zh='/System/Library/Fonts/Hiragino Sans GB.ttc';en='/System/Library/Fonts/Supplemental/Arial.ttf'
def font(sz,bold=False):
    return ImageFont.truetype(zh,sz,index=int(bold))
for case in json.loads((here/'cases.json').read_text()):
    img=Image.new('RGB',(1920,1080),(19,23,27));draw=ImageDraw.Draw(img)
    draw.text((510,31),'LOOK11    /    4K DLAA',font=ImageFont.truetype(en,28),fill=(156,193,200))
    draw.text((505,76),case['title'],font=font(54,True),fill=(246,247,247))
    draw.text((510,160),'上排按原片 1:1 取样，下排仅将同一区域的中心放大 2 倍。',font=font(26),fill=(224,228,230))
    draw.text((510,211),'六栏同步半速播放，关键帧停留 2 秒。',font=font(23),fill=(173,182,190))
    draw.line((12,291,1908,291),fill=(60,72,79),width=1)
    for i in range(6):
        x=5+320*i
        draw.text((x+8,306), '0 层 · 原生' if i==0 else f'{i} 层 DLAA',font=font(27,True),fill=(236,239,241))
    draw.text((12,693),'2× 细节',font=font(23,True),fill=(174,200,207))
    draw.text((182,694),'最近邻放大',font=font(22),fill=(166,177,184))
    img.save(destination/('panel-'+case['slug']+'.png'))
