"""Sample the exact 60 Hz delivery timestamps in both local HEVC masters."""
import argparse
import io
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3] / 'review'
DEST = ROOT / 'qa' / 'look8'
# Current and previous encodes use exactly the same crop for each row.
FRAMES = [
    (3658, '小挽昼和落地的盾', (1330, 0, 2208, 1242)),
    (5344, '切到反打时的握把与光环', (0, 0, 3840, 2160)),
    (5404, '腾空交手时的手臂和道具', (0, 0, 3840, 2160)),
    (5680, '林德薇恩在远景停步', (0, 0, 3840, 2160)),
    (6620, '胡须和真实唇线', (1420, 480, 1248, 702)),
]


def extract(path, tick, crop):
    x, y, width, height = crop
    opts = ('ffmpeg', '-v', 'error', '-xerror', '-threads', '1',
            '-ss', f'{(tick*1000000//60)/1e6:.6f}', '-i', str(path), '-map', '0:v:0',
            '-an', '-frames:v', '1', '-filter_threads', '1', '-vf',
            f'crop={width}:{height}:{x}:{y},scale=960:540:flags=lanczos,format=rgb24',
            '-c:v', 'png', '-threads', '1', '-f', 'image2pipe', '-')
    return Image.open(io.BytesIO(subprocess.check_output(opts))).convert('RGB')


def sheet(versions):
    DEST.mkdir(parents=True, exist_ok=True)
    w = 960 * len(versions) + (len(versions)-1) * 12 + 48
    h = 92 + len(FRAMES)*608 + 24
    page = Image.new('RGB', (w, h), '#101318')
    pen = ImageDraw.Draw(page)
    latin = '/System/Library/Fonts/HelveticaNeue.ttc'
    title = ImageFont.truetype(latin, 40, index=1)
    time_font = ImageFont.truetype(latin, 26)
    label = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 26)
    for col, version in enumerate(versions):
        movie = ROOT / f'R10-full-look{version}-4K60-HEVC.mp4'
        x = 24 + col * 972
        pen.text((x, 24), f'Look {version}', font=title,
                 fill='#f2d5a4' if version == 8 else '#e0e5ee')
        for r, (tick, description, rect) in enumerate(FRAMES):
            y = 92 + r * 608
            frame = extract(movie, tick, rect)
            page.paste(frame, (x, y+54))
            if not col:
                minutes, sec = divmod(tick/60, 60)
                pen.line((24, y, w-24, y), fill='#39414d', width=1)
                pen.text((x, y+11), f'{int(minutes):02d}:{sec:05.2f}', font=time_font, fill='#c3ccda')
                pen.text((x+145, y+12), description, font=label, fill='#f6f6f6')
    return page


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', action='store_true')
    args = parser.parse_args()
    versions = [7] if args.baseline else [7, 8]
    result = sheet(versions)
    target = Path('/tmp/wz8/look7.jpg') if args.baseline else DEST/'look7-look8.jpg'
    result.save(target, quality=95, subsampling=0, optimize=True)
    print(target)
