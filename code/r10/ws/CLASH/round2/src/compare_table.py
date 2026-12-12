import json,csv,math,statistics
from pathlib import Path
W=Path.cwd();T=json.loads((W/'reference/targets6.json').read_text());P={r['f']:r for r in json.loads((W/'witness/projected_readback6.json').read_text())}
def load(file):
 return {int(x['file'][2:5])-1:x for x in map(json.loads,(W/file).read_text().splitlines())}
A=load('witness/source_masks.jsonl');B=load('witness/candidate_masks.jsonl')
def bbox(m):
 if not m or m.get('n',0)<30:return None
 x,y,X,Y=m['bbox'];return [Y-y,(x+X)/2,(y+Y)/2]
def core(i,instance,which):
 if not instance:return None
 f=W/'reference'/which/f'q_{i+1:03}_mask{instance["id"]}.pgm'
 if not f.exists():return None
 data=f.read_bytes().split(b'\n',3)[-1];w,h=480,270
 if len(data)!=w*h:return None
 rows=[sum(x>127 for x in data[y*w:(y+1)*w]) for y in range(h)]
 cols=[0]*w
 for y in range(h):
  for x,k in enumerate(data[y*w:(y+1)*w]):
   if k>127:cols[x]+=1
 # A robust subject-core proxy: remove thin weapon-only rows and columns with same
 # 10% peak row/column support on BOTH actual decoded frames.
 ys=[i for i,v in enumerate(rows) if v>=max(3,.10*max(rows))];xs=[i for i,v in enumerate(cols) if v>=max(3,.10*max(cols))]
 if not xs or not ys:return None
 return [(ys[-1]+1-ys[0])/h,(xs[0]+xs[-1]+1)/(2*w),(ys[0]+ys[-1]+1)/(2*h)]
rows=[]
def errs(a,b):
 if not a or not b:return None
 return [abs(a[0]-b[0])/max(.001,a[0]),abs(a[1]-b[1]),abs(a[2]-b[2])]
def passes(e):return bool(e and e[0]<=.20 and e[1]<=.10)
for i,t in enumerate(T):
 f=t['f'];p=P[f];proj=[p['hero'][k] for k in ['h','u','v']]
 aa=A.get(i,{}).get('instances',[]);bb=B.get(i,{}).get('instances',[])
 sm=max(aa,key=lambda x:x.get('n',0),default=None)
 # Matching candidate instance by location to its independent mesh projection,
 # not by whichever instance gives the best source agreement.
 def dist(q):
  m=bbox(q);return 99 if not m else abs(m[1]-proj[1])+ .35*abs(m[0]-proj[0])
 cm=min(bb,key=dist,default=None)
 ar=bbox(sm);br=bbox(cm);ac=core(i,sm,'masks');bc=core(i,cm,'candidate_masks')
 tar=[t[k] for k in ['target_h','target_u','target_v']]
 # medium: source mask assigned to single foreground hero by local instance/shot prior;
 # no claim of independent semantic identity in FX/occluded rows.
 valid=t['confidence']=='MEDIUM' and ar is not None and br is not None
 raw_e=errs(ar,br);core_e=errs(ac,bc);proj_e=errs(tar,proj)
 r={'f':f,'shot':t['shot'],'source_confidence':t['confidence'],'source_role':t['source_role'],'source_raw_huv':ar,'candidate_raw_huv':br,'source_core_huv':ac,'candidate_core_huv':bc,'source_instance_id':sm['id'] if sm else None,'candidate_instance_id':cm['id'] if cm else None,'target_huv':tar,'candidate_native_projection_huv':proj,'raw_relative_h_u_v_err':raw_e,'core_relative_h_u_v_err':core_e,'blocking_projection_err':proj_e,'raw_threshold_pass':passes(raw_e) if valid else None,'core_threshold_pass':passes(core_e) if valid else None,'projection_vs_target_pass':passes(proj_e),'source_orientation':t['orientation'],'candidate_facing_camera_dot':p['facing_camera_dot'],'source_weapon_angle_prior_deg':t['weapon_angle_prior_deg'],'source_hough_line_unconfirmed':t['source_line_candidate'],'candidate_blade_screen_angle_deg':p['blade_angle_deg'],'source_camera_height_prior_m':t['camera_height_prior_m'],'candidate_camera_height_m':p['camera_height'],'source_camera_motion_prior':t['camera_motion'],'candidate_camera_motion_world':p['camera_motion_world'],'candidate_camera_forward_motion_m':p['camera_forward_motion_m'],'candidate_lens_mm':p['lens_mm'],'boss_target_huv':t['target_boss'],'boss_native_projection':p['boss'],'ally_native_projection':p['ally'],'candidate_tip_uv':p['tip_uv'],'candidate_tail_uv':p['tail_uv'],'left_grip_influence':p['left_grip_influence']}
 rows.append(r)
(W/'reference/compare6.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False))
def fmt(v):
 if v is None:return 'NA'
 if isinstance(v,(list,tuple)):return '/'.join(f'{x:.4f}' if isinstance(x,(float,int)) else str(x) for x in v)
 if isinstance(v,dict):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
 return v
cols=['f','shot','source_confidence','source_role','source_raw_huv','candidate_raw_huv','source_core_huv','candidate_core_huv','target_huv','candidate_native_projection_huv','raw_relative_h_u_v_err','core_relative_h_u_v_err','blocking_projection_err','raw_threshold_pass','core_threshold_pass','projection_vs_target_pass','source_orientation','candidate_facing_camera_dot','source_weapon_angle_prior_deg','source_hough_line_unconfirmed','candidate_blade_screen_angle_deg','source_camera_height_prior_m','candidate_camera_height_m','source_camera_motion_prior','candidate_camera_motion_world','candidate_camera_forward_motion_m','candidate_lens_mm','boss_target_huv','boss_native_projection','ally_native_projection','candidate_tip_uv','candidate_tail_uv','left_grip_influence']
with (W/'reference/compare6.tsv').open('w') as f:
 c=csv.writer(f,delimiter='\t');c.writerow(cols)
 for r in rows:c.writerow([fmt(r[k]) for k in cols])
valid=[r for r in rows if r['raw_threshold_pass'] is not None]
summary={'rows':len(rows),'every6_count':len(range(487,730,6)),'medium_comparable':len(valid),'low_or_occluded':len(rows)-len(valid),'raw_mask_pass':sum(r['raw_threshold_pass'] for r in valid),'core_mask_pass':sum(r['core_threshold_pass'] for r in valid),'native_projection_vs_authored_target_pass':sum(r['projection_vs_target_pass'] for r in rows),'raw_failed_frames':[r['f'] for r in valid if not r['raw_threshold_pass']],'core_failed_frames':[r['f'] for r in valid if not r['core_threshold_pass']],'projected_failed_frames':[r['f'] for r in rows if not r['projection_vs_target_pass']],'max_proj_u_error':max(r['blocking_projection_err'][1] for r in rows),'max_proj_h_rel':max(r['blocking_projection_err'][0] for r in rows),'raw_max_h_rel':max(r['raw_relative_h_u_v_err'][0] for r in valid),'raw_max_u':max(r['raw_relative_h_u_v_err'][1] for r in valid),'core_max_h_rel':max(r['core_relative_h_u_v_err'][0] for r in valid),'core_max_u':max(r['core_relative_h_u_v_err'][1] for r in valid)}
(W/'witness/composition_summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
for r in valid:
 print(r['f'],'raw',r['raw_threshold_pass'],fmt(r['raw_relative_h_u_v_err']),'core',r['core_threshold_pass'],fmt(r['core_relative_h_u_v_err']))

