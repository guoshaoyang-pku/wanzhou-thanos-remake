"""Compare an independently rendered preview with the delivered look2 frame and its film reference.

Run with a Python that has NumPy and Pillow. The preview folder defaults to ../preview.
Coordinates use a 480 x 270 canvas. Reference framing differs, so the character regions
are placed on corresponding features independently. Background controls compare renders only.
"""
import argparse
import io
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

QA = Path(__file__).resolve().parent
ROLLOUT = QA.parent.parent / 'rollout'
DELIVERED = ROLLOUT.parents[2] / 'review/R10-full-look2-1080p.mp4'
SAMPLE_SIZE = (960, 540)


def luma(rgb):
    return .2126 * rgb[..., 0] + .7152 * rgb[..., 1] + .0722 * rgb[..., 2]

# local frame, full film frame, cached source, (source ROI, render ROI), background and sheet crops.
SAMPLES = {
    'A3': (38, 191, '_src/s_0191.png',
           {'发丝': ((28, 52, 60, 78), (44, 53, 75, 75)),
            '脸颊': ((91, 115, 107, 129), (86, 102, 101, 116))},
           (196, 110, 230, 137), (0, 0, 155, 161), (5, 0, 140, 147)),
    'SHIELD': (1312, 1312, 'src/src_1312.png',
               {'刘海': ((140, 68, 177, 98), (165, 64, 204, 94)),
                '上臂': ((289, 70, 310, 81), (244, 48, 256, 57))},
               (35, 65, 80, 100), (96, 0, 270, 158), (138, 10, 265, 149)),
    'SEG4': (2249, 2249, 'SEG4/src_full/s_2249.png',
             {'背光头发': ((72, 125, 80, 136), (144, 137, 152, 150))},
             (359, 175, 408, 211), (38, 85, 150, 200), (104, 87, 215, 202)),
    'SEG6': (3003, 3003, 'SEG6/src/src_3003.png',
             {'刘海': ((221, 49, 241, 67), (205, 14, 221, 27)),
              '脸颊': ((214, 103, 231, 113), (182, 44, 197, 53))},
             (337, 81, 381, 117), (118, 0, 298, 155), (108, 0, 279, 155)),
}


def frame_image(path, frame):
    command = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-threads', '1', '-filter_threads', '1',
               '-ss', f'{(frame - .4) / 30:.8f}', '-i', str(path), '-an', '-sn',
               '-frames:v', '1', '-c:v', 'png', '-threads', '1', '-f', 'image2pipe', '-']
    return Image.open(io.BytesIO(subprocess.check_output(command))).convert('RGB')


def load_image(path, frame=None):
    input_image = frame_image(path, frame) if path.suffix == '.mp4' else Image.open(path)
    with input_image as image:
        image = image.convert('RGB')
        if image.width * 9 != image.height * 16:
            raise ValueError(f'Unexpected aspect ratio in {path}: {image.size}')
        return image.resize(SAMPLE_SIZE, Image.Resampling.LANCZOS)


def crop(image, box):
    return image.crop(tuple(2 * n for n in box))


def stats(image, box):
    rgb = np.asarray(crop(image, box), dtype=np.float32)
    y = luma(rgb)
    p10, median, p90 = np.percentile(y, [10, 50, 90])
    return dict(Y50=round(float(median), 1), Y90=round(float(p90), 1),
                spread_90_10=round(float(p90 - p10), 1),
                pct_Y245=round(100 * float((y >= 245).mean()), 1),
                mean_RGB=[round(float(x), 1) for x in rgb.mean(axis=(0, 1))])


