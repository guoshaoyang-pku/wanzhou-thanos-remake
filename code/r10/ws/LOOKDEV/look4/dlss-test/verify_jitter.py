"""Measure a true subpixel feature shift against an unjittered same-frame render."""
import argparse
import json
from pathlib import Path

import numpy as np


def luminance(frame):
    info = json.loads((frame / 'info.json').read_text())
    width, height = info['dimensions']
    rgb = np.memmap(frame / 'color.f32', dtype='<f4', mode='r', shape=(height, width, 4))
    light = .2126 * rgb[:, :, 0] + .7152 * rgb[:, :, 1] + .0722 * rgb[:, :, 2]
    return np.log1p(np.maximum(light, 0)), info


def shift(before, after, offsets):
    """Subpixel phase-correlation search. Return geometric translation x-right/y-down."""
    h, w = before.shape
    window = np.outer(np.hanning(h), np.hanning(w))
    fa = np.fft.fft2((before - np.mean(before)) * window)
    fb = np.fft.fft2((after - np.mean(after)) * window)
    cross = fb * np.conj(fa)
    amplitude = abs(cross)
    fy, fx = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(w), indexing='ij')
    radius = np.hypot(fx, fy)
    # Favor frequencies that survive EEVEE's single-sample rasterization in both images.
    weights = (radius > .025) & (radius < .25)
    cross *= weights / np.maximum(amplitude, 1e-5) ** .72
    ey = np.exp(2j * np.pi * np.outer(offsets, np.fft.fftfreq(h)))
    ex = np.exp(2j * np.pi * np.outer(np.fft.fftfreq(w), offsets))
    score = (ey @ cross @ ex).real
    iy, ix = np.unravel_index(np.argmax(score), score.shape)
    return [float(offsets[ix]), float(offsets[iy])]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('centered', type=Path)
    parser.add_argument('jittered', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    before, a = luminance(args.centered)
    after, b = luminance(args.jittered)
    assert a['frame'] == b['frame'] and a['dimensions'] == b['dimensions']
    assert max(abs(np.array(a['sample_offset_top_left']))) < .003
    offsets = np.arange(-1., 1.001, .025)
    height, width = before.shape
    assert (width, height) == (1280, 720)
    measurements = []
    for y in range(96, height-128, 128):
        for x in range(32, width-128, 160):
            roi = np.s_[y:y+128, x:x+128]
            gy,gx = np.gradient(before[roi])
            energy = float(np.mean(gx**2+gy**2))
            if energy < .0001:
                continue
            measurements.append(dict(x=x,y=y,gradient_energy=energy,shift=shift(before[roi],after[roi],offsets)))
    measured = np.median([m['shift'] for m in measurements], axis=0)
    expected = -np.asarray(b['sample_offset_top_left'])
    summary = dict(frame=a['frame'],fit='Median subpixel phase correlation of textured 128px tiles, before to after',
                   sample_offset=b['sample_offset_top_left'],expected_feature_shift=expected.tolist(),
                   measured_feature_shift=measured.tolist(),error_pixels=float(np.linalg.norm(measured-expected)),tiles=measurements)
    args.output.write_text(json.dumps(summary,indent=1)+'\n')
    print('JITTER', {k:v for k,v in summary.items() if k!='tiles'}, len(measurements))


if __name__ == '__main__':
    main()
