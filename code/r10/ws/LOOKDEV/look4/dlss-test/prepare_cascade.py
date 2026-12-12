"""Generate the intermediate NGX input sequence from a completed first pass.

Mid-resolution SR color is already reconstructed to the centered pixel grid.
Resample it with a new subpixel phase; fetch depth and pixel-space motion
from the corresponding original jittered render position.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def halton(index, base):
    value, denominator = 0.0, 1.0
    while index:
        index, digit = divmod(index, base)
        denominator *= base
        value += digit / denominator
    return value


def read_float(path, height, width, channels):
    return np.memmap(path, dtype="<f4", mode="r").reshape(height, width, channels)


def prepare(source, first_output, dest, low_width, low_height, width, height):
    dest.mkdir(parents=True, exist_ok=True)
    scale_x, scale_y = width / low_width, height / low_height
    yy, xx = np.indices((height, width), dtype=np.float32)
    manifest = []
    phase = 0
    cv2.setNumThreads(2)
    for line in (source / 'frames.tsv').read_text().splitlines():
        frame, low_jx, low_jy, reset = map(float, line.split())
        index = f'{int(frame):04d}'
        phase = 1 if reset else phase + 1
        # A shifted phase avoids coupling the two temporal histories.
        jx, jy = halton(phase + 7, 2) - 0.5, halton(phase + 7, 3) - 0.5
        src_frame = source / 'in_sequence' / index
        dst_frame = dest / 'in_sequence' / index
        dst_frame.mkdir(parents=True, exist_ok=True)
        mid_color = read_float(first_output / f'{index}.rgba32f', height, width, 4)
        # Centered, band-limited reconstruction. Bilinear avoids bicubic
        # halos in HDR; do not sharpen between the network evaluations.
        rgb = cv2.remap(mid_color, xx + jx, yy + jy, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REPLICATE)
        rgb.tofile(dst_frame / 'color.f32')
        mx = (xx + 0.5 + jx) / scale_x - 0.5 - low_jx
        my = (yy + 0.5 + jy) / scale_y - 0.5 - low_jy
        for kind, n_channels in [('depth', 1), ('motion', 2)]:
            values = read_float(src_frame / f'{kind}.f32', low_height, low_width, n_channels)
            guide = cv2.remap(values, mx, my, cv2.INTER_NEAREST,
                              borderMode=cv2.BORDER_REPLICATE)
            if kind == 'motion':
                guide *= np.array([scale_x, scale_y], dtype=np.float32)
            guide.tofile(dst_frame / f'{kind}.f32')
        manifest.append(f'{int(frame)} {jx:.8f} {jy:.8f} {int(reset)}\n')
    (dest / 'frames.tsv').write_text(''.join(manifest))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'first_output', 'dest'):
        p.add_argument(name, type=Path)
    for name in ('low_width', 'low_height', 'width', 'height'):
        p.add_argument(name, type=int)
    prepare(**vars(p.parse_args()))
