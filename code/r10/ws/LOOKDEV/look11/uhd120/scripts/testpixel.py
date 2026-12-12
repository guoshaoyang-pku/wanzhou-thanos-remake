import cv2 as c, numpy as np, json
from pathlib import Path
c.setNumThreads(2)
for source in sorted(Path('pilot').glob('*/frames/*.png')):
    fn=Path('pilotgpu')/source.relative_to('pilot')
    if not fn.exists(): continue
    a,b=[c.imread(str(p),-1) for p in (source,fn)]
    if a is None or b is None:continue
    assert a.shape==b.shape==(4320,7680,3)
    d=c.absdiff(a,b)
    print(str(source),round(float(np.mean(d))/257.,3),np.round(np.percentile(d[::6,::6],[50,95,99,99.9])/257.,2),c.PSNR(a,b,65535),flush=True)
    out=Path('compare');out.mkdir(exist_ok=True)
    c.imwrite(str(out/(source.stem+'.jpg')),np.vstack([c.resize(x,(840,472),interpolation=c.INTER_AREA) for x in (a,b)])//257)
