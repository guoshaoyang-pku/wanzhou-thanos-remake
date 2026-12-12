"""Remux two corrected shots with their corresponding master AAC once all chunks arrive."""
from pathlib import Path
from produce_uhd import WORK, OLD, p, jobs, video
import sys

def build(tag):
    a,b,label={'SEG2': (900,940,'31s'), 'SEG3':(1384,1432,'47s')}[tag]
    ranges=sorted([(lo,hi) for t,lo,hi in jobs() if t==tag and lo<=b and hi>=a])
    chunks=[WORK/'chunks'/(p.chunk_name(tag,lo,hi)+'.mp4') for lo,hi in ranges]
    if not all(f.exists() for f in chunks):
        print('PENDING',tag,[x.name for x in chunks if not x.exists()]); return
    start,end=ranges[0][0],ranges[-1][1]
    count=end-start+1
    idx=WORK/(tag+'-preview-concat.txt')
    idx.write_text(''.join(f"file '{f}'\nduration {(hi-lo+1)/30:.6f}\n" for f,(lo,hi) in zip(chunks,ranges)))
    tmp=WORK/f'{tag}-preview.tmp.mp4'
    out=p.R10/'review'/f'R10-look5-{label}-4K-preview.mp4'
    p.call(['ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',idx,'-ss',f'{start/30:.9f}','-i',OLD,
            '-t',f'{count/30:.9f}','-map','0:v:0','-map','1:a:0','-c','copy','-tag:v','hvc1',
            '-video_track_timescale','15360','-movflags','+faststart',tmp])
    video(tmp,count)
    tmp.replace(out)
    print('PREVIEW',tag,start,end,count,out,flush=True)

if __name__=='__main__':
    for tag in sys.argv[1:] or ['SEG2','SEG3']: build(tag)
