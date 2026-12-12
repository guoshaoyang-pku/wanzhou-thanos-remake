"""Only local QA; original source pixels never used in scene or render."""
import json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
W=Path(__file__).resolve().parents[1]
frames=[0,60,105,248,278,331]
def y(a):return np.asarray(a,dtype=np.float32)@np.array([.2126,.7152,.0722],dtype=np.float32)
def read(p):return np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)
def summ(a,mask=None):
 yy=y(a)
 if mask is not None:
  if not mask.any():return None
  yy=yy[mask];rgb=a[mask]
 else:rgb=a
 return {'Y_med':round(float(np.median(yy)),2),'Y_p95':round(float(np.percentile(yy,95)),2),'Y_std':round(float(np.std(yy)),2),'R_minus_B_med':round(float(np.median(rgb[...,0]-rgb[...,2])),2)}
def get(f):
 sh='A1' if f<106 else 'A4';local=f+1 if sh=='A1' else f-228
 return W/'render'/sh/f'f_{local:04}.png'
def nbh(a,dy,dx):
 b=np.zeros_like(a);b[max(0,dy):min(a.shape[0],a.shape[0]+dy),max(0,dx):min(a.shape[1],a.shape[1]+dx)]=a[max(0,-dy):min(a.shape[0],a.shape[0]-dy),max(0,-dx):min(a.shape[1],a.shape[1]-dx)]
 return b
metrics={}
for f in frames:
 paths=[W/'reference'/f'f{f:04}.png',W/'baseline'/f'f{f:04}.png',get(f)]
 ims=[Image.open(p).convert('RGB') for p in paths];assert all(im.size==(960,540) for im in ims)
 for order,title in [([0,2],'compare'),([0,1,2],'triplet')]:
  im=Image.new('RGB',(960*len(order),570),(15,15,15));draw=ImageDraw.Draw(im)
  for j,i in enumerate(order):
   im.paste(ims[i],(960*j,30));draw.text((960*j+10,8),['4K reference (local only)','TITAN baseline','ENV14 candidate'][i]+f' | 4K f{f}',fill=(235,235,235))
  im.save(W/'compare'/f'{title}_f{f:04}.png',compress_level=3)
 mask=np.asarray(json.loads((W/'logs'/f'mask_{f:04}.json').read_text()))
 actor=mask>0;allneighbors=actor.copy()
 for dy,dx in [(1,0),(-1,0),(0,1),(0,-1)]:allneighbors&=nbh(actor,dy,dx)
 # Edge points in actor mask whose upper or left neighboring ray hits background.
 rim=actor&(~nbh(actor,1,0)|~nbh(actor,0,1))
 core=allneighbors.copy()
 for dy,dx in [(2,0),(-2,0),(0,2),(0,-2)]:core&=nbh(actor,dy,dx)
 res={}
 for label,im in zip(['reference','baseline','env14'],ims):
  a=np.asarray(im,dtype=np.float32)
  d={ 'upper_left':summ(a[:130,:160]),'upper_right':summ(a[:130,-160:]),'sky_middle':summ(a[:90,320:640]),'bottom':summ(a[440:])}
  if label!='reference':
   small=a.reshape(90,6,160,6,3).mean((1,3))
   d.update({'actor_mask_blocks':int(actor.sum()),'upper_left_actor_rim_blocks':int(rim.sum()),'actor_rim':summ(small,rim),'actor_core':summ(small,core),'face':summ(small,mask==2),'armor_shell':summ(small,mask==3),'blade':summ(small,mask==4)})
  res[label]=d
 metrics[str(f)]=res
# A/B isolate actual render contribution of smoke/fire/dust, away from source pixels.
ab={}
for sh,f in [('A1',60),('A4',278)]:
 a=read(get(f));yy=y(a)
 ab[sh]={}
 for tag in ('no_smoke','no_fire','no_haze'):
  b=read(W/'logs'/f'{sh}_{tag}.png');dy=yy-y(b);rgb=np.max(np.abs(a-b),axis=2)
  # Local background difference, excluding actor geometry and top 20px.
  mask=np.asarray(json.loads((W/'logs'/f'mask_{f:04}.json').read_text()))
  bg=np.repeat(np.repeat(mask==0,6,0),6,1);bg[:20]=False
  changed=bg&(rgb>8)
  right=changed.copy();right[:,:480]=False
  ab[sh][tag]={'background_pixels_delta_rgb_gt8':int(changed.sum()),'right_half_pixels_delta_rgb_gt8':int(right.sum()),'delta_Y_median_changed':round(float(np.median(dy[changed])),2) if changed.any() else None,'delta_Y_p05_changed':round(float(np.percentile(dy[changed],5)),2) if changed.any() else None,'delta_Y_p95_changed':round(float(np.percentile(dy[changed],95)),2) if changed.any() else None}
result={'frames':metrics,'ablation':ab}
(W/'logs'/'image-metrics.json').write_text(json.dumps(result,indent=2)+'\n')
for f,d in metrics.items():
 def fmt(k):return ' '.join(str(d[v][k]['Y_med']) for v in ('reference','baseline','env14'))
 print(f, 'L',fmt('upper_left'),'R',fmt('upper_right'),'bottom',fmt('bottom'), 'RIM/CORE baseline', [d['baseline'][k]['Y_med'] if d['baseline'][k] else None for k in ['actor_rim','actor_core']], 'new',[d['env14'][k]['Y_med'] if d['env14'][k] else None for k in ['actor_rim','actor_core']], 'face baseline/new',[(d[v]['face'] or {}).get('Y_med') for v in ['baseline','env14']])
print('AB',json.dumps(ab))
