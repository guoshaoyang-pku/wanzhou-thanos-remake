"""Summarize how much a second AA stage changes high-sample native 4K output."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from review import luminance, gradient

root = Path(sys.argv[1])
frames = []
for path in sorted((root/'graded/A3-dlaa64').glob('*.png')):
    native = cv2.imread(str(root/'graded/A3-native'/path.name))
    treated = cv2.imread(str(path))
    y0, y1 = luminance(native), luminance(treated)
    diff = np.abs(y1-y0)*255
    edge_strength = gradient(y0)
    edge = edge_strength >= np.quantile(edge_strength[::4,::4], .95)
    delta = np.abs(treated.astype('int16')-native).max(axis=2)
    record = dict(frame=int(path.stem), exact_rgb_pixel_fraction=float(np.mean(delta == 0)),
                  within_one_rgb_code_fraction=float(np.mean(delta <= 1)),
                  max_rgb_diff_p99=float(np.quantile(delta,.99)), luma_mae=float(diff.mean()),
                  native_edge_mae=float(diff[edge].mean()), p95_luma_on_edges=float(np.quantile(diff[edge],.95)))
    frames.append(record)
if not frames:
    raise ValueError('No DLAA64 frames')
warm = frames[4:]
summary = {k:float(np.mean([a[k] for a in warm])) for k in frames[0] if k!='frame'}
out = dict(comparison='Jittered EEVEE native raster 64 samples plus official DLAA, versus unjittered EEVEE native 64 samples',
           field_units='8bit display code, post-composite pre-encode', excluded_initial_frames=4, mean=summary, frames=frames)
(root/'delivery/A3-dlaa64-change.json').write_text(json.dumps(out,indent=2)+'\n')
print(summary)