def delivery_match(image, frame):
    w, h = 320, 180
    baseline = np.asarray(image.resize((w, h), Image.Resampling.BILINEAR), dtype=float)
    distances = {}
    for n in range(frame - 1, frame + 2):
        command = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-threads', '1', '-filter_threads', '1',
                   '-ss', f'{(n - .4) / 30:.8f}', '-i', str(DELIVERED), '-an', '-sn',
                   '-vf', f'scale={w}:{h}:flags=area', '-frames:v', '1', '-pix_fmt', 'rgb24',
                   '-threads', '1', '-f', 'rawvideo', '-']
        pixels = np.frombuffer(subprocess.check_output(command), dtype=np.uint8).reshape(h, w, 3)
        distances[n] = round(float(np.abs(baseline - pixels).mean()), 2)
    if min(distances, key=distances.get) != frame:
        raise ValueError(f'Full movie frame {frame} did not match the expected segment PNG: {distances}')
    return distances


def build_sheet(rows, dest, show_candidate, final=False):
    width, row_h = 350, 228
    heads = ['原片', '当前整片 look2'] + (['修复后整片' if final else '修复预览'] if show_candidate else [])
    sheet = Image.new('RGB', (width * len(heads), row_h * len(rows) + 35), '#1c1c1c')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc', 18)
    for col, head in enumerate(heads):
        draw.text((width * col + 12, 7), head, font=font, fill='#ececec')
    for idx, (tag, frame, crops) in enumerate(rows):
        y = 35 + row_h * idx
        for col, item in enumerate(crops):
            if item is None:
                continue
            item.thumbnail((width - 8, row_h - 28), Image.Resampling.LANCZOS)
            # Enlarge small native crops by the same framing rectangle, using preserved aspect ratio.
            factor = min((width - 8) / item.width, (row_h - 28) / item.height)
            item = item.resize((round(factor * item.width), round(factor * item.height)), Image.Resampling.LANCZOS)
            sheet.paste(item, (width * col + (width - item.width) // 2, y))
        draw.text((12, y + row_h - 25), f'{tag}  ·  {frame / 30:.2f} s', font=font, fill='#e0e0e0')
    sheet.save(dest, quality=92)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preview-dir', type=Path, default=QA.parent / 'preview')
    parser.add_argument('--final-video', type=Path, help='Measure decoded frames from both finished videos')
    parser.add_argument('--output-dir', type=Path, default=QA)
    args = parser.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    results, rows, completed = {}, [], 0
    for tag, (local, full, ref_path, regions, background, ref_crop, shot_crop) in SAMPLES.items():
        filename = f'f_{local:04d}.png'
        paths = dict(reference=ROLLOUT / 'lighting' / ref_path,
                     look2=ROLLOUT / 'cloud/out/look2b' / tag / filename)
        cand = args.preview_dir / tag / filename
        match = delivery_match(load_image(paths['look2']), full)
        if args.final_video:
            paths.update(look2=DELIVERED, preview=args.final_video)
        elif cand.is_file():
            paths['preview'] = cand
        if 'preview' in paths:
            completed += 1
        imgs = {key: load_image(path, full) for key, path in paths.items()}
        regions_data = {}
        for label, (reference_box, render_box) in regions.items():
            regions_data[label] = dict(reference_box=reference_box, render_box=render_box,
                                       values={k: stats(im, reference_box if k == 'reference' else render_box)
                                               for k, im in imgs.items()})
        control = {k: stats(im, background) for k, im in imgs.items() if k != 'reference'}
        if 'preview' in imgs:
            p = np.asarray(crop(imgs['preview'], background), dtype=float)
            b = np.asarray(crop(imgs['look2'], background), dtype=float)
            control['mean_absolute_luma_change'] = round(float(np.abs(luma(p - b)).mean()), 2)
        results[tag] = dict(local_frame=local, full_frame=full, seconds=round(full / 30, 3),
                            inputs={k: str(v) for k, v in paths.items()}, delivered_RGB_MAD=match,
                            regions=regions_data, background_box=background, background=control)
        crops = [crop(imgs['reference'], ref_crop), crop(imgs['look2'], shot_crop)]
        crops.append(crop(imgs['preview'], shot_crop) if 'preview' in imgs else None)
        rows.append((tag, full, crops))
    name = 'encoded-comparison' if args.final_video else ('comparison' if completed else 'baseline')
    (out / f'{name}.json').write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    lines = ['# 挽昼材质抽帧比较', '',
             '同一镜头的两版渲染使用相同的取样框。原片构图不同，在对应部位单独取样。'
             '下表为 960×540 显示图像上的 Rec.709 亮度码值（0–255）。'
             '接近白色的占比按 Y ≥ 245 计算。亮度跨度取 P90 减 P10，表示当前小区域内的明暗层次。', '',
             '| 镜头与部位 | 版本 | 亮度中位数 | 接近白色 | 亮度跨度 | 平均 RGB |',
             '|---|---|---:|---:|---:|---|']
    titles = {'reference': '原片', 'look2': '当前整片', 'preview': '修复预览'}
    for tag, values in results.items():
        for region, data in values['regions'].items():
            for version, v in data['values'].items():
                rgb = '/'.join(str(round(c)) for c in v['mean_RGB'])
                lines.append(f"| {tag} · {values['seconds']:.2f} s · {region} | {titles[version]} | "
                             f"{v['Y50']:.1f} | {v['pct_Y245']:.1f}% | {v['spread_90_10']:.1f} | {rgb} |")
    if completed:
        lines.extend(['', '| 镜头 | 背景亮度中位数（当前整片 → 修复预览） | 背景亮度平均绝对变化 |',
                      '|---|---:|---:|'])
        for tag, values in results.items():
            c = values['background']
            if 'preview' in c:
                lines.append(f"| {tag} | {c['look2']['Y50']:.1f} → {c['preview']['Y50']:.1f} | "
                             f"{c['mean_absolute_luma_change']:.2f} |")
    extra = [('SHIELD', 1325, '刘海', (172, 98, 202, 124)),
             ('SEG3', 1535, '刘海', (208, 34, 250, 58)),
             ('SEG5', 2503, '刘海', (199, 55, 240, 83)),
             ('SEG5', 2550, '全帧（发光盾环）', (0, 0, 480, 270))]
    extra_lines = []
    for tag, local, label, box in extra:
        key = f'{tag}/f_{local:04d}.png'
        if args.final_video:
            base = crop(load_image(DELIVERED, local), box)
            new = crop(load_image(args.final_video, local), box)
        else:
            if not (args.preview_dir / key).is_file():
                continue
            base = crop(load_image(ROLLOUT / 'cloud/out/look2b' / key), box)
            new = crop(load_image(args.preview_dir / key), box)
        a, b = (luma(np.asarray(im, dtype=float)) for im in (base, new))
        change = float(np.abs(a - b).mean())
        extra_lines.append(f"| {tag} · {local / 30:.2f} s · {label} | {100 * (a >= 245).mean():.1f}% → "
                           f"{100 * (b >= 245).mean():.1f}% | {np.median(a):.1f} → {np.median(b):.1f} | {change:.4f} |")
    if extra_lines:
        lines.extend(['', '| 补充取样 | 接近白色（当前整片 → 修复预览） | 亮度中位数 | 亮度平均绝对变化 |',
                      '|---|---:|---:|---:|', *extra_lines])
    lines.extend(['', '整片时间轴按 30 fps 计数，首帧为第 0 帧。'
                  'A3 本地第 38 帧对应整片第 191 帧，另外三个镜头的场景帧号与整片帧号一致。'
                  '每个修复前样张均对照交付 MP4 的对应帧及前后各一帧，'
                  '逐项比较时对应帧均具有最低的平均 RGB 绝对差。所有取样框和原始数值保存在同名 JSON。'])
    if args.final_video:
        lines = [line.replace('修复预览', '修复后整片') for line in lines]
    (out / f'{name}.md').write_text('\n'.join(lines) + '\n')
    build_sheet(rows, out / f'{name}.jpg', completed > 0, final=bool(args.final_video))
    print(f'{completed}/{len(SAMPLES)} candidate frames. {out / name}')


if __name__ == '__main__':
    main()
