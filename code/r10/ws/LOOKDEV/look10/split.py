"""Matched playback. Render only on the cluster. Local preparation writes small labels."""
import hashlib, subprocess, sys, json
from pathlib import Path

FF='/data/r10render/look3/tools/ffmpeg'
NATIVE='de4d259360cf53a26ad68d6d4204d550902f98dfd3cd714f2c1ec9ac305ebc7a'
# Tick, frame count, crop width/height/x/y, still tick, section title.
SETS={
    'detail':(('原生 4K','4K DLAA'),[
        (338,105,'960:460:236:452',382,'眼睛与发丝'),
        (1176,102,'960:460:1342:686',1210,'高速交手'),
        (6070,100,'960:460:1330:618',6128,'胡须与眼周')]),
    'action':(('Look 9','Look 10'),[
        (5210,160,'2672:1280:712:324',5344,'角力与回压'),
        (5370,78,'2640:1264:954:270',5438,'收肘蓄力'),
        (5448,150,'2736:1310:902:408',5472,'失衡与落地')])
}
def hashfile(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):
            h.update(chunk)
    return h.hexdigest()

def call(*args):
    subprocess.run(list(map(str,args)),check=True)

def prepare(out):
    from PIL import Image, ImageDraw, ImageFont
    fnt='/System/Library/Fonts/HelveticaNeue.ttc'
    cn='/System/Library/Fonts/STHeiti Medium.ttc'
    zh=ImageFont.truetype(cn,30)
    sub=ImageFont.truetype(cn,22)
    latin=ImageFont.truetype(fnt,25)
    for name,(labels,shots) in SETS.items():
        for i,(t,n,crop,s,title) in enumerate(shots):
            bar=Image.new('RGB',(1920,80),'#0f1319')
            p=ImageDraw.Draw(bar)
            for j,label in enumerate(labels):
                x=j*960
                p.text((x+32,40),label,anchor='lm',font=zh,fill=['#e3e9ef','#f9ce8d'][j])
                p.text((x+260,40),title,anchor='lm',font=zh,fill='#e2e5e9')
                p.text((x+650,40),'原尺寸局部' if name=='detail' else '局部放大',font=sub,anchor='rm',fill='#adbbc9')
                p.text((x+916,40),'0.5×',anchor='rm',font=latin,fill='#adbbc9')
            bar.save(out/f'{name}-{i}.png')

def compare(name,left,right,digest):
    assert hashfile(left)==NATIVE and hashfile(right)==digest
    labels,shots=SETS[name]
    order=[]
    for i,(a,n,crop,t,title) in enumerate(shots):
        args=[FF,'-nostdin','-v','error','-xerror','-y','-filter_complex_threads','3']
        lines=[]
        for j,source in enumerate((left,right)):
            args+=['-ss',f'{a*1000000//60}us','-threads','3','-i',source]
            lines+=[f'[{j}:v]setpts=PTS-STARTPTS,split=2[v{j}][z{j}]',
                    f'[v{j}]scale=960:540:flags=lanczos,setsar=1,format=yuv420p[full{j}]',
                    f'[z{j}]crop={crop},scale=960:460:flags=lanczos,setsar=1,format=yuv420p[detail{j}]']
        lines+=['[full0][full1]hstack=inputs=2[wide]',
                '[detail0][detail1]hstack=inputs=2[close]',
                '[2:v]scale=1920:80:out_color_matrix=bt709,format=yuv420p,setsar=1[bar]',
                '[wide][bar][close]vstack=inputs=3,drawbox=x=959:y=0:w=2:h=ih:color=0x111722:t=fill,setpts=2*PTS[out]']
        part=f'{name}-{i}.mp4'
        call(*args,'-framerate','60','-loop','1','-i',f'{name}-{i}.png','-filter_complex',';'.join(lines),
            '-an','-map','[out]','-c:v','libx264','-preset','fast','-crf',13,'-threads',5,
            '-color_primaries','bt709','-color_trc','iec61966-2-1','-colorspace','bt709',
            '-pix_fmt','yuv420p','-r','30','-bf',0,'-fps_mode','cfr','-frames:v',n,'-video_track_timescale',15360,part)
        order.append(f"file '{part}'\nduration {n/30:.7f}\n")
        print('DONE',name,i,a,n,flush=True)
    idx=Path(name+'.txt')
    idx.write_text(''.join(order))
    movie=f'{name}-half-speed.mp4'
    call(FF,'-v','error','-xerror','-y','-f','concat','-safe','0','-i',idx,'-c','copy',
         '-video_track_timescale',15360,'-movflags','+faststart',movie)
    log=Path(f'{name}-progress')
    call(FF,'-v','error','-xerror','-threads',4,'-i',movie,'-progress',log,'-f','null','-')
    count=[int(s[6:]) for s in log.read_text().splitlines() if s.startswith('frame=')][-1]
    assert count==sum(q[1] for q in shots)
    meta={'movie':movie,'sha256':hashfile(movie),'sources':[NATIVE,digest],
          'labels':labels,'shots':shots,'frames':count,'fps':30}
    Path(f'{name}.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print('OK',movie,meta['sha256'],flush=True)

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare(Path(sys.argv[2]))
    else:compare(*sys.argv[1:])
