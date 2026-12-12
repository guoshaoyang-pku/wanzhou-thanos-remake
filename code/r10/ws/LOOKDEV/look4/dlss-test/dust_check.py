"""Measure the one- and two-pass renders inside the independently isolated dust footprint."""
import json
from pathlib import Path
import sys
import cv2
import numpy as np

from review import luminance


def bounded(path):
    image = np.memmap(path, '<f4', 'r').reshape(2160, 3840, 4)
    y = 0.2126*image[:,:,0] + 0.7152*image[:,:,1] + 0.0722*image[:,:,2]
    return y/(1+np.maximum(y, 0))


root = Path(sys.argv[1])
frame = 747
control = root/'diagnostic/SEG2-dust-off'
input_dir = root/'inputs1024/SEG2-dust/reference/0747'
settings = json.loads((control/'volume-check.json').read_text())
diff = np.abs(bounded(input_dir/'color.f32') - bounded(control/'reference/0747/color.f32'))
yy, xx = np.ogrid[:2160, :3840]
region = (xx >= 1650) & (xx < 2250) & (yy >= 1680) & (yy < 2040)
mask = (diff > settings['noise_floor']) & region
assert mask.sum() > 1000


def load(mode, index):
    img = cv2.imread(str(root/'graded'/f'SEG2-dust-{mode}'/f'{index:04}.png'))
    return img, luminance(img)


native_color, reference = load('native', frame)
_, previous_reference = load('native', frame-1)
result = {}
for mode in ('direct', 'double'):
    _, y = load(mode, frame)
    _, prev = load(mode, frame-1)
    error = 255*np.abs(y-reference)
    change_error = 255*np.abs((y-prev)-(reference-previous_reference))
    result[mode] = dict(masked_luma_mae_8bit=float(error[mask].mean()),
                        masked_luma_p95_8bit=float(np.quantile(error[mask], .95)),
                        masked_temporal_delta_mae_8bit=float(change_error[mask].mean()))
out = root/'delivery'
report = dict(footprint_source='Only five volume puffs disabled; all eight solid particles retained',
              frame=frame, crop_xywh=[1650,1680,600,360], threshold_bounded_linear_luma=settings['noise_floor'],
              mask_pixels_in_crop=int(mask.sum()), retained_fraction_of_total_dust_signal=float(diff[region].sum()/diff.sum()),
              errors_against_native_in_identified_dust_footprint=result,
              note='Spatial footprint of a controlled native ablation at frame 747. Error includes reconstruction of background in the same pixels; it does not by itself prove temporal ghosting.')
(out/'dust-diagnostic.json').write_text(json.dumps(report, indent=2)+'\n')
thumbs = []
for mode in ('native','direct','double'):
    color, _ = load(mode, frame)
    thumbs.append(color[1680:2040,1650:2250])
heat = (np.clip(diff[1680:2040,1650:2250]/max(1e-5, np.quantile(diff[mask],.95)),0,1)*255).astype('uint8')
overlay = cv2.addWeighted(thumbs[0], .55, cv2.applyColorMap(heat, cv2.COLORMAP_INFERNO), .65, 0)
thumbs.append(overlay)
canvas = np.zeros((800,1200,3),'uint8')
for i, (label, thumb) in enumerate(zip(['Native 4K', 'DLSS SR: one pass', 'DLSS SR: two passes',
                                          'Native: volume contribution'], thumbs)):
    x, y = (i%2)*600, (i//2)*400
    canvas[y+40:y+400,x:x+600] = thumb
    cv2.putText(canvas,label,(x+12,y+27),cv2.FONT_HERSHEY_SIMPLEX,.68,(230,230,230),1,cv2.LINE_AA)
cv2.imwrite(str(out/'dust-f747.png'),canvas,[cv2.IMWRITE_PNG_COMPRESSION,3])
print(json.dumps(report), flush=True)
