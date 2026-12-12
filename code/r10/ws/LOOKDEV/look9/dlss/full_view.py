"""A local-friendly UHD loop to inspect each reconstruction at full raster."""
from pathlib import Path
import subprocess
import sys
import cv2
from review_layers import FF, ROOT, SHOT

tag=sys.argv[1]
first,last,_,_=SHOT[tag]
out=ROOT/'deliver'/f'{tag}-4K-layers.mp4'
args=[FF,'-v','error','-xerror','-y','-f','rawvideo','-pixel_format','bgr24','-video_size','3840x2160','-framerate','30','-i','-','-an',
      '-vf','scale=out_color_matrix=bt709,format=yuv420p10le','-filter_threads','2','-c:v','libx265','-preset','ultrafast','-crf','14','-x265-params','pools=6:frame-threads=2:log-level=error','-tag:v','hvc1','-color_trc','iec61966-2-1','-colorspace','bt709','-color_primaries','bt709','-movflags','+faststart',str(out)]
proc=subprocess.Popen(args,stdin=subprocess.PIPE)
cv2.setNumThreads(2)
for layer in range(5):
    ims=[cv2.imread(str(ROOT/tag/f'view{layer}'/f'{f:04d}.png')) for f in range(first,last+1)]
    if layer==0:method='Native 4K | 64 samples'
    elif tag in ('A3','BEARD'):method=f'{layer} x DLAA | 4K to 4K'
    else:method='1 x SR | 720p to 4K' if layer==1 else f'1 x SR + {layer-1} x DLAA | 720p to 4K'
    for hold in (1,1,4):
        for offset,im in enumerate(ims):
            assert im is not None and im.shape==(2160,3840,3)
            buf=im.copy()
            caption=method+(' | real time' if hold==1 else ' | quarter speed')
            cv2.rectangle(buf,(14,2076),(1140,2146),(24,25,29),-1)
            cv2.putText(buf,caption,(30,2124),cv2.FONT_HERSHEY_SIMPLEX,1.28,(239,242,246),2,cv2.LINE_AA)
            b=buf.tobytes()
            for _ in range(hold):proc.stdin.write(b)
proc.stdin.close()
assert proc.wait()==0
print('UHD',tag,30*(last-first+1),out,flush=True)
