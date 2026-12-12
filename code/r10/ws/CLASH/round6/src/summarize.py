import json
v=json.load(open('witness/verify_R6.json'))['summary'];r4=json.load(open('witness/fp_R4.json'))
fp=v.pop('fingerprints')
import numpy as np
a=np.fromfile('witness/fp_R4_state.f32',dtype=np.float32);b=np.fromfile('witness/verify_R6_state.f32',dtype=np.float32)
n=len(a)//243;assert len(a)==len(b)==n*243
d=np.abs(a-b).reshape(243,n).max(1);fr=np.arange(487,730);outside=(fr<588)|(fr>701)
print('state vector per frame',n,'floats; same camera names outside C:',all(fp[str(f)].split(':')[0]==r4[str(f)].split(':')[0] for f in fr[outside]))
print('max |R5-R4| outside C (A,B,D,E):',float(d[outside].max()),' inside C:',float(d[~outside].max()))
for k,x in v.items():print(k,json.dumps(x,ensure_ascii=False)[:260])

# root speed curves (horizontal, signed along +x = Eldreda's running direction), f590-700
R=[r for r in json.load(open('witness/verify_R6.json'))['rows'] if r['f']==int(r['f'])]
D={int(r['f']):r for r in R};rows=[]
for f in range(590,701):
 h=(D[f+1]['hero_root'][0]-D[f-1]['hero_root'][0])/2*30;t=(D[f+1]['titan_root'][0]-D[f-1]['titan_root'][0])/2*30
 hb=(D[f]['hero_root'][0]-D[f-1]['hero_root'][0])*30;tb=(D[f]['titan_root'][0]-D[f-1]['titan_root'][0])*30
 rows.append({'f':f,'hero_vx_backward_diff':hb,'titan_vx_backward_diff':tb,'hero_vx':h,'titan_vx':t})
json.dump(rows,open('witness/root_speed.json','w'),indent=1)
pre=[r['hero_vx_backward_diff'] for r in rows if 600<=r['f']<=607];tpre=[r['titan_vx_backward_diff'] for r in rows if 600<=r['f']<=607]
print('hero vx f600-607 (per-frame, m/s): min %.2f max %.2f'%(min(pre),max(pre)),' titan vx f600-607: %.2f..%.2f'%(min(tpre),max(tpre)))
for r in rows:
 if r['f']%2==0 or 605<=r['f']<=616:print('VEL f%d  hero %+6.2f  titan %+6.2f m/s'%(r['f'],r['hero_vx_backward_diff'],r['titan_vx_backward_diff']))
