import json,hashlib,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
W=Path(__file__).resolve().parents[1]
keys=json.load(open(W/'logs/keys.json'))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
def read(p):return Image.open(p).convert('RGB')
def stat(im):
 a=np.asarray(im,dtype=np.float32);y=a@np.array([.2126,.7152,.0722]);ul=y[:180,:320];top=y[:180];bottom=y[360:]
 return dict(UL_P90=float(np.percentile(ul,90)),top_median=float(np.median(top)),UR_median=float(np.median(y[:180,-320:])),bottom_median=float(np.median(bottom)),bottom_std=float(bottom.std()),white_UL_pct=float((ul>249).mean()*100),top_RminusB=float(np.median(a[:180,:,0]-a[:180,:,2])))
m={}
for k in keys:
 f=k['frame'];shot=k['shot']
 ims=[read(W/'reference'/f'f{f:04}.png'),read(W/'baseline'/f'f{f:04}.png'),read(W/'render'/f'f{f:04}.png')]
 assert all(im.size==(960,540) for im in ims)
 m[shot]={'frame':f,'pts':k['pts'],'stats':{tag:stat(im) for tag,im in zip(('reference','R4','ENV_R2'),ims)}}
 for order,tag in [([0,2],'compare'),([0,1,2],'triplet')]:
  p=Image.new('RGB',(960*len(order),570),(15,15,15));d=ImageDraw.Draw(p)
  for j,i in enumerate(order):
   p.paste(ims[i],(960*j,30));d.text((960*j+9,8),['4K source (local)','SHIELD R4','ENV14 shield R2'][i]+f' | {shot} f{f} PTS {k["pts"]:.6f}',fill='white')
  p.save(W/'compare'/f'{tag}_{shot}_f{f:04}.png',compress_level=3)
paths=sorted((W/'render').glob('f*.png'));assert [p.name for p in paths]==[f'f{i:04}.png' for i in range(990,1384)]
for p in paths:
 with Image.open(p) as im:assert im.size==(960,540)
