import subprocess,json,hashlib,math,statistics,csv,struct
from pathlib import Path
W=Path.cwd();p=W/'CLASH-R10-round4-960x540.mp4';src=Path.home()/'Downloads/video-replica-BV1cQCMzXET6-4K.mp4'
def run(a):return subprocess.check_output(a)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_frames,duration:frame=best_effort_timestamp_time','-of','json',str(p)]))
st=r['streams'][0];fs=r['frames'];assert len(fs)==243 and st['width']==960 and st['height']==540 and st['avg_frame_rate']=='30/1' and abs(float(st['duration'])-8.1)<1e-6
assert all(abs(float(x['best_effort_timestamp_time'])-i/30)<1e-6 for i,x in enumerate(fs))
pn=[W/'render'/f'f_{f:04}.png' for f in range(487,730)];assert all(x.is_file() and struct.unpack('>II',x.read_bytes()[16:24])==(960,540) for x in pn)
def raw(p,seq=False):
 a=['ffmpeg','-v','error']
 if seq:a+=['-framerate','30','-start_number','487']
 a+=['-i',str(p),'-an','-vf','scale=160:90:flags=area','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','pipe:1']
 b=run(a);n=160*90*3;return [b[i:i+n] for i in range(0,len(b),n)]
a=raw(p);b=raw(W/'render/f_%04d.png',True);assert len(a)==len(b)==243
def mae(x,y):return sum(abs(j-k) for j,k in zip(x,y))/len(x)
matches=ties=0
for i,x in enumerate(a):
 v={j:mae(x,b[j]) for j in range(max(0,i-2),min(243,i+3))}
 m=min(v.values());matches+=v[i]<=m+1e-9;ties+=sum(abs(z-m)<1e-9 for z in v.values())>1
cuts=[{'f':f,'pts_s':(f-487)/30,'mae':mae(a[f-488],a[f-487]),'prev':mae(a[f-489],a[f-488]),'next':mae(a[f-487],a[f-486])} for f in [563,588,702,707]]
# 12f intervals exactly as requested, and separate cut/contact key strip.
frames=list(range(487,730,12));pages=[frames[i:i+5] for i in range(0,len(frames),5)];pages.extend([[487,489,492,496,497],[505,508,512,514,520],[563,588,603,607,665],[666,671,672,675,679,680,681],[701,702,704,706,707],[707,713,720,725,729]])
index=[]
for i,fs0 in enumerate(pages,1):
 n=len(fs0);grid=f'{n}x1'
 def vf(shift):
  return "select='"+'+'.join(f'eq(round(t*30),{f-shift})' for f in fs0)+"',scale=320:180:flags=area,tile="+grid
 dest=W/'reference/compare12'/f'page_{i:02}.jpg'
 subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(src),'-i',str(p),'-filter_complex',f'[0:v]{vf(0)}[a];[1:v]{vf(487)}[b];[a][b]vstack','-frames:v','1','-q:v','3','-y',str(dest)],check=True)
 index.append({'file':dest.name,'frames':fs0,'top':'4K source local PTS','bottom':'R10 round4 render'})
(W/'reference/compare12/index.json').write_text(json.dumps(index,indent=2))
with (W/'reference/compare12/index.tsv').open('w') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['file','column','4K_frame','source_pts_s','candidate_pts_s'])
 for row in index:
  for i,x in enumerate(row['frames']):w.writerow([row['file'],i+1,x,x/30,(x-487)/30])
out={'stream':st,'video_sha256':sha(p),'blend_sha256':sha(W/'clash_R4_final.blend'),'first_pts':0,'last_pts':float(r['frames'][-1]['best_effort_timestamp_time']),'source_range':[487,729],'png_count':len(pn),'neighbor_frame_matches':matches,'ties':ties,'png_rgb_mae_median':statistics.median(mae(x,y) for x,y in zip(a,b)),'cuts':cuts,'white_flash_rgb_range':{str(f):[min(a[f-487]),max(a[f-487])] for f in [671,680]},'png_sha256':{str(f):sha(x) for f,x in zip(range(487,730),pn)},'compare12_pages':index}
(W/'witness/encode.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:v for k,v in out.items() if k not in ['png_sha256','compare12_pages']},indent=2))

