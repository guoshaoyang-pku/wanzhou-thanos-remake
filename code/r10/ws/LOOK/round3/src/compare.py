from PIL import Image,ImageDraw
import json
from pathlib import Path
w=Path(__file__).resolve().parents[1];p=w.parent/'round2'
all=Image.new('RGB',(1440,1128),'#171717');d=ImageDraw.Draw(all)
for i,f in enumerate([170,185,200,225]):
 sheet=Image.new('RGB',(960*3,568),'#181818');dr=ImageDraw.Draw(sheet)
 for j,(label,file) in enumerate([('4K reference',w/'refs'/f'f{f}.png'),('LOOK R2',p/'render/A3'/f'f_{f-153:04d}.png'),('LOOK R3',w/'render/A3'/f'f_{f-153:04d}.png')]):
  im=Image.open(file).convert('RGB');sheet.paste(im,(j*960,28));dr.text((j*960+8,6),f'f{f} {label}',fill='white');all.paste(im.resize((480,270)),(j*480,i*282+12));d.text((j*480+5,i*282),f'f{f} {label}',fill='white')
 sheet.save(w/f'compare_f{f}.jpg',quality=94)
all.save(w/'compare_all.jpg',quality=93)
