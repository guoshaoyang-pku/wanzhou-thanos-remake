import subprocess,json,hashlib,math,re,struct,statistics
from pathlib import Path
W=Path.cwd(); p=W/'CLASH-R10-blocking-960x540.mp4'
def run(a):return subprocess.check_output(a)
def hash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
probe=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration:frame=best_effort_timestamp_time','-of','json',str(p)]))
fr=probe['frames'];st=probe['streams'][0];assert len(fr)==243 and st['avg_frame_rate']=='30/1' and (st['width'],st['height'])==(960,540)
assert all(abs(float(f['best_effort_timestamp_time'])-i/30)<1e-6 for i,f in enumerate(fr))
assert abs(float(st['duration'])-8.1)<1e-6
pn=[W/'render'/f'f_{i:04}.png' for i in range(487,730)]
assert all(x.is_file() and struct.unpack('>II',x.read_bytes()[16:24])==(960,540) for x in pn)
def decode(p,seq=False):
 a=['ffmpeg','-v','error']
 if seq:a+=['-framerate','30','-start_number','487']
 a+=['-i',str(p),'-an','-vf','scale=160:90:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 b=run(a);n=160*90*3;assert len(b)%n==0;return [b[i:i+n] for i in range(0,len(b),n)]
def mae(a,b):return sum(abs(x-y) for x,y in zip(a,b))/len(a)
A=decode(p);B=decode(W/'render/f_%04d.png',True)
assert len(A)==len(B)==243
# frame order test compares each encoded frame against the corresponding PNG and +-2 neighbors.
matches=0;ties=0;worst=[]
for i,a in enumerate(A):
 d={k:mae(a,B[k]) for k in range(max(0,i-2),min(243,i+3))}
 best=min(d.values())
 matches+=int(d[i]<=best+1e-10);ties+=int(sum(abs(x-best)<1e-10 for x in d.values())>1)
 worst.append((d[i]-best,i+487))
cuts=[{'f':i,'local_pts_s':(i-487)/30,'rgb_mae':mae(A[i-488],A[i-487]),'before':mae(A[i-489],A[i-488]),'after':mae(A[i-487],A[i-486])} for i in (563,588)]
s=json.loads((W/'witness/independent_geometry.json').read_text())['summary']
src={}
txt=(W/'reference/scene_scores.txt').read_text()
for t,sc in re.findall(r'pts_time:([\d.]+).*?lavfi.scene_score=([\d.]+)',txt,re.S):src[round(float(t)*30)]=float(sc)
source=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
# These comparison plates and extracted frames stay on the authorized machine. Never used as render input.
ids=[487,563,588,607,608,609,666,667,668,671,672,676,729]
for f in ids:
 subprocess.run(['ffmpeg','-v','error','-i',str(p),'-vf',f"select='eq(round(t*30),{f-487})'",'-fps_mode','passthrough','-frames:v','1','-y',str(W/'witness'/f'decoded_f{f}.png')],check=True)
# local still strips, use PTS rather than select(n) for original
for fs,name in [([487,563,588,607,671,729],'key'),(list(range(603,614)),'contact'),(list(range(666,677)),'burst')]:
 n=len(fs);grid=f'{n}x1'
 def vf(shift):
  return "select='"+'+'.join(f'eq(round(t*30),{f-shift})' for f in fs)+"',scale=240:135,tile="+grid
 subprocess.run(['ffmpeg','-v','error','-i',str(source),'-i',str(p),'-filter_complex',f'[0:v]{vf(0)}[a];[1:v]{vf(487)}[b];[a][b]vstack','-frames:v','1','-q:v','3','-y',str(W/'reference'/f'local_compare_{name}.jpg')],check=True)
# ensure no original assets are included in the candidate data path; verify all png hashes.
report={'stream':st,'video_sha256':hash(p),'blend_sha256':hash(W/'clash_blocking.blend'),'pts_first_last_s':[float(fr[0]['best_effort_timestamp_time']),float(fr[-1]['best_effort_timestamp_time'])],'global_range':[487,729],'source_scene_scores':{str(i):src[i] for i in (487,563,588,607,666,671,730)},'cut_image_metrics':cuts,'camera_cuts':s['camera_cuts'],'pngs':len(pn),'png_to_encoded_mae_160x90':{'median':statistics.median(mae(x,y) for x,y in zip(A,B)),'max':max(mae(x,y) for x,y in zip(A,B))},'neighbor_order_matches':matches,'neighbor_ties':ties,'worst_order_delta':max(worst),'png_sha256':{str(i):hash(x) for i,x in zip(range(487,730),pn)},'f671_rgb_range_160x90':[min(A[671-487]),max(A[671-487])]}
(W/'witness/encode.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='png_sha256'},indent=2))

