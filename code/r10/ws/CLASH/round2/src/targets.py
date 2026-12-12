import json,csv,math,subprocess,statistics
from pathlib import Path
import numpy as np
W=Path.cwd();fs=sorted(set(range(487,730,6))|{539,540,562,563,587,588,607,729}); H=270;X=480
def curve(f,ps):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:return x+(y-x)*(f-a)/(b-a)
 return ps[-1][1]
def pgm(path):
 if not path.exists():return None
 b=path.read_bytes();hdr=b.split(b'\n',3);return np.frombuffer(hdr[-1],np.uint8).reshape(H,X)>127
def bounds(m):
 y,x=np.where(m)
 if len(x)<30:return None
 return [float(x.min()/X),float(y.min()/H),float((x.max()+1)/X),float((y.max()+1)/H)]
def estimate_line(rgb,m,expected):
 # Hough candidate on actual local image gradient. It is a cue, not a semantic weapon detector.
 a=rgb.astype(float).mean(2);dy,dx=np.gradient(a);mag=np.hypot(dx,dy)
 m=np.ones((H,X),bool) if m is None else m
 cand=(mag>24)&m
 yy,xx=np.where(cand);ww=mag[yy,xx]
 if len(xx)<40:return None
 if len(xx)>6000:
  ix=np.argsort(ww)[-6000:];yy,xx,ww=yy[ix],xx[ix],ww[ix]
 best=None
 for angle in range(-85,91,5):
  # angle from screen horizontal (up positive)
  dist=abs((angle-expected+90)%180-90)
  if dist>40:continue
  ang=math.radians(angle);norm=-xx*math.sin(-ang)+yy*math.cos(-ang)
  ri=np.floor((norm+600)/2).astype(int)
  hh=np.bincount(ri,weights=ww,minlength=600);ii=int(hh.argmax())
  good=abs(norm-(ii*2-599))<=2.3
  if good.sum()<12:continue
  ax=xx[good]*math.cos(-ang)+yy[good]*math.sin(-ang);span=float(np.quantile(ax,.95)-np.quantile(ax,.05));score=float(hh[ii])*min(1,span/70)
  if best is None or score>best[0]:best=(score,angle,span,int(good.sum()))
 return None if best is None else {'angle_deg':best[1],'support_span_px':round(best[2],1),'edge_samples':best[3],'semantic_confirmed':False}
