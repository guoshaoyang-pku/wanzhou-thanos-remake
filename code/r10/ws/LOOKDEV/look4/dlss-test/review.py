"""Measure graded frames against their native render and build 30 fps review media."""
import argparse
import json
import math
from pathlib import Path
import subprocess

import cv2
import numpy as np


FFMPEG = '/data/r10render/look3/tools/ffmpeg'
# Pixel origins of original-resolution 640 x 574 crops, chosen once for each shot.
SHOTS = {'A3': (35, 50, 380, 420), 'CLASH': (598, 613, 1660, 720),
         'SEG2-dust': (742, 753, 1650, 1580)}
MODES = ('native', 'direct', 'double')
LABELS = {'native': 'Native 4K', 'direct': 'DLSS SR, one pass',
          'double': 'DLSS SR, two passes', 'quality': 'DLSS SR, Quality', 'dlaa': 'NVIDIA DLAA', 'dlaa64': '64 samples + DLAA'}
RATIOS = {'native': '3840 x 2160 | 64 samples', 'direct': '720p  >  2160p',
          'double': '720p  >  1440p  >  2160p', 'quality': '1440p  >  2160p', 'dlaa': '2160p  >  2160p | 1 sample', 'dlaa64': '2160p  >  2160p | 64 samples'}


def command(args, **kwargs):
    return subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', *args], check=True, **kwargs)


def encode_options():
    return ['-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '13', '-threads', '4',
            '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-colorspace', 'bt709',
            '-color_trc', 'bt709', '-movflags', '+faststart']


def luminance(bgr):
    return cv2.transform(bgr.astype(np.float32)/255,
                         np.array([[0.0722, 0.7152, 0.2126]], np.float32))


def gradient(y):
    return cv2.magnitude(cv2.Sobel(y, cv2.CV_32F, 1, 0, ksize=3),
                         cv2.Sobel(y, cv2.CV_32F, 0, 1, ksize=3))


def ssim(a, b):
    def blur(p):
        return cv2.GaussianBlur(p, (11, 11), 1.5)
    ma, mb = blur(a), blur(b)
    va, vb, cov = blur(a*a)-ma*ma, blur(b*b)-mb*mb, blur(a*b)-ma*mb
    out = (2*ma*mb+0.0001)*(2*cov+0.0009) / ((ma*ma+mb*mb+0.0001)*(va+vb+0.0009))
    return float(out[5:-5, 5:-5].mean())


def metrics(ref, sample, previous_err, src_grad, edge_pixels, crop):
    diff = sample - ref
    g = gradient(sample)
    mse = float(np.mean(diff*diff))
    temporal = None if previous_err is None else float(np.abs(diff-previous_err).mean()*255)
    return {'psnr_y_db': -10*math.log10(max(1e-15, mse)), 'ssim_y': ssim(ref, sample),
            'luma_mae_8bit': float(np.abs(diff).mean()*255),
            'edge_mae_8bit': float(np.abs(diff[edge_pixels]).mean()*255),
            'detail_crop_mae_8bit': float(np.abs(diff[crop]).mean()*255),
            'edge_contrast_ratio': float(g[edge_pixels].mean()/max(1e-12, src_grad[edge_pixels].mean())),
            'temporal_delta_mae_8bit': temporal}, diff


def label(canvas, text, x, y, size, color):
    cv2.putText(canvas, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)


