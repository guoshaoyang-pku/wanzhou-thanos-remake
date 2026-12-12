"""A half-speed split view. One display frame per source frame. No interpolation."""
from pathlib import Path
import hashlib
import json
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FF = '/data/r10render/look3/tools/ffmpeg'
# First frame of the source GOP, exclusive end, first frame of the shot, frame count.
CLIPS = [
    (1684, 1914, 1704, 206, "稿纸和手指", "1728:828:1260:416"),
    (2800, 2896, 2815, 51, "后撤和落脚",
     "1152:552:'min(2688,1512+6*min(n,17)+36*clip(n-17,0,15)+32*max(n-32,0))':'1160+10*clip(n-15,0,20)'"),
    (5756, 5852, 5776, 62, "脸颊和眼睛", "1728:828:1056:456"),
    (5960, 6066, 5960, 100, "手势和头部", "2400:1150:176:0"),
]


def run(*cmd):
    subprocess.run(list(map(str,cmd)), check=True)


def sha(path):
    with path.open('rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def prepare(staging):
    from PIL import Image, ImageDraw, ImageFont
    staging.mkdir(exist_ok=True, parents=True)
    archive = HERE.parent/'rollout/cloud/out/look6-4k60'
    idx = [Path(shlex.split(line)[1]) for line in (archive/'verified-concat.txt').read_text().splitlines()
           if line.startswith('file ')]
    jobs = sorted(json.loads((archive/'config/recipe.json').read_text())['jobs'], key=lambda row:row['timeline_first'])
    cols = []
    count = us = 0
    for i,(a,b,first,n,label,crop) in enumerate(CLIPS):
        font = '/System/Library/Fonts/HelveticaNeue.ttc'
        bold = ImageFont.truetype(font, 33, index=1)
        base = ImageFont.truetype(font, 27)
        chinese = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 28)
        bar = Image.new('RGB',(1920,80),'#10161c')
        d = ImageDraw.Draw(bar)
        for col, color in enumerate(('#e4ebf0','#ffda9c')):
            x = col*960
            d.text((x+28,38),f'Look {6+col}',fill=color,font=bold,anchor='lm')
            d.text((x+196,40),f'{first/60:05.2f} s',font=base,fill='#b0bbc4',anchor='lm')
            d.text((x+420,40),label,font=chinese,fill='#f2f5f6',anchor='lm')
            d.text((x+920,40),'0.5×',font=base,fill='#b0bbc4',anchor='rm')
        bar.save(staging/f'bar-{i}.png')
        before = count
        for job, file in zip(jobs,idx,strict=True):
            if a <= job['timeline_first'] < b:
                count += job['timeline_last'] - job['timeline_first'] + 1
                end=(count*1_000_000+30)//60
                cols.append(f"file '{file}'\nduration {(end-us)/1e6:.6f}\n")
                us=end
        assert count-before==b-a
    index = staging/'baseline.ffconcat'
    index.write_text(''.join(cols))
    run('ffmpeg','-v','error','-xerror','-y','-f','concat','-safe','0','-i',index,
        '-an','-c:v','copy','-tag:v','hvc1','-video_track_timescale','15360',staging/'look6.mp4')
    (staging/'comparison_reel.py').write_bytes(Path(__file__).read_bytes())


def render():
    order = []
    total = 0
    for i,(a,b,first,n,label,crop) in enumerate(CLIPS):
        args = [FF,'-v','error','-xerror','-y','-filter_complex_threads','4']
        start = (total+first-a)*1000000//60
        total += b-a
        layers = []
        for side in (0,1):
            args += ['-ss', f'{start}us', '-threads', '3', '-i', f'look{side+6}.mp4']
            layers += [f'[{side}:v]setpts=PTS-STARTPTS,split=2[f{side}][c{side}]',
                       f'[f{side}]scale=960:540:flags=lanczos,format=yuv420p,setsar=1[v{side}]',
                       f'[c{side}]crop={crop},scale=960:460:flags=lanczos,format=yuv420p,setsar=1[z{side}]']
        layers += ['[v0][v1]hstack=2[full]','[z0][z1]hstack=2[detail]',
                   '[2:v]scale=1920:80:out_color_matrix=bt709,format=yuv420p,setsar=1[title]',
                   '[full][title][detail]vstack=3,drawbox=x=959:y=0:w=2:h=ih:color=0x151a20:t=fill,setpts=2*PTS[out]']
        dest = f'shot-{i}.mp4'
        run(*args,'-framerate','60','-loop','1','-i',f'bar-{i}.png','-filter_complex',';'.join(layers),
            '-an','-map','[out]','-c:v','libx264','-threads','6','-crf',15,'-preset','fast',
            '-color_primaries','bt709','-color_trc','iec61966-2-1','-colorspace','bt709',
            '-pix_fmt','yuv420p','-bf','0','-r','30','-fps_mode','cfr',
            '-frames:v',n,'-video_track_timescale',15360, dest)
        order.append(f"file '{dest}'\nduration {n/30:.6f}\n")
        print('OK', dest, n, flush=True)
    Path('compare.txt').write_text(''.join(order))
    movie = Path('look6-look7-half-speed.mp4')
    run(FF, '-v','error','-xerror','-y','-f','concat','-safe','0','-i','compare.txt',
        '-c','copy','-video_track_timescale','15360','-movflags','+faststart',movie)
    run(FF, '-v','error','-xerror','-threads','5','-i',movie,'-progress','playback.log','-f','null','-')
    assert [int(line[6:]) for line in Path('playback.log').read_text().splitlines() if line.startswith('frame=')][-1]==419
    print('CHECKED', movie, sha(movie))


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare(Path(sys.argv[2]))
    elif sys.argv[1]=='render':
        render()
