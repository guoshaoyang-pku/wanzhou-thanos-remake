"""Decode timeline-aligned crops with software codecs and compose a six-column study."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
BASE=Path('/data/r10render')
LAYER=BASE/'look11/layers'
FF=str(BASE/'look3/tools/ffmpeg')
NATIVE=BASE/'look3/look11-4k60/delivery/R10-full-look11-4K60-HEVC.mp4'
ONE=BASE/'look11/dlss/b365b8ab9b6b9c6d/delivery/R10-full-look11-DLSS-4K60-HEVC.mp4'
CASES=json.loads((HERE/'cases.json').read_text())
SIZE=(310,320)
SRC=(3840,2160)
YUV='in_color_matrix=bt709:in_range=tv:out_range=full:flags=bicubic+accurate_rnd+full_chroma_int'
CACHE=HERE/'cache'; OUT=HERE/'output'
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'


def sha(data):return hashlib.sha256(data).hexdigest()


def clip(case,level,final):
    if level<2:return (NATIVE,0) if level==0 else (ONE,0)
    if final:
        p=LAYER/f'L{level}'/f'R10-full-look11-DLAA{level}-4K60-HEVC.mp4'
        return p,0
    a,b=case['part']
    root=LAYER/'parts'/f'{a:05d}-{b:05d}'
    rec=json.loads((root/f'L{level}.json').read_text())
    assert rec['start']==a and rec['end']==b and rec['layer']==level
    return root/f'L{level}.mp4',a


def centers(case):
    keys=np.asarray(case['centres']);t=np.arange(case['start'],case['stop'])
    factor=SRC[0]/560.
    return np.stack([np.rint(np.interp(t,keys[:,0],keys[:,i])*factor).astype(int) for i in (1,2)],axis=-1)


def decode(path,start,num,filters,dimensions):
    # Seek to an integral second of the stream then trim by decoded frame index.
    skip=start%60
    filt=','.join([f'trim=start_frame={skip}:end_frame={skip+num}',*filters,'format=rgb24'])
    cmd=[FF,'-nostdin','-v','error','-xerror','-hwaccel','none','-threads','2','-ss',str(start//60),'-i',str(path),'-map','0:v:0','-an','-sn','-filter_threads','1','-vf',filt,'-fps_mode','passthrough','-frames:v',str(num),'-threads','1','-f','rawvideo','-pixel_format','rgb24','-']
    raw=sp.check_output(cmd)
    w,h=dimensions
    return np.frombuffer(raw,dtype='u1').reshape(num,h,w,3)


def collect(case,level,final=False):
    media,base=clip(case,level,final)
    dest=CACHE/f"{case['slug']}-{level}.npy"
    pts=centers(case);w,h=SIZE
    x1,y1=(np.min(pts,axis=0)-np.array([w//2,h//2])-4)//2*2
    x2,y2=(np.max(pts,axis=0)+np.array([w//2,h//2])+5)//2*2
    assert x1>=0 and y1>=0 and x2<=SRC[0] and y2<=SRC[1]
    n=len(pts)
    arr=decode(media,case['start']-base,n,[f'crop={x2-x1}:{y2-y1}:{x1}:{y1}',f'scale={YUV}'],(x2-x1,y2-y1))
    data=np.stack([arr[i,y-y1-h//2:y-y1+h//2,x-x1-w//2:x-x1+w//2] for i,(x,y) in enumerate(pts)])
    digest=sha(data.tobytes())
    receipt={'level':level,'clip':str(media),'start':case['start'],'stop':case['stop'],'crop_sha256':digest,'anchors_at_560':case['centres'],'pixel_format':'full-range sRGB-coded RGB8, BT.709 matrix'}
    if final:
        old=json.loads(dest.with_suffix('.json').read_text());assert old['crop_sha256']==digest,(case['slug'],level,old['crop_sha256'],digest)
        dest.with_suffix('.verified.json').write_text(json.dumps(receipt,indent=1)+'\n')
    else:
        np.save(dest,data)
        dest.with_suffix('.json').write_text(json.dumps(receipt,indent=1)+'\n')
        if level==0:
            ctx=decode(media,case['start'],n,[f'scale=448:252:{YUV}'],(448,252))
            np.save(CACHE/f"{case['slug']}-context.npy",ctx)
    print('MATCH' if final else 'COLLECT',case['slug'],level,digest,flush=True)


def template(case):return Image.open(HERE/'labels'/f"panel-{case['slug']}.png").convert('RGB')


def make_frame(case,i,arr,ctx,canvas,pts):
    img=canvas.copy();d=ImageDraw.Draw(img)
    img.paste(Image.fromarray(ctx[i]),(28,22))
    x,y=pts[i];w,h=SIZE
    a,b,c,e=28+(x-w//2)*448//3840,22+(y-h//2)*252//2160,28+(x+w//2)*448//3840,22+(y+h//2)*252//2160
    d.rectangle((a,b,c,e),outline=(130,245,216),width=2)
    tick=case['start']+i; sec,frame=divmod(tick,60)
    txt=f'{sec//60:02d}:{sec%60:02d}:{frame:02d}  /  60 fps'
    d.text((1490,93),txt,font=ImageFont.truetype(FONT,25),fill=(207,216,219))
    for l,table in enumerate(arr):
        patch=Image.fromarray(table[i]);col=5+l*320
        img.paste(patch,(col,357))
        # This is an integer nearest-neighbour enlargement of the exact same source RGB.
        zoom=patch.crop((w//4,h//4,w//4+w//2,h//4+h//2)).resize((w,h),Image.Resampling.NEAREST)
        img.paste(zoom,(col,738))
    return img


def metrics(case,arrays):
    row={'start':case['start'],'stop':case['stop'],'hold':case['hold'],'local_luma_edges':{},'rgb8_abs_difference':{}}
    for l,data in enumerate(arrays):
        rgb=np.asarray(data).astype(np.float32)
        y=rgb[:,:,:,0]*.2126+rgb[:,:,:,1]*.7152+rgb[:,:,:,2]*.0722
        row['local_luma_edges'][str(l)]=round(float((np.abs(np.diff(y,axis=1)).mean()+np.abs(np.diff(y,axis=2)).mean())*.5),4)
        for ref in sorted({0,l-1}):
            if ref<0 or l<=ref:continue
            delta=np.abs(rgb-arrays[ref]);row['rgb8_abs_difference'][f'{ref}-{l}']={'mean':round(float(delta.mean()),4),'p95':int(np.quantile(delta,.95)),'channel_delta_ge_3_percent':round(float((delta>=3).mean()*100),2)}
    return row


def render(cases,partial=None):
    OUT.mkdir(exist_ok=True)
    if partial is not None:
        for case in cases:
            arr=[np.load(CACHE/f"{case['slug']}-{l}.npy",mmap_mode='r') for l in range(partial+1)]
            table=make_frame(case,case['hold']-case['start'],arr,np.load(CACHE/f"{case['slug']}-context.npy",mmap_mode='r'),template(case),centers(case))
            # Keep the displayed column count exact in preliminary samples.
            if partial<5:
                sheet=Image.new('RGB',((partial+1)*320,757),(19,23,27))
                d=ImageDraw.Draw(sheet);d.text((7,10),f"{case['slug']}  /  tick {case['hold']}  /  1:1 and 2x",font=ImageFont.truetype(FONT,22),fill='white')
                sheet.paste(table.crop((0,303,(partial+1)*320,680)),(0,43))
                sheet.paste(table.crop((0,738,(partial+1)*320,1058)),(0,428))
                table=sheet
            table.save(OUT/f"{case['slug']}-0-to-{partial}.png",compress_level=2)
        return
    name=OUT/'R10-look11-DLAA-compare.mp4';tmp=name.with_suffix('.partial.mp4')
    cmd=[FF,'-nostdin','-v','warning','-xerror','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','60','-i','-','-an','-filter_threads','1','-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p10le','-c:v','libx265','-preset','fast','-crf','8','-x265-params','pools=2:frame-threads=1:keyint=120:log-level=error','-tag:v','hvc1','-video_track_timescale','15360','-color_range','tv','-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709','-movflags','+faststart',str(tmp)]
    enc=sp.Popen(cmd,stdin=sp.PIPE);summary={};frames=0
    try:
        for c in cases:
            arr=[np.load(CACHE/f"{c['slug']}-{l}.npy",mmap_mode='r') for l in range(6)]
            ctx=np.load(CACHE/f"{c['slug']}-context.npy",mmap_mode='r')
            canvas=template(c);pts=centers(c);summary[c['slug']]=metrics(c,arr)
            for i in range(len(ctx)):
                im=make_frame(c,i,arr,ctx,canvas,pts)
                count=2
                if c['start']+i==c['hold']:
                    im.save(OUT/f"{c['slug']}-native-pixel.png",compress_level=2);count+=120
                data=im.tobytes()
                for _ in range(count):enc.stdin.write(data)
                frames+=count
    finally:enc.stdin.close()
    if enc.wait()!=0:raise RuntimeError('encoder failed')
    tmp.replace(name);summary['video_frames']=frames
    (OUT/'crop-metrics.json').write_text(json.dumps(summary,indent=2)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('mode',choices=['collect','verify','preview','render'])
    ap.add_argument('--case',choices=[c['slug'] for c in CASES])
    ap.add_argument('--level',type=int,nargs='+',choices=range(6))
    args=ap.parse_args();CACHE.mkdir(exist_ok=True)
    cases=[c for c in CASES if not args.case or c['slug']==args.case]
    if args.mode in ('collect','verify'):
        for c in cases:
            for l in args.level:collect(c,l,args.mode=='verify')
    else:render(cases,args.level[0] if args.mode=='preview' else None)
