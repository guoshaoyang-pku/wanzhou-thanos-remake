"""A half-speed split view. One display frame per source frame. No interpolation."""
from pathlib import Path
import hashlib
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FF = '/data/r10render/look3/tools/ffmpeg'
# 60 Hz master, first frame, frame count, title, crop
CLIPS = [
    (3536, 150, "小挽昼和落地的盾", "2208:1058:1250:0"),
    (5072, 138, "电锯接触刀面", "2256:1080:880:500"),
    (5210, 160, "反打的手腕和刀面", "2256:1080:1510:540"),
    (5370, 228, "交手和道具位置", "2976:1426:550:140"),
    (5598, 178, "林德薇恩的步速", "1920:920:352:210"),
    (6554, 124, "胡须和唇线", "1152:552:1440:704"),
]


def run(*cmd):
    subprocess.run(list(map(str,cmd)), check=True)


def sha(path):
    with path.open('rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def prepare(staging):
    from PIL import Image, ImageDraw, ImageFont
    staging.mkdir(exist_ok=True, parents=True)
    for i,(first,n,label,crop) in enumerate(CLIPS):
        font = '/System/Library/Fonts/HelveticaNeue.ttc'
        bold = ImageFont.truetype(font, 33, index=1)
        base = ImageFont.truetype(font, 27)
        chinese = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 28)
        bar = Image.new('RGB',(1920,80),'#10161c')
        d = ImageDraw.Draw(bar)
        for col, color in enumerate(('#e4ebf0','#ffda9c')):
            x = col*960
            d.text((x+28,38),f'Look {7+col}',fill=color,font=bold,anchor='lm')
            d.text((x+196,40),f'{first/60:05.2f} s',font=base,fill='#b0bbc4',anchor='lm')
            d.text((x+420,40),label,font=chinese,fill='#f2f5f6',anchor='lm')
            d.text((x+920,40),'0.5×',font=base,fill='#b0bbc4',anchor='rm')
        bar.save(staging/f'bar-{i}.png')
    (staging/'comparison_reel.py').write_bytes(Path(__file__).read_bytes())


def render():
    order = []
    for i,(first,n,label,crop) in enumerate(CLIPS):
        args = [FF,'-v','error','-xerror','-y','-filter_complex_threads','4']
        start = first*1000000//60
        layers = []
        for side in (0,1):
            args += ['-ss', f'{start}us', '-threads', '3', '-i', f'look{side+7}.mp4']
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
    movie = Path('look7-look8-half-speed.mp4')
    run(FF, '-v','error','-xerror','-y','-f','concat','-safe','0','-i','compare.txt',
        '-c','copy','-video_track_timescale','15360','-movflags','+faststart',movie)
    run(FF, '-v','error','-xerror','-threads','5','-i',movie,'-progress','playback.log','-f','null','-')
    assert [int(line[6:]) for line in Path('playback.log').read_text().splitlines() if line.startswith('frame=')][-1]==sum(c[1] for c in CLIPS)
    print('CHECKED', movie, sha(movie))


if __name__=='__main__':
    if sys.argv[1]=='prepare':
        prepare(Path(sys.argv[2]))
    elif sys.argv[1]=='render':
        render()
