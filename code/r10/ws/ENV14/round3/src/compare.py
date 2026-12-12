"""Local-only comparison and reproducible numerical verification."""
import json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
W=Path(__file__).resolve().parents[1]
frames=[0,60,105,248,278,331]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)
def y(a):return a@np.array([.2126,.7152,.0722],dtype=np.float32)
def summ(a,mask=None):
 yy=y(a)
 if mask is not None:
  yy=yy[mask];rgb=a[mask]
 else:rgb=a
 if not yy.size:return None
 return {'count':int(yy.size),'Y_med':round(float(np.median(yy)),2),'Y_p90':round(float(np.percentile(yy,90)),2),'Y_p95':round(float(np.percentile(yy,95)),2),'Y_std':round(float(yy.std()),2),'R_minus_B_med':round(float(np.median(rgb[...,0]-rgb[...,2])),2)}
def get(f):
 sh='A1' if f<106 else 'A4';local=f+1 if sh=='A1' else f-228
 return W/'render'/sh/f'f_{local:04}.png'
def erode(a):return a&np.roll(a,1,0)&np.roll(a,-1,0)&np.roll(a,1,1)&np.roll(a,-1,1)
m={}
for f in frames:
 paths=[W/'reference'/f'f{f:04}.png',W/'baseline'/f'f{f:04}.png',get(f)]
 ims=[Image.open(p).convert('RGB') for p in paths];assert all(im.size==(960,540) for im in ims)
 for order,title in [([0,2],'compare'),([0,1,2],'triplet')]:
  im=Image.new('RGB',(960*len(order),570),(15,15,15));d=ImageDraw.Draw(im)
  for j,i in enumerate(order):
   im.paste(ims[i],(960*j,30));d.text((960*j+10,8),['4K reference (local only)','ENV14 R1','ENV14 R2'][i]+f' | 4K f{f}',fill=(235,235,235))
  im.save(W/'compare'/f'{title}_f{f:04}.png',compress_level=3)
 mask=np.array(json.loads((W/'logs'/f'mask_{f:04}.json').read_text()))
 assert mask.shape==(180,320)
 sh=mask==3;edge=sh&(~np.roll(sh,1,0)|~np.roll(sh,1,1));face=erode(mask==2);chest=erode(mask==5);outer=edge&(~np.roll(mask>0,1,0)|~np.roll(mask>0,1,1))
 d={}
 for typ,im in zip(('reference','r1','r2'),ims):
  a=np.asarray(im,dtype=np.float32);small=a.reshape(180,3,320,3,3).mean((1,3))
  q={'dark_cloud_right_upper':summ(a[:130,-160:]),'cloud_slit_left_upper':summ(a[:180,:320]),'bottom':summ(a[440:]),'sky_white_fraction_left':float((y(a[:180,:320])>249).mean())}
  if typ!='reference':
   q.update({'face_front':summ(small,face),'chest_front':summ(small,chest),'shoulder_edge':summ(small,edge),'shoulder_core':summ(small,erode(sh)),'shoulder_outer_edge':summ(small,outer),'sword':summ(small,mask==4)})
  d[typ]=q
 d['face_ratio']=round(d['r2']['face_front']['Y_med']/d['r1']['face_front']['Y_med'],4)
 d['chest_ratio']=round(d['r2']['chest_front']['Y_med']/d['r1']['chest_front']['Y_med'],4)
 d['edge_p95_over_core']=round(d['r2']['shoulder_edge']['Y_p95']/d['r2']['shoulder_core']['Y_med'],3)
 m[str(f)]=d
ab={}
for sh,f in [('A1',60),('A4',278)]:
 a=read(get(f));mask=np.array(json.loads((W/'logs'/f'mask_{f:04}.json').read_text()));bg=np.repeat(np.repeat(mask==0,3,0),3,1)
 shoulder=mask==3;edge=shoulder&(~np.roll(shoulder,1,0)|~np.roll(shoulder,1,1));ab[sh]={}
 for tag in ('no_fire_volume','no_smoke','no_haze','no_rim'):
  b=read(W/'logs'/f'{sh}_{tag}.png');dy=y(a)-y(b);sel=bg&(np.max(np.abs(a-b),2)>8);r=sel[:,480:]
  e=y(a.reshape(180,3,320,3,3).mean((1,3)))[edge];e0=y(b.reshape(180,3,320,3,3).mean((1,3)))[edge]
  ab[sh][tag]={'changed_background_pixels':int(sel.sum()),'changed_right_pixels':int(r.sum()),'median_Y_delta_changed_background':round(float(np.median(dy[sel])),2) if sel.any() else None,'p95_edge_with':round(float(np.percentile(e,95)),2),'p95_edge_without':round(float(np.percentile(e0,95)),2)}
out={'frames':m,'ablations':ab}
(W/'logs'/'image-metrics.json').write_text(json.dumps(out,indent=2)+'\n')
for f,d in m.items():
 print(f,'dark Y',*[v['dark_cloud_right_upper']['Y_med'] for v in (d['reference'],d['r1'],d['r2'])],'slit p90',*[v['cloud_slit_left_upper']['Y_p90'] for v in (d['reference'],d['r1'],d['r2'])],'face',d['r1']['face_front']['Y_med'],d['r2']['face_front']['Y_med'],'chest',d['chest_ratio'],'edge',d['r1']['shoulder_edge']['Y_p95'],d['r2']['shoulder_edge']['Y_p95'])
print('ABLATION',json.dumps(ab))
