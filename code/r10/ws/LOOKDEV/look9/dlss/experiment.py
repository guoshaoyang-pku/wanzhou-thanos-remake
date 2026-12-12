"""Render repeat-NGX exposures with original per-frame motion and depth."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import cv2
import numpy as np

ARCHIVE = Path('/data/r10render/look4/dlss-experiment')
WORK = Path('/data/r10render/look9/dlss')
W, H = 3840, 2160
SHOTS = {
    'A3': ('A3-64-dlaa', 35, 42, W, H),
    'BEARD': ('BEARD', 3058, 3063, W, H),
    'CLASH': ('CLASH', 598, 613, 1280, 720),
}
sys.path.insert(0, str(ARCHIVE/'code'))
from prepare_cascade import halton, read_float


def make_guided_input(source, output, target, iw, ih, level):
    """Shift centered RGBA to a distinct subpixel phase, align original guides once."""
    cv2.setNumThreads(2)
    target.mkdir(parents=True, exist_ok=True)
    yy, xx = np.indices((H,W), dtype=np.float32)
    sx, sy = W / iw, H / ih
    phase_offset = {2:7,3:19,4:31}[level]
    tsv=[]
    for line in (source/'frames.tsv').read_text().splitlines():
        frame, source_jx, source_jy, reset = map(float,line.split())
        name = f'{int(frame):04d}'
        phase = 1 if reset else phase+1
        jx, jy = halton(phase+phase_offset,2)-.5, halton(phase+phase_offset,3)-.5
        dest = target/'in_sequence'/name
        dest.mkdir(exist_ok=True, parents=True)
        color = read_float(output/f'{name}.rgba32f',H,W,4)
        cv2.remap(color,xx+jx,yy+jy,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).tofile(dest/'color.f32')
        gx = (xx+.5+jx)/sx-.5-source_jx
        gy = (yy+.5+jy)/sy-.5-source_jy
        for field, channels in [('depth',1),('motion',2)]:
            original = read_float(source/'in_sequence'/name/f'{field}.f32',ih,iw,channels)
            result = cv2.remap(original,gx,gy,cv2.INTER_NEAREST,borderMode=cv2.BORDER_REPLICATE)
            if field=='motion':
                result *= np.array([sx,sy],dtype=np.float32)
            result.tofile(dest/f'{field}.f32')
        tsv.append(f'{int(frame)} {jx:.8f} {jy:.8f} {int(reset)}\n')
    (target/'frames.tsv').write_text(''.join(tsv))


def main(tag):
    os.environ['NGX_RUNNER'] = str(ARCHIVE/'bin/ngx_sr-dlaa')
    name, first, last, iw, ih = SHOTS[tag]
    source = ARCHIVE/'inputs1024'/name
    if tag=='BEARD':
        source=WORK/'BEARD/capture'
        manifest=[]
        for frame in range(first,last+1):
            meta=json.loads((source/'in_sequence'/str(frame)/'info.json').read_text())
            assert meta['projection']['name']=='S2 3030 father MCU' and meta['taa_samples']==64
            assert {'ViewLayer.Vector.X','ViewLayer.Vector.Y'}.issubset(meta['channels']) or all(any(ch.endswith('.Vector.'+c) for ch in meta['channels']) for c in 'XY')
            xy=meta['sample_offset_top_left']
            manifest.append(f'{frame} {xy[0]:.8f} {xy[1]:.8f} {int(frame==first)}\n')
        (source/'frames.tsv').write_text(''.join(manifest))
    trial=WORK/tag
    trial.mkdir(exist_ok=True,parents=True)
    serial=[]
    prev=None
    for level in range(1,5):
        before=time.monotonic()
        incoming = source
        if level>1:
            incoming=trial/f'guide{level}'
            make_guided_input(source,prev,incoming,iw,ih,level)
        setup=time.monotonic()-before
        ow, oh = (iw,ih) if level==1 else (W,H)
        dest=trial/f'layer{level}'
        log=trial/f'layer{level}.log'
        start=time.monotonic()
        with log.open('w') as f:
            subprocess.run([str(ARCHIVE/'code/run_pass.sh'),str(incoming),str(dest),str(ow),str(oh),str(W),str(H)],stdout=f,stderr=subprocess.STDOUT,check=True)
        end=time.monotonic()
        info=log.read_text()
        assert len(list(dest.glob('*.rgba32f')))==last-first+1
        cpu=re.search(r'RUN_DONE.*',info).group()
        mode=re.search(r'Requested NGX mode (\w+)',info).group(1)
        assert 'DLSS SR available=1' in info
        serial.append({'layer':level,'mode':mode,'input':[ow,oh],'output':[W,H],
                       'guide_build_seconds':round(setup,3),'process_including_lock_seconds':round(end-start,3),'sdk_run':cpu,
                       'source_shift':(incoming/'frames.tsv').read_text().splitlines()})
        (trial/'serial.json').write_text(json.dumps(serial,indent=1))
        print(tag,level,mode,cpu,'stage preparation',round(setup,2),flush=True)
        prev=dest


if __name__=='__main__':
    main(sys.argv[1])
