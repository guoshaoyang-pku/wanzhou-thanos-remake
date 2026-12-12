import subprocess,json,math,statistics,hashlib,csv,struct
from pathlib import Path
import numpy as np
W=Path.cwd();p=W/'SEG2-preview.mp4';src=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4';cuts=[730,761,779,796,836,852,955,990]
def run(a):return subprocess.check_output(a)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def probe(p):
 d=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration:frame=best_effort_timestamp_time','-of','json',str(p)]))
 return d
pr=probe(p);st=pr['streams'][0];frames=pr['frames']
assert len(frames)==260 and (st['width'],st['height'],st['avg_frame_rate'])==(960,540,'30/1')
assert abs(float(st['duration'])-260/30)<1e-6
assert all(abs(float(x['best_effort_timestamp_time'])-i/30)<1e-6 for i,x in enumerate(frames))
pn=[W/'render'/f'f_{f:04}.png' for f in range(730,990)]
assert all(x.exists() and struct.unpack('>II',x.read_bytes()[16:24])==(960,540) for x in pn)
def raw(p,filt,w,h,seq=False):
 a=['ffmpeg','-v','error']
 if seq:a+=['-framerate','30','-start_number','730']
 a+=['-i',str(p),'-an','-vf',(filt+',' if filt else '')+f'scale={w}:{h}:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 return np.frombuffer(run(a),np.uint8).reshape(-1,h,w,3)
A=raw(src,"select='between(round(t*30),729,990)'",256,144);B=raw(p,'',256,144);C=raw(W/'render/f_%04d.png','',160,90,True);E=raw(p,'',160,90)
assert len(A)==262 and len(B)==len(C)==len(E)==260
def mae(a,b):return float(np.abs(a.astype(np.float32)-b).mean())
win=np.outer(np.hanning(144),np.hanning(256))
def phase(a,b):
 a=a.mean(2);b=b.mean(2);A=np.fft.fft2((a-a.mean())*win);B=np.fft.fft2((b-b.mean())*win);q=A*B.conj();q/=abs(q)+1e-6
 c=np.fft.ifft2(q).real;y,x=np.unravel_index(c.argmax(),c.shape);return [int(x-256 if x>128 else x),int(y-144 if y>72 else y),float(c.max())]
motion=[]
for k,(a,b) in enumerate(zip(cuts,cuts[1:])):
 r={}
 for tag,v,ofs in [('source',A,729),('candidate',B,730)]:
  d=[phase(v[f-ofs],v[f-1-ofs]) for f in range(a+1,b)]
  m=np.array([np.linalg.norm(x[:2]) for x in d])*30/256*100
  r[tag]={'median_pct_w_s':float(np.median(m)),'p90_pct_w_s':float(np.quantile(m,.9)),'median_peak':float(np.median([q[2] for q in d])),'median_mad':statistics.median(mae(v[f-ofs],v[f-1-ofs]) for f in range(a+1,b))}
 x=r['source']['median_pct_w_s'];y=r['candidate']['median_pct_w_s'];r.update({'shot':k,'range':[a,b-1],'within_50pct':bool(y==0 if x==0 else abs(y-x)<=.5*x)})
 motion.append(r)
cs=[]
for f in cuts[1:-1]:
 j=f-730;cs.append({'f':f,'source_pts':f/30,'local_pts':j/30,'source_mae':mae(A[j],A[j+1]),'candidate_mae':mae(B[j-1],B[j]),'candidate_adjacent':[mae(B[j-2],B[j-1]),mae(B[j],B[j+1])]})
matches=ties=0
for i in range(len(E)):
 d={j:mae(E[i],C[j]) for j in range(max(0,i-2),min(260,i+3))}
 m=min(d.values());matches+=int(d[i]<=m+1e-9);ties+=int(sum(abs(x-m)<1e-9 for x in d.values())>1)
# All actual source/candidate comparisons stay local; 12–15f strips and per-shot key strip.
out=W/'reference/compare15';out.mkdir(exist_ok=True)
fs=list(range(730,990,15));fs.append(989);pages=[fs[i:i+5] for i in range(0,len(fs),5)]
pages.extend([[735,743,766,787,808],[834,836,843,852,899],[954,955,970,983,989]])
index=[]
for i,ss in enumerate(pages,1):
 n=len(ss)
 def filt(off):return "select='"+'+'.join(f'eq(round(t*30),{f-off})' for f in ss)+f"',scale=320:180:flags=area,tile={n}x1"
 name=f'page_{i:02}.jpg'
 subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-i',str(p),'-filter_complex',f'[0:v]{filt(0)}[a];[1:v]{filt(730)}[b];[a][b]vstack','-frames:v','1','-q:v','3','-y',str(out/name)],check=True)
 index.append({'file':name,'frames':ss})
with (out/'index.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['file','column','4K_frame','global_pts_s','local_pts_s'])
 for r in index:
  for i,f in enumerate(r['frames']):w.writerow([r['file'],i+1,f,f/30,(f-730)/30])
# Local seam strip source f729/f730 and f989/f990 and adjacent accepted clips.
clash=W.parent/'CLASH/round4/CLASH-R10-round4-960x540.mp4';shield=W.parent/'SHIELD/round4/SHIELD-preview-r4.mp4'
for name,pre,prei,post,posti,sourcef in [('entry',clash,242,p,0,729),('exit',p,259,shield,0,989)]:
 filt=f"[0:v]select='eq(round(t*30),{sourcef})+eq(round(t*30),{sourcef+1})',scale=480:270,tile=2x1[a];[1:v]select='eq(round(t*30),{prei})',scale=480:270[b];[2:v]select='eq(round(t*30),{posti})',scale=480:270[c];[b][c]hstack[d];[a][d]vstack"
 subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-i',str(pre),'-i',str(post),'-filter_complex',filt,'-frames:v','1','-q:v','3','-y',str(out/f'seam_{name}.jpg')],check=True)
# mask bounding boxes and identity uncertainty. Use native projected body as separate reading.
key=[735,772,787,808,848,899,970,989]
cd=W/'reference/candidate_keys';md=W/'reference/candidate_masks';cd.mkdir(exist_ok=True);md.mkdir(exist_ok=True)
for f in key:
 subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vf',f"select='eq(round(t*30),{f-730})',scale=480:270:flags=area",'-frames:v','1','-y',str(cd/f'f_{f:04}.png')],check=True)
with (W/'witness/candidate_masks.jsonl').open('w') as fo:subprocess.run([str(W.parent/'CLASH/round2/cache/mask'),str(cd),str(md)],stdout=fo,check=True)
def load(q):return {int(x['file'][2:6]):x for x in map(json.loads,q.read_text().splitlines())}
S=load(W/'witness/source_masks.jsonl');T=load(W/'witness/candidate_masks.jsonl')
V={x['f']:x for x in json.loads((W/'witness/verify.json').read_text())['rows']}
def bbox(q):
 inst=max(q.get('instances',[]),key=lambda x:x.get('n',0),default=None)
 if not inst:return None
 a,b,c,d=inst['bbox'];return {'w':c-a,'h':d-b,'u':(a+c)/2,'v':(b+d)/2,'area':inst['n']/129600}
occup=[]
for f in key:
 a=bbox(S.get(f,{}));b=bbox(T.get(f,{}));e=None if not a or not b else {'w':abs(a['w']-b['w'])/max(a['w'],.001),'h':abs(a['h']-b['h'])/max(a['h'],.001),'u':abs(a['u']-b['u']),'v':abs(a['v']-b['v'])}
 occup.append({'f':f,'source_instance':a,'candidate_instance':b,'instance_error':e,'raw_gate':None if not e else e['h']<=.2 and e['w']<=.2,'native_hero':V[f].get('hero_box'),'native_titan':V[f].get('titan_box'),'native_ally':V[f].get('dracaene_box'),'note':'instances may merge weapon/FX or misassign subject, not ground-truth body segmentation'})
out0={'stream':st,'first_pts':float(frames[0]['best_effort_timestamp_time']),'last_pts':float(frames[-1]['best_effort_timestamp_time']),'video_sha256':sha(p),'blend_sha256':sha(W/'SEG2-final.blend'),'neighbor_matches':matches,'ties':ties,'cut_metrics':cs,'motion':motion,'occupancy':occup,'comparison_pages':index,'png_sha256':{str(f):sha(x) for f,x in zip(range(730,990),pn)}}
(W/'witness/encode.json').write_text(json.dumps(out0,indent=2))
print(json.dumps({k:v for k,v in out0.items() if k not in ('png_sha256','comparison_pages')},indent=2),flush=True)

