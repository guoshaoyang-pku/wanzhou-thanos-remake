"""Separate EEVEE sampling, output pass and resolution differences at A3 frame 38."""
import argparse
import json
from pathlib import Path

import numpy as np


def image(folder):
    meta = json.loads((folder / 'info.json').read_text())
    w, h = meta['dimensions']
    a = np.memmap(folder / 'color.f32', '<f4', 'r', shape=(h, w, 4))[:, :, :3]
    if (w, h) == (3840, 2160):
        # Equal area average in linear light to compare the same display footprint.
        a = a.reshape(720, 3, 1280, 3, 3).mean(axis=(1, 3))
    return a


def metrics(a, b):
    luminance = np.array([.2126, .7152, .0722], dtype=np.float32)
    ya = a @ luminance
    yb = b @ luminance
    bounded = np.abs(ya / (1 + ya) - yb / (1 + yb))
    return dict(mean_linear_luma_difference=float(np.mean(ya-yb)), mean_bounded_luma_abs=float(bounded.mean()),
                p95_bounded_luma_abs=float(np.percentile(bounded, 95)), max_rgb_abs=float(np.max(np.abs(a-b))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    root = args.root
    control = root / 'A3-control'
    sources = {
        '72-jitter1': root / 'A3/in_sequence/0038',
        '72-center1': control / 'same-raster-1/in_sequence/0038',
        '72-center64-vector': control / 'same-raster-64-vectors/in_sequence/0038',
        '72-center64-combined': control / 'same-raster-64/reference/0038',
        '216-center64-combined': root / 'A3/reference/0038'}
    images = {k:image(v) for k,v in sources.items()}
    averages = {k:v.mean(axis=(0,1),dtype=np.float64).tolist() for k,v in images.items()}
    pairs = [('72-center1','72-jitter1'),('72-center1','72-center64-vector'),('72-center64-vector','72-center64-combined'),
             ('72-center64-combined','216-center64-combined'),('72-jitter1','216-center64-combined')]
    pairs = {f'{a}_minus_{b}':metrics(images[a],images[b]) for a,b in pairs}
    report = dict(frame=38,units='Scene-linear RGB and rec.709 linear luminance; 4K box averaged in linear light to 720p',mean_rgb=averages,pair_metrics=pairs)
    (control / 'sampling-check.json').write_text(json.dumps(report,indent=1)+'\n')
    print(json.dumps(report,indent=1))


if __name__ == '__main__':
    main()