def panel(tag, frame, modes, frames):
    _, _, x, y = SHOTS[tag]
    canvas = np.zeros((1080, 1920, 3), np.uint8)
    for i, (mode, picture) in enumerate(zip(modes, frames)):
        left = i*640
        label(canvas, LABELS[mode], left+12, 30, 0.78, (245, 245, 245))
        label(canvas, RATIOS[mode], left+12, 56, 0.57, (190, 190, 190))
        full = cv2.resize(picture, (640, 360), interpolation=cv2.INTER_AREA)
        cv2.rectangle(full, (x//6, y//6), ((x+640)//6, (y+574)//6), (100, 215, 255), 1)
        canvas[66:426, left:left+640] = full
        label(canvas, f'{tag}   frame {frame}   |   1:1 detail', left+12, 469, .59, (215, 215, 215))
        canvas[492:1066, left:left+640] = picture[y:y+574, x:x+640]
    return canvas


def collect(root, tag, comparison):
    first, last, crop_x, crop_y = SHOTS[tag]
    crop = np.s_[crop_y:crop_y+574, crop_x:crop_x+640]
    modes = {'shot': MODES, 'quality': ('native', 'direct', 'quality'),
             'dlaa': ('native', 'quality', 'dlaa'),
             'dlaa64': ('native', 'dlaa', 'dlaa64')}[comparison]
    extra = comparison != 'shot'
    stem = tag + (f'-{comparison}' if extra else '')
    if extra:
        last = first + len(list((root/'graded'/f'{tag}-{comparison}').glob('*.png'))) - 1
    if last < first:
        raise ValueError('Missing input frames')
    work = root/'review-parts'
    view = root/'delivery'
    work.mkdir(exist_ok=True)
    view.mkdir(exist_ok=True)
    comp = work/f'{stem}-compare.mp4'
    encoder = subprocess.Popen([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
                                '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080',
                                '-framerate', '30', '-i', '-', *encode_options(), str(comp)],
                               stdin=subprocess.PIPE)
    rows, past = [], {}
    for frame in range(first, last+1):
        colors = [cv2.imread(str(root/'graded'/f'{tag}-{m}'/f'{frame:04d}.png')) for m in modes]
        if any(v is None or v.shape != (2160, 3840, 3) for v in colors):
            raise ValueError(f'{tag} {frame} missing or wrong size')
        if not np.any(colors[0]):
            raise ValueError('Blank native reference')
        # Blend raw sources can flash uniformly on a designed hit. Report
        # only the highest-contrast pixels with nonzero native gradient.
        ref = luminance(colors[0])
        src_grad = gradient(ref)
        edges = src_grad >= max(float(np.quantile(src_grad[::4, ::4], .95)), .0001)
        if not edges.any():
            edges = np.ones_like(src_grad, dtype=bool)
        for mode, img in zip(modes[1:], colors[1:]):
            new_shot = (frame == first or (tag == 'SEG2-dust' and frame == 743))
            m, err = metrics(ref, luminance(img), None if new_shot else past.get(mode), src_grad, edges, crop)
            rows.append(dict(frame=frame, mode=mode, **m))
            past[mode] = err
        preview = panel(tag, frame, modes, colors)
        encoder.stdin.write(preview.tobytes())
        if frame == (38 if tag == 'A3' else first + (last-first)//2):
            cv2.imwrite(str(view/f'{stem}-detail.png'), preview, [cv2.IMWRITE_PNG_COMPRESSION, 3])
    encoder.stdin.close()
    if encoder.wait():
        raise RuntimeError('Comparison video encode failed')
    for mode in modes:
        method_part = work/f'{tag}-{mode}.mp4'
        if extra and mode != comparison:
            continue
        command(['-framerate', '30', '-start_number', str(first), '-i',
                 str(root/'graded'/f'{tag}-{mode}'/'%04d.png'), '-frames:v', str(last-first+1),
                 '-vf', 'scale=out_color_matrix=bt709', *encode_options(), str(method_part)])
    avg = {}
    for mode in modes[1:]:
        available = [x for x in rows if x['mode'] == mode and x['frame'] >= first+4]
        avg[mode] = {k: float(np.mean([r[k] for r in available if r[k] is not None]))
                     for k in available[0] if k not in ('frame','mode')}
    (view/f'{stem}-metrics.json').write_text(json.dumps({
        'shot': tag, 'first': first, 'last': last, 'source': 'graded PNG, pre-encoding',
        'summary_skip_initial_frames': 4, 'mean': avg, 'all_frames': rows}, indent=2)+'\n')
    print(stem, json.dumps(avg), flush=True)


def join(root, tags):
    work, dest = root/'review-parts', root/'delivery'
    for mode in [*MODES, 'compare']:
        parts = [work/f'{tag}-{mode}.mp4' for tag in tags]
        output = dest/f'4k-{mode}.mp4' if mode != 'compare' else dest/'comparison-1080p.mp4'
        concat(work, parts, output)
    for mode in ('quality', 'dlaa', 'dlaa64'):
        if (work/f'A3-{mode}-compare.mp4').exists():
            concat(work, [work/f'A3-{mode}-compare.mp4'], dest/f'A3-{mode}-comparison.mp4', 8)
            concat(work, [work/f'A3-{mode}.mp4'], dest/f'A3-{mode}-4k.mp4', 8)


def concat(work, parts, output, repeat=4):
    playlist = work/f'{output.stem}-parts.txt'
    playlist.write_text(''.join(f"file '{path.resolve()}'\n" for path in parts for _ in range(repeat)))
    command(['-f', 'concat', '-safe', '0', '-i', str(playlist), '-c', 'copy',
             '-movflags', '+faststart', str(output)])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('root', type=Path)
    ap.add_argument('action', choices=('shot','quality','dlaa','dlaa64','join'))
    ap.add_argument('tags', nargs='+')
    a = ap.parse_args()
    cv2.setNumThreads(4)
    if a.action == 'join':
        join(a.root.resolve(), a.tags)
    else:
        for shot in a.tags:
            collect(a.root.resolve(), shot, a.action)
