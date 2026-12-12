import subprocess,json,statistics,math,csv,hashlib
from pathlib import Path
W=Path.cwd();p=W/'CLASH-R10-round4-960x540.mp4';src=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
def run(a):return subprocess.check_output(a)
def raw(p,filt,w,h):
 x=run(['ffmpeg','-v','error','-i',str(p),'-an','-vf',filt+f',scale={w}:{h}:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
 z=w*h*3;assert len(x)%z==0;return [x[i:i+z] for i in range(0,len(x),z)]
A=raw(src,"select='between(round(t*30),487,729)'",160,90)
B=raw(p,'null',160,90);assert len(A)==len(B)==243
def mae(a,b):return sum(abs(x-y) for x,y in zip(a,b))/len(a)
def colors(x):
 n=len(x)//3
 return {'rgb_mean':[statistics.mean(x[i::3]) for i in range(3)],'white_frac':sum(min(x[i:i+3])>235 for i in range(0,len(x),3))/n,'blue_frac':sum(x[i+2]>x[i]+30 and x[i+2]>x[i+1]+12 for i in range(0,len(x),3))/n,'cyan_frac':sum(x[i+2]>x[i]+35 and x[i+1]>x[i]+20 for i in range(0,len(x),3))/n}
cuts=[]
for f in [563,588,702,707]:
 i=f-487
 cuts.append({'f':f,'source_global_pts_s':f/30,'candidate_local_pts_s':i/30,'source_mae':mae(A[i-1],A[i]),'source_prev':mae(A[i-2],A[i-1]),'source_next':mae(A[i],A[i+1]),'candidate_mae':mae(B[i-1],B[i]),'candidate_prev':mae(B[i-2],B[i-1]),'candidate_next':mae(B[i],B[i+1])})
fx=[{'f':f,'source':colors(A[f-487]),'candidate':colors(B[f-487])} for f in range(666,682)]
source= W/'reference/source_color.json'
(W/'witness/cuts_fx.json').write_text(json.dumps({'cuts':cuts,'fx':fx},indent=2))
print('CUTS',json.dumps(cuts,indent=2))
for x in fx:print('FX',x['f'],[round(t,3) for t in x['source']['rgb_mean']],round(x['source']['blue_frac'],3),round(x['source']['white_frac'],3),[round(t,3) for t in x['candidate']['rgb_mean']],round(x['candidate']['blue_frac'],3),round(x['candidate']['white_frac'],3))
# Compact shot evidence table. Source geometry from the actual local mask/pose tool,
# candidate native projection plus encoded image mask. Source FX and masks remain
# analysis-only and are not included in the Blender scene.
fs=list(range(487,523))+list(range(666,683))+list(range(699,730))
d=W/'reference/candidate_frames';d.mkdir(exist_ok=True)
m=W/'reference/candidate_masks';m.mkdir(exist_ok=True)
subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(p),'-vf',"select='between(round(t*30),0,35)+between(round(t*30),179,195)+between(round(t*30),212,242)',scale=480:270:flags=area",'-fps_mode','passthrough','-start_number','1',str(d/'q_%03d.png')],check=True)
with (W/'witness/candidate_masks.jsonl').open('w') as fo:subprocess.run([str(W.parent/'round2/cache/mask'),str(d),str(m)],stdout=fo,check=True)
def load(p):return {fs[int(x['file'][2:5])-1]:x for x in map(json.loads,p.read_text().splitlines())}
S=load(W/'witness/source_masks.jsonl');T=load(W/'witness/candidate_masks.jsonl')
V={x['f']:x for x in json.loads((W/'witness/verify.json').read_text())['rows'] if x['f']%1==0}
Q={x['f']:x for x in json.loads((W/'witness/shots_readback.json').read_text())}
rows=[]
def large(q):return max(q.get('instances',[]),key=lambda x:x.get('n',0),default=None)
for f in fs:
 x=large(S.get(f,{}));y=large(T.get(f,{}))
 r={'f':f,'camera':V[f]['camera'],'source_mask':x.get('bbox') if x else None,'candidate_mask':y.get('bbox') if y else None,'source_mask_area_frac':x['n']/(480*270) if x else 0,'candidate_mask_area_frac':y['n']/(480*270) if y else 0,'hero_projection':V[f]['hero_projection'],'titan_projection':V[f]['titan_huv'],'shot_detail':Q.get(f)}
 rows.append(r)
(W/'reference/compare_shots.json').write_text(json.dumps(rows,indent=2))
with (W/'reference/compare_shots.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(list(rows[0]))
 for row in rows:w.writerow([json.dumps(x,ensure_ascii=False,separators=(',',':')) if isinstance(x,(dict,list)) else x for x in row.values()])
for r in rows:
 if r['f'] in [487,489,492,496,497,505,512,520,702,704,707,713,720,729]:print('MASK',r['f'],r['source_mask'],r['candidate_mask'],round(r['source_mask_area_frac'],3),round(r['candidate_mask_area_frac'],3))

