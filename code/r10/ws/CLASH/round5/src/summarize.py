import json
v=json.load(open('witness/verify_R5.json'))['summary'];r4=json.load(open('witness/fp_R4.json'))
fp=v.pop('fingerprints')
import numpy as np
a=np.fromfile('witness/fp_R4_state.f32',dtype=np.float32);b=np.fromfile('witness/verify_R5_state.f32',dtype=np.float32)
n=len(a)//243;assert len(a)==len(b)==n*243
d=np.abs(a-b).reshape(243,n).max(1);fr=np.arange(487,730);outside=(fr<588)|(fr>701)
print('state vector per frame',n,'floats; same camera names outside C:',all(fp[str(f)].split(':')[0]==r4[str(f)].split(':')[0] for f in fr[outside]))
print('max |R5-R4| outside C (A,B,D,E):',float(d[outside].max()),' inside C:',float(d[~outside].max()))
for k,x in v.items():print(k,json.dumps(x,ensure_ascii=False)[:260])
