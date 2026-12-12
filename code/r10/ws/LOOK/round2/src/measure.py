from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,json,sys
w=Path(__file__).resolve().parents[1];old=w.parent
prior=json.loads((old/'logs/roi.json').read_text())
stage=sys.argv[1] if len(sys.argv)>1 else 'samples'
def stats(a,b):
 x0,y0,x1,y1=b;p=a[y0:y1,x0:x1];y=p@np.array([.2126,.7152,.0722])
 return dict(Ymedian=round(float(np.median(y)),2),Ymean=round(float(y.mean()),2),Ystd=round(float(y.std()),2),rgb=[round(float(v),2) for v in p.mean(axis=(0,1))],RminusB=round(float((p[:,:,0]-p[:,:,2]).mean()),2),Yp95=round(float(np.quantile(y,.95)),2),white_pct=round(float((np.min(p,axis=2)>235).mean()*100),2))
out={}
for f,shot,k in [(120,'A2',15),(200,'A3',47)]:
 cand=w/'render'/shot/f'f_{k:04d}.png' if stage=='render' else w/'samples'/f'{shot}_{k:04d}.png'
 if not cand.exists():continue
 paths={'ref':old/'refs'/f'f{f}.png','r10v3':old/'refs'/f'old{f}.png','round1':old/'render'/('A3v3' if shot=='A3' else 'A2')/f'f_{k:04d}.png','round2':cand}
 # Four-column sheet at 960px each; all locally held.
 sheet=Image.new('RGB',(960*4,568),'#181818');d=ImageDraw.Draw(sheet);out[str(f)]={}
 for i,(label,p) in enumerate(paths.items()):
  im=Image.open(p).convert('RGB');a=np.array(im,dtype=float)
  boxes=prior[str(f)]['ref' if label=='ref' else 'old' if label=='r10v3' else 'look']['roi_boxes']
  out[str(f)][label]={name:stats(a,box) for name,box in boxes.items()};out[str(f)][label]['roi_boxes']=boxes
  sheet.paste(im,(i*960,28));d.text((i*960+8,7),f'f{f} {label}',fill='white')
 sheet.save(w/f'compare_f{f}.jpg',quality=94)
(w/'logs'/f'roi-{stage}.json').write_text(json.dumps(out,indent=2))
for f,vals in out.items():
 for key in vals['ref']:
  if key=='roi_boxes':continue
  print(f,key,[(label,vals[label][key]['Ymedian'],vals[label][key]['RminusB'],vals[label][key]['Ystd']) for label in vals])
