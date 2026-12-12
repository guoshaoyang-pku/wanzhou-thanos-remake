from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json
w=Path(__file__).resolve().parents[1]
rois={120:{'sky_left':(5,5,77,80),'sky_mid':(500,10,670,100),'ground_left':(5,430,75,485),'ground_center':(480,395,640,445),'midgap':(475,232,650,265),'titan_chest':(548,298,602,328)},200:{'sky_right':(735,0,825,42),'mid_bg':(775,158,925,250),'ground_right':(775,390,925,450)}}
face={'ref':(272,248,316,277),'old':(190,210,220,229),'look':(190,210,220,229)}
legs={'ref':(348,242,369,299),'old':(354,242,374,291),'look':(354,242,374,291)}
def stats(a,box):
 x0,y0,x1,y1=box; p=a[y0:y1,x0:x1]; y=p@np.array([.2126,.7152,.0722])
 return dict(Ymedian=round(float(np.median(y)),2),Ymean=round(float(y.mean()),2),Ystd=round(float(y.std()),2),rgb=[round(float(v),2) for v in p.mean(axis=(0,1))],RminusB=round(float((p[:,:,0]-p[:,:,2]).mean()),2))
metrics={}
for f,shot,k in [(120,'A2',15),(200,'A3',47)]:
 cand=w/'render'/('A3v3' if shot=='A3' else shot)/f'f_{k:04d}.png'
 if not cand.exists():cand=w/'samples'/f'{shot}_{k:04d}.png'
 paths={'ref':w/'refs'/f'f{f}.png','old':w/'refs'/f'old{f}.png','look':cand}
 metrics[str(f)]={}
 sheet=Image.new('RGB',(960*3,568),'#181818')
 d=ImageDraw.Draw(sheet)
 for i,(label,p) in enumerate(paths.items()):
  im=Image.open(p).convert('RGB');a=np.array(im,dtype=float)
  boxes=dict(rois[f]);boxes['face_cheek' if f==200 else 'leg_skin']=(face if f==200 else legs)[label]
  metrics[str(f)][label]={name:stats(a,box) for name,box in boxes.items()}
  metrics[str(f)][label]['roi_boxes']=boxes
  sheet.paste(im,(i*960,28));d.text((i*960+8,7),f'{f} {label}',fill='white')
 sheet.save(w/f'compare_f{f}.jpg',quality=94)
(w/'logs'/'roi.json').write_text(json.dumps(metrics,indent=2))
print(json.dumps(metrics))
