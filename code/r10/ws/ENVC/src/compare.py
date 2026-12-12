# python3 src/compare.py  (run in ENVC) -> compare/<shot>.jpg side-by-side pages + logs/compare_stats.json
# Source frames reference/src/s_####.png are local-only (never rendered into the scene).
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
SHOTS={'A_f487-562':[492,505,520,538,552,560],'B_f563-587':[565,575,585],'C_f588-701':[600,620,640,660,690,700],
 'C_FX_f666-697':[666,668,671,675,680,693,695],'D_f702-706':[702,704,706],'E_f707-729':[710,718,728]}
W,H=480,270;stats={}
def load(p):return Image.open(p).convert('RGB')
def luma(a):return a[...,0]*.2126+a[...,1]*.7152+a[...,2]*.0722
Path('compare').mkdir(exist_ok=True)
for name,fs in SHOTS.items():
 img=Image.new('RGB',(W*2,H*len(fs)));d=ImageDraw.Draw(img)
 for i,f in enumerate(fs):
  img.paste(load(f'reference/src/s_{f:04d}.png').resize((W,H)),(0,i*H));img.paste(load(f'render/f_{f:04d}.png').resize((W,H)),(W,i*H))
  d.text((6,i*H+4),f'SOURCE f{f}',fill=(255,255,0));d.text((W+6,i*H+4),f'ENVC f{f}',fill=(255,255,0))
 img.save(f'compare/{name}.jpg',quality=88)
# per-shot luma stats over every frame of each shot
ranges={'A':(487,562),'B':(563,587),'C':(588,665),'D':(702,706),'E':(707,729)}
for k,(a,b) in ranges.items():
 rows=[]
 for f in range(a,b+1):
  s=luma(np.asarray(load(f'reference/src/s_{f:04d}.png').resize((160,90)),float));n=luma(np.asarray(load(f'render/f_{f:04d}.png').resize((160,90)),float))
  rows.append((s.mean(),n.mean(),s[:30].mean(),n[:30].mean(),s[60:].mean(),n[60:].mean(),s.std(),n.std()))
 r=np.array(rows).mean(0);stats[k]={'src_mean':r[0],'new_mean':r[1],'src_top_third':r[2],'new_top_third':r[3],'src_bottom_third':r[4],'new_bottom_third':r[5],'src_std':r[6],'new_std':r[7]}
 stats[k]={x:round(float(y),1) for x,y in stats[k].items()}
fx={}
for f in [666,667,668,669,670,671,672,679,680,681,693,694,695,696,697]:
 n=np.asarray(load(f'render/f_{f:04d}.png').resize((160,90)),float);s=np.asarray(load(f'reference/src/s_{f:04d}.png').resize((160,90)),float)
 fx[f]={'src_rgb':[round(float(x),1) for x in s.reshape(-1,3).mean(0)],'new_rgb':[round(float(x),1) for x in n.reshape(-1,3).mean(0)]}
json.dump({'luma_by_shot':stats,'fx_frames_mean_rgb':fx},open('logs/compare_stats.json','w'),indent=1)
print(json.dumps(stats,indent=1))
