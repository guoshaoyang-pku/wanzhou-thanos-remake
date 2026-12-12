import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
w=Path(__file__).resolve().parents[1]
keys=[0,60,105,248,278,331]
def get(f):return w/'render'/('A1' if f<106 else 'A4')/f'f_{f+1 if f<106 else f-228:04}.png'
def stat(a):
 y=np.asarray(a,dtype=float)@np.array([.2126,.7152,.0722]);r=y[:180,:320];dark=y[:130,-160:]
 return {'slit_p90':float(np.percentile(r,90)),'slit_white_fraction':float((r>249).mean()),'slit_std':float(r.std()),'dark_median':float(np.median(dark)),'dark_std':float(dark.std())}
metrics={}
for f in keys:
 ims=[Image.open(p).convert('RGB') for p in [w/'reference'/f'f{f:04}.png',w/'baseline'/f'f{f:04}.png',get(f)]]
 assert all(im.size==(960,540) for im in ims)
 metrics[str(f)]={t:stat(im) for t,im in zip(['reference','r2','r3'],ims)}
 for order,tag in [([0,2],'compare'),([0,1,2],'triplet')]:
  im=Image.new('RGB',(960*len(order),570),(12,12,12));d=ImageDraw.Draw(im)
  for j,i in enumerate(order):
   im.paste(ims[i],(960*j,30));d.text((960*j+10,8),['Reference (local)','ENV14 R2','ENV14 R3'][i]+f' | f{f}',fill='white')
  im.save(w/'compare'/f'{tag}_f{f:04}.png')
rec={}
for sh,n in [('A1',106),('A4',103)]:
 paths=sorted((w/'render'/sh).glob('f_*.png'));assert [p.name for p in paths]==[f'f_{i:04}.png' for i in range(1,n+1)]
 for p in paths:
  with Image.open(p) as im:assert im.size==(960,540)
 p=json.load(open(w/'logs'/f'{sh}-probe.json'))['streams'][0];assert (p['width'],p['height'],p['r_frame_rate'],int(p['nb_read_frames']))==(960,540,'30/1',n)
 rec[sh]={'frames':n,'probe':p}
assert all(v['equal'] for v in json.load(open(w/'logs/reopen-freeze.json')).values())
assert all(x.endswith(': OK') for x in (w/'logs/r2-input-verify.txt').read_text().splitlines())
(w/'logs/image-metrics.json').write_text(json.dumps(metrics,indent=2))
(w/'logs/delivery-receipt.json').write_text(json.dumps({'clips':rec,'freeze':True,'r2_sha_unchanged':True},indent=2))
lines=['# ENV14 opening R3 — cloud detail only','','Request r10-END-ENV14-20261209d. Both shots 209 native EEVEE 960×540 / 12 spp / 30fps frames; complete MP4s, editable blends, six local paired comparisons.','', 'Only sky shader bright-slit radiance and compositor glare were changed relative to the accepted R2 recipe: modulated luminous clouds by the existing domain-warped density, reduced core intensity 16→5, slightly boosted the textured A4/A1 bank, reduced Fog Glow. No lighting, camera, pose, sword or material changes to actors. R2 sources and outputs unchanged.','', 'Run from this directory (new TITAN input: copy it into input/ and use the same shot range):','```bash','B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"','for sh in A1 A4; do','  "$B" -b "$PWD/input/${sh}_titan.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$sh" "$PWD/${sh}_env.blend"','  "$B" -b "$PWD/${sh}_env.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$sh" "$PWD"','done','bash src/render_all.sh','/tmp/fxvenv/bin/python -B src/report.py','```','','|4K frame|Slit Y P90 source/R2/R3|White Y>249 % source/R2/R3|Dark right median source/R2/R3|','|---:|---|---|---|']
for f in keys:
 d=metrics[str(f)];v=[d[x] for x in ['reference','r2','r3']]
 lines.append('|%d|%s|%s|%s|'%(f,' / '.join(f"{x['slit_p90']:.1f}" for x in v),' / '.join(f"{100*x['slit_white_fraction']:.2f}" for x in v),' / '.join(f"{x['dark_median']:.1f}" for x in v)))
lines+=['','ROI x0–319,y0–179; encoded luma Y prime. Right dark ROI x800–959,y0–129. These are fixed screen windows, not semantic sky masks.','', 'R3 eliminates most white clipping but A4 bright bank now underexposes the source somewhat, especially f278; preserve as a candidate, Lor can tune radiance. R3 initial sample teardown hit a Metal NSException after saving all A1 samples; separate final builds and saved-scene render processes completed. All original action curves, camera and evaluated actor transforms, geometry and 13 actor material signatures match on reload. No source pixels in render, no upload, no Codex.','', '## SHA256','```text',(w/'logs/output.sha256').read_text().strip(),'```']
(w/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('OPEN_R3_DONE',json.dumps(rec))
for f,d in metrics.items():print(f,[(t,round(v['slit_p90'],1),round(v['slit_white_fraction']*100,2)) for t,v in d.items()])
