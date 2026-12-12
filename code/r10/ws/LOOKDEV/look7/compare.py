"""Sample the exact 60 Hz delivery timestamps in both local HEVC masters."""
import argparse
import io
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3] / 'review'
DEST = ROOT / 'qa' / 'look7'
# Current and previous encodes use exactly the same crop for each row.
FRAMES = [
    (1860, '稿纸背面的透字和纸边', (1300, 242, 1536, 864)),
    (2862, '收步时的重心和脚底接触', (2496, 1092, 1344, 756)),
    (5805, '反应近景的脸颊和肩部高光', (640, 128, 2560, 1440)),
    (6008, '小挽昼的手势和取景', (0, 0, 3840, 2160)),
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
                 fill='#f2d5a4' if version == 7 else '#e0e5ee')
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
    versions = [6] if args.baseline else [6, 7]
    result = sheet(versions)
    target = Path('/tmp/wz7-review/old.jpg') if args.baseline else DEST/'look6-look7.jpg'
    result.save(target, quality=95, subsampling=0, optimize=True)
    print(target)