stream=json.load(open(W/'logs/probe.json'))['streams'][0];assert (stream['width'],stream['height'],stream['r_frame_rate'],int(stream['nb_read_frames']))==(960,540,'30/1',394)
freeze=json.load(open(W/'logs/reopen-freeze.json'));assert freeze['equal']
assert all(l.endswith(': OK') for l in (W/'logs/input-verify.txt').read_text().splitlines())
assert all(l.endswith(': OK') for l in (W/'logs/prior-verify.txt').read_text().splitlines())
sky=json.load(open(W/'logs/sky-ray-metrics.json'))
raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(W/'SHIELD_env.mp4'),'-vf','scale=160:90,format=gray','-fps_mode','passthrough','-f','rawvideo','-'])
a=np.frombuffer(raw,np.uint8).reshape(-1,90,160);assert len(a)==394
rec={'frames':394,'range':[990,1383],'stream':stream,'blend_sha256':sha(W/'SHIELD_env.blend'),'video_sha256':sha(W/'SHIELD_env.mp4'),'source_and_prior_sha_unchanged':True,'freeze':freeze,'sky_rays':sky,'mean_luma_range':list(map(float,[a.mean((1,2)).min(),a.mean((1,2)).max()])),'first_png_sha':sha(paths[0]),'last_png_sha':sha(paths[-1])}
(W/'logs/image-metrics.json').write_text(json.dumps(m,indent=2))
(W/'logs/delivery-receipt.json').write_text(json.dumps(rec,indent=2))
lines=['# ENV14 shield R2 — geometry-free warm sky + R4 input','','2026-12-09 · r10-END-ENV14-20261209e. M5 only.','', '## Delivery','SHIELD_env.blend / SHIELD_env.mp4, f990–1383, 394 native EEVEE 960×540 12spp frames, 30 fps. render/ contains the exact sequence; compare/ 15 pairs and 15 source/R4/candidate triplets. No source imagery enters the render. No master merge or upload.','','## Root cause / corrections','- Old f994 ablations: disabling old dome changed 280302 pixels (any RGB channel >8); disabling ridge/ground extension changed zero. Surface-ray masks identify large low-luma background areas on the previous dome, not a separate sun object. This supports a sky-shading cause, not an exact manual annotation of Lor’s circle.','- Eliminate all added sky surface geometry, switch to actual World node tree with a camera-ray radiance branch and moderate ambient branch; disable original decorative B06 halo sphere via a render-disabled collection without altering its old Action. Keep contact sparks. World Normal was verified by Raw diagnostic at f994 (actual normal +.325, −.710, −.624; desired ray −.325, +.708, +.626); explicit negate fixes sun placement. Broad warm-white solar lobes on B00/B07/B14, soft low-frequency gray cloud bank; no opaque disk or sun mesh.','- Remove Voronoi/cellular ground lines entirely. Domain-warped multiscale irregular char patches, gravel micro-normal, scattered actual stone chips outside 6.5m. Original central contact plane geometry unchanged.','- New environment only; input is SHIELD-r4.blend. Preserve R4 camera and animation, use same live TITAN link. TITAN library changed on disk during early iterations (old aa43… to a219…); final build/render/reopen use a219a4453dcb60f9c7c5b06dfe5cf5b32a087796bd45baa4980783370af99ba6. Do not compare old model material/pose as if identical. R4 input and R1 products hashes unchanged.','', '## Reproduce','```bash','cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/ENV14/shield/round2','B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"','"$B" -b "$PWD/input/SHIELD-r4.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$PWD/SHIELD_env.blend"','"$B" -b "$PWD/SHIELD_env.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$PWD"','bash src/render_all.sh','/tmp/fxvenv/bin/python -B src/report.py','```','', '## Fixed screen ROI readback (reference / original R4 video / ENV R2)','Y prime is encoded luminance, not semantic segmentation. UL P90 = top-left third, top median = entire upper third, bottom median = lower third.','', '|Shot|4K f|UL P90|Top median|Bottom median|','|---|---:|---|---|---|']
for k in keys:
 d=m[k['shot']]['stats'];fmt=lambda x:' / '.join(f"{d[t][x]:.1f}" for t in ['reference','R4','ENV_R2'])
 lines.append(f"|{k['shot']}|{k['frame']}|{fmt('UL_P90')}|{fmt('top_median')}|{fmt('bottom_median')}|")
lines+=['','## Sky background rays (160×90, actual render sampled at ray blocks)','','|f|Prior dome median Y|New world sky median Y|Prior Y<65 %|New Y<65 %|','|---:|---:|---:|---:|---:|']
for f,d in sky.items():
 lines.append(f"|{f}|{d.get('old_sky_median','N/A')}|{d.get('new_sky_median','N/A')}|{d.get('old_sky_lt65_pct',0):.2f}|{d.get('new_sky_lt65_pct',0):.2f}|")
lines+=['','These are ray-defined surface/background samples, not a manual black-circle segmentation. New World has no occluding mesh. Old vs new camera differs for four shots per R4, so do not claim exact pixel alignment.','', '## Freeze / limitations',f"Independent reopen matched all fields: {freeze['input']['protected_objects']} protected objects, {freeze['input']['sampled_dynamic_objects']} sampled dynamic objects, {freeze['input']['material_count']} material signatures, all 394 camera/pose matrices, Actions, mesh topology, camera markers, external library hash. 394 decoded frames, no missing frames. R4 known action defects not re-solved.",'B07 sky covers only a small portion of the frozen low horizon camera; UL P90 approaches source but upper median remains darker. B14 bright bank and some ground/body areas still brighter than source. B04/B05/B10 lighting mismatch remains. World direction is authored per shot (fixed within each shot), not a physically single sun at every cut. New terrain texture is procedural; no claim of subjective Lor visual acceptance. All source images/comparison PNGs stay on M5.','', '## SHA256',f"{rec['blend_sha256']} SHIELD_env.blend",f"{rec['video_sha256']} SHIELD_env.mp4",f"{sha(W/'src/apply_env.py')} src/apply_env.py"]
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('DELIVERY',rec['blend_sha256'],rec['video_sha256'],len(paths),len(keys),rec['mean_luma_range'])
for key in ['B00','B01','B03','B07','B12','B14']:
 print(key,m[key]['stats'])
