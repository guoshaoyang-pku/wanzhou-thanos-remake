"""Lay out source-rendered eye crops without retouching them."""
import hashlib,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
here=Path(__file__).resolve().parent
qa=here.parents[3]/'review/qa/look11/eyes'
font='/System/Library/Fonts/Hiragino Sans GB.ttc'
def face(n):return ImageFont.truetype(font,n)
images=[Image.open(qa/(n+'.png')).convert('RGB') for n in ('original','soft','clear')]
assert all(i.size==(352,344) for i in images)
canvas=Image.new('RGB',(1140,685),(23,27,30));pen=ImageDraw.Draw(canvas)
pen.text((24,14),'虹膜上缘的白带',font=face(28),fill=(241,244,246))
pen.text((24,56),'1:24.067  ·  4K 原生渲染  ·  同一帧、同一机位，十字星保持原亮度',font=face(16),fill=(173,189,191))
for i,(im,label) in enumerate(zip(images,['原始材质','白带减弱至 28%','白带关闭'])):
    x=24+370*i
    pen.text((x,100),label,font=face(20),fill=(236,241,243))
    canvas.paste(im,(x,136))
    canvas.paste(im.crop((88,124,264,207)).resize((352,166),Image.Resampling.NEAREST),(x,501))
canvas.save(qa/'comparison.png',compress_level=6)
patches={'wide_stroke':(128,185),'eyelid_haze':(105,190),'large_star_lower_lobe':(204,195),'small_star':(142,266)}
info={}
for name,(x,y) in patches.items():
    info[name]=[np.asarray(im)[y-2:y+3,x-2:x+3,:].mean((0,1)).round(1).tolist() for im in images]
(here/'verified.json').write_text(json.dumps({'frame60':5044,'scene_frame':2522,'crop_xywh':[1976,692,352,344],'eevee_taa_render_samples':64,'material_alpha':json.loads((here/'variants.json').read_text()),'mean_rgb_5px':info,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(qa.glob('*.png'))}},indent=1,ensure_ascii=False))
