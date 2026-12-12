from pathlib import Path
import cv2,numpy as np,subprocess,json,sys
p=Path('/data/r10render/look9/dlss')
film=Path('/data/r10render/look3/look8-4k60/assemblies/b564a869d04039f6/delivery/R10-look8-check.mp4')
ff='/data/r10render/look3/tools/ffmpeg'
tag=sys.argv[1]
first,last,offset,scene_sha={
    'A3':(35,42,306,'809a7965da26d4f26c3fd1bac57811b7a3f5a687aa9396039dd4587ccc1ad8ca'),
    'BEARD':(3058,3063,0,'450dd59e54a269b8d0c542befe6d27c6dccea878bcce97b029e35b46c6a405f0'),
    'CLASH':(598,613,0,'e4fb24ec5ea12200ef44d299261224e554298a665f12536959922d129fec7cbb'),
}[tag]
lo,hi=offset+2*first-2,offset+2*last+2
cmd=[ff,'-v','error','-ss',f'{int(lo/60*1e6)}us','-threads','4','-i',str(film),'-frames:v',str(hi-lo+1),'-vf','scale=768:432:flags=area','-threads','1','-pix_fmt','bgr24','-f','rawvideo','-']
film_frames=np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape((-1,432,768,3)).astype('float32')
rows=[]
for f in range(first,last+1):
 raw=cv2.imread(str(p/tag/'view0'/f'{f:04d}.png'))
 ref=cv2.resize(raw,(768,432),interpolation=cv2.INTER_AREA).astype('float32')
 j=offset+2*f
 dif=film_frames-ref[None]
 y=lambda im: im@np.array([.0722,.7152,.2126],dtype=np.float32)
 align=[]
 for k in range(j-2,j+3):
  a=y(ref);b=y(film_frames[k-lo]);edge_a=cv2.Laplacian(cv2.GaussianBlur(a,(3,3),.6),cv2.CV_32F)
  edge_b=cv2.Laplacian(cv2.GaussianBlur(b,(3,3),.6),cv2.CV_32F)
  corr=np.corrcoef(edge_a.ravel(),edge_b.ravel())[0,1]
  align.append((k,float(corr)))
 rows.append({'frame':f,'tick':j,'best_edge_match_tick':max(align,key=lambda a:a[1])[0],'edge_correlation':dict(align)[j],
    'mean_abs_rgb_8bit':float(abs(dif[j-lo]).mean()),'median_luma_delta':float(np.median(y(dif[j-lo])))})
(p/'deliver'/f'{tag}-locations.json').write_text(json.dumps({'scene_sha256':scene_sha,'master':str(film),'rows':rows},indent=2))
print(rows,flush=True)
