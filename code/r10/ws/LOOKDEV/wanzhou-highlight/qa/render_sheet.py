"""Make the compact before / after still from the delivered video and candidate PNGs or finished video."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from compare import DELIVERED, QA, frame_image

# Bounding boxes use a 480 x 270 coordinate grid and a shared 16:9 aspect ratio.
SHOTS = [('A3', 38, 191, (0, 9, 240, 144)),
         ('SHIELD', 1312, 1312, (113, 18, 337, 144)),
         ('SEG6', 3003, 3003, (92, 0, 300, 117))]


def tile(image, box):
    x, y, right, bottom = box
    return image.crop((round(image.width * x / 480), round(image.height * y / 270),
                       round(image.width * right / 480), round(image.height * bottom / 270))
                      ).resize((416, 234), Image.Resampling.LANCZOS)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--preview-dir', type=Path, default=QA.parent / 'preview')
    parser.add_argument('--final-video', type=Path)
    args = parser.parse_args()
    sheet = Image.new('RGB', (836, 746), '#202123')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 21)
    for x, title in [(208, '调整前'), (628, '调整后')]:
        draw.text((x, 19), title, font=font, anchor='mm', fill='#f0efea')
    for row, (tag, local, full, box) in enumerate(SHOTS):
        original = frame_image(DELIVERED, full)
        if args.final_video:
            candidate = frame_image(args.final_video, full)
        else:
            with Image.open(args.preview_dir / tag / f'f_{local:04d}.png') as image:
                candidate = image.convert('RGB')
        y = 36 + row * 238
        sheet.paste(tile(original, box), (0, y))
        sheet.paste(tile(candidate, box), (420, y))
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.destination, quality=93, subsampling=0)


if __name__ == '__main__':
    main()