rows=[];raw=[]
maskrows={int(x['file'][2:5])-1:x for x in map(json.loads,(W/'witness/source_masks.jsonl').read_text().splitlines())}
for i,f in enumerate(fs):
 row=maskrows.get(i,{'instances':[],'poses':[]});instances=row['instances'];rgb=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(W/'reference/frames'/f'q_{i+1:03}.png'),'-pix_fmt','rgb24','-f','rawvideo','pipe:1']),np.uint8).reshape(H,X,3)
 m=None;bx=None;role='hero';confidence='LOW';source_h=None;source_u=None;source_v=None
 if instances:
  first=max(instances,key=lambda x:x['n']);m=pgm(W/'reference/masks'/f'q_{i+1:03}_mask{first["id"]}.pgm');bx=first.get('bbox')
  if bx:
   source_h=bx[3]-bx[1];source_u=(bx[0]+bx[2])/2;source_v=(bx[1]+bx[3])/2
 # source-derived body target (explicitly separate reliable single actor mask vs ambiguous FX)
 if f<563:
  shot='A';camh=curve(f,[(487,.65),(529,.78),(535,.78),(547,.7),(562,.65)])
  if f==487:
   confidence='LOW';role='distant instance; foreground entrance not identified';target=(.94,.08,.54);orient='entry from left; front 3/4';move='track forward / enter'
  elif f<535:
   confidence='MEDIUM';target=(1.0,source_u if source_u is not None else .45,.50);orient='front 3/4 toward camera; vertical carry';move='forward/tracking; head and fabric lead'
  elif f<=553:
   confidence='LOW';target=(curve(f,[(535,.88),(540,.76),(547,.67),(553,.64)]),source_u or .49,curve(f,[(535,.59),(540,.62),(547,.64),(553,.66)]));orient='continuous turn into rear view';move='pull back / reveal second actor'
  else:
   confidence='MEDIUM';target=(source_h or .48,source_u or .49,source_v or .61);orient='rear view; ally to screen left';move='settle wide'
  expected=86 if f<553 else 80
  aim=expected
  boss=None
 elif f<588:
  shot='B';camh=.43;confidence='MEDIUM' if bx else 'LOW';target=(source_h or .95,source_u or .48,source_v or .54)
  orient='side/backlit, single-hand sweep';move='low rise / swing follow';expected=curve(f,[(563,-70),(571,-35),(577,30),(583,72),(587,10)]);aim=expected;boss=None
 else:
  shot='C';camh=curve(f,[(588,.42),(607,.55),(665,.60),(685,.44),(729,.65)])
  orient='rear-left follow / lunge' if f<607 else 'left-to-right blade bind' if f<=665 else 'physical recoil / regroup'
  move='follow forward / converge' if f<607 else 'contact close push / hold' if f<=665 else 'recoil following / orbit'
  expected=curve(f,[(588,8),(607,17),(665,17),(676,26),(729,14)]);aim=expected
  if f<=595 and bx:
   target=(source_h,source_u,source_v);confidence='MEDIUM';role='near hero mask';boss=(.34,.63,.39)
  else:
   # FX masks often merge characters. Fit separate approximate body targets, never call union a body box.
   role='merged/FX or distant opponent; body target is blocking prior'
   target=(curve(f,[(601,.83),(607,.94),(625,.99),(655,.97),(685,.86),(729,.84)]),curve(f,[(601,.24),(607,.30),(625,.26),(655,.23),(685,.28),(729,.32)]),curve(f,[(601,.58),(607,.56),(665,.58),(729,.58)]))
   boss=(curve(f,[(601,.40),(607,.84),(625,.98),(655,.93),(685,.83),(729,.75)]),curve(f,[(601,.63),(607,.70),(625,.67),(655,.60),(685,.62),(729,.62)]),curve(f,[(601,.39),(607,.48),(625,.48),(655,.52),(729,.48)]))
  if 666<=f<=680 or 693<=f<=709:confidence='FX_OCCLUDED'
 line=estimate_line(rgb,m,expected)
 r={'f':f,'shot':shot,'source_bbox':bx,'source_mask_h':source_h,'source_mask_u':source_u,'source_mask_v':source_v,'source_instances':[{k:x.get(k) for k in ('id','n','bbox','centroid','blue','white')} for x in instances],'source_pose':row['poses'],'source_role':role,'confidence':confidence,'target_h':target[0],'target_u':target[1],'target_v':target[2],'target_boss':boss,'orientation':orient,'weapon_angle_prior_deg':aim,'source_line_candidate':line,'camera_height_prior_m':camh,'camera_motion':move}
 rows.append(r)
(W/'reference/targets6.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
with (W/'reference/source_plan_6f.tsv').open('w') as fo:
 c=csv.writer(fo,delimiter='\t');c.writerow(['f','shot','mask_h','mask_u','mask_v','confidence','source_role','target_h','target_u','target_v','orientation','weapon_angle_prior_deg','edge_line_candidate_deg','edge_support_px','camera_height_prior_m','camera_motion','target_boss_huv'])
 for r in rows:
  c.writerow([r['f'],r['shot'],r['source_mask_h'],r['source_mask_u'],r['source_mask_v'],r['confidence'],r['source_role'],r['target_h'],r['target_u'],r['target_v'],r['orientation'],r['weapon_angle_prior_deg'],(r['source_line_candidate'] or {}).get('angle_deg'),(r['source_line_candidate'] or {}).get('support_span_px'),r['camera_height_prior_m'],r['camera_motion'],r['target_boss']])
print('WROTE',len(rows),'source target rows',[(x['f'],x['confidence'],round(x['target_h'],2),round(x['target_u'],2)) for x in rows])

