# python3 src/measure.py  -> witness/measure.json : camera/image motion (phase correlation) per C beat, source vs R5,
# plus framing (anchor uv and Thanos head-to-pelvis span) from witness/camera_solve.json vs source read-off targets.
import numpy as np,json
from PIL import Image
def g(p):return np.asarray(Image.open(p).convert('L').resize((320,180)),np.float32)
def pc(a,b):
 w=np.hanning(320)[None,:]*np.hanning(180)[:,None];A=np.fft.fft2(a*w);B=np.fft.fft2(b*w);R=A*np.conj(B);R/=np.abs(R)+1e-9
 r=np.fft.ifft2(R).real;y,x=np.unravel_index(np.argmax(r),r.shape)
 def sub(c,m,n):   # parabolic sub-pixel refinement
  l=r[(y,(x-1)%n)] if m=='x' else r[((y-1)%n,x)];c0=r[y,x];rr=r[(y,(x+1)%n)] if m=='x' else r[((y+1)%n,x)]
  den=l-2*c0+rr;return c+(.5*(l-rr)/den if abs(den)>1e-9 else 0)
 X=sub(x,'x',320);Y=sub(y,'y',180)
 if X>160:X-=320
 if Y>90:Y-=180
 return X,Y
BEATS=[('C1 crouch run',588,597),('C2 sprint push-in',598,606),('C3 contact',607,627),('C4 bind',628,665),('C6 apart',681,701)]
out={'beats':[]}
for name,a,b in BEATS:
 res={}
 for tag,fmt in [('source','reference/src/s_%04d.png'),('R5','render/f_%04d.png')]:
  sp=[];ms=[]
  for f in range(a,b):
   A=g(fmt%f);B=g(fmt%(f+1));x,y=pc(B,A);sp.append(np.hypot(x,y)/320*100*30);ms.append(float(np.abs(A-B).mean()))
  res[tag]={'median_shift_pct_width_per_s':float(np.median(sp)),'mean_shift_pct_width_per_s':float(np.mean(sp)),'mean_abs_frame_diff':float(np.mean(ms))}
 r=res['R5']['mean_shift_pct_width_per_s'];s=res['source']['mean_shift_pct_width_per_s']
 res['ratio_R5_over_source']=r/s if s>1e-6 else None
 out['beats'].append({'beat':name,'f':[a,b],**res})
cam=json.load(open('witness/camera_solve.json'))
fr=[]
for row in cam:
 if row['f'] in (588,596,600,604,606,612,617,627,640,652,665,681,686,690,698,701):
  sp_t=row['thanos_pelvis_target'][1]-row['thanos_target'][1];sp_r=row['thanos_pelvis_uv'][1]-row['thanos_head_uv'][1]
  fr.append({'f':row['f'],'her_head_uv':row['her_head_uv'],'her_head_src':row['her_target'],'thanos_head_uv':row['thanos_head_uv'],'thanos_head_src':row['thanos_target'],
   'thanos_head_to_pelvis_span_R5':sp_r,'span_src':sp_t,'span_ratio':sp_r/sp_t,'her_head_to_hips_R5':row['her_hips_uv'][1]-row['her_head_uv'][1],'her_head_to_hips_src':row['her_hips_target'][1]-row['her_target'][1]})
for x in fr:x['her_span_ratio']=x['her_head_to_hips_R5']/x['her_head_to_hips_src']
out['framing']=fr
json.dump(out,open('witness/measure.json','w'),indent=1)
for b in out['beats']:print(b['beat'],b['f'],'src mean %.1f'%b['source']['mean_shift_pct_width_per_s'],'R5 mean %.1f'%b['R5']['mean_shift_pct_width_per_s'],'| median %.1f / %.1f'%(b['source']['median_shift_pct_width_per_s'],b['R5']['median_shift_pct_width_per_s']),'ratio',None if b['ratio_R5_over_source'] is None else round(b['ratio_R5_over_source'],2))
for x in fr:print(x['f'],'Thanos span ratio %.2f'%x['span_ratio'],'her span ratio %.2f'%x['her_span_ratio'],'headH',[round(v,2) for v in x['her_head_uv']],x['her_head_src'],'headT',[round(v,2) for v in x['thanos_head_uv']],x['thanos_head_src'])
