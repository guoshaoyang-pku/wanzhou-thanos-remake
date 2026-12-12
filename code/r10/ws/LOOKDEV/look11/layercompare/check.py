"""Validate delivery timestamps, 10-bit picture, hold-frame crops and source receipts."""
from pathlib import Path
from PIL import Image
import hashlib,json,re,subprocess
import numpy as np
import compare as c
out=c.OUT;file=out/'R10-look11-DLAA-compare.mp4'
proc=subprocess.run([c.FF,'-nostdin','-v','info','-xerror','-hwaccel','none','-threads','2','-i',str(file),'-an','-filter_threads','1','-vf','showinfo','-threads','1','-f','null','-'],capture_output=True,check=True,text=True)
log=proc.stderr
npts=[(int(a),int(b)) for a,b in re.findall(r'\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s',log)]
den=int(re.search(r'config in time_base:\s*1/(\d+)',log).group(1))
assert den%60==0 and all(n==i and p==i*(den//60) for i,(n,p) in enumerate(npts))
assert len(npts)==sum((a['stop']-a['start'])*2+120 for a in c.CASES) and '1920x1080' in log and 'yuv420p10le' in log and 'hevc (Main 10)' in log
report={'frames':len(npts),'fps':60,'width':1920,'height':1080,'seconds':len(npts)/60,'video':'HEVC Main 10','audio':'silent visual study','sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'freeze_frame_rgb8_decoded_vs_png':{}}
summaries={}
base=0
for case in c.CASES:
    arrays=[np.load(c.CACHE/f"{case['slug']}-{level}.npy",mmap_mode='r') for level in range(6)]
    summaries[case['slug']]=c.metrics(case,arrays)
    i=base+2*(case['hold']-case['start'])+60
    frame=c.decode(file,i,1,[f'scale={c.YUV}'],(1920,1080))[0].astype('i2')
    original=np.asarray(Image.open(out/f"{case['slug']}-native-pixel.png").convert('RGB')).astype('i2')
    delta=np.abs(frame[357:677]-original[357:677]);err=round(float(delta.mean()),3)
    assert err<3,(case['slug'],err)
    report['freeze_frame_rgb8_decoded_vs_png'][case['slug']]={'output_tick':i,'mean_abs_per_channel':err,'p95_per_channel':int(np.quantile(delta,.95))}
    base+=2*(case['stop']-case['start'])+120
summaries['video_frames']=len(npts)
(out/'crop-metrics.json').write_text(json.dumps(summaries,indent=2)+'\n')
verified=sorted(c.CACHE.glob('*.verified.json'))
if verified:report['whole_master_crop_matches']=[json.loads(p.read_text()) for p in verified]
(out/'verification.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='whole_master_crop_matches'}))
