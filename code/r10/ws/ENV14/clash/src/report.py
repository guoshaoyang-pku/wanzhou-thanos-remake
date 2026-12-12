"""Local-only comparisons, full frame/PTS/FX receipts."""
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
 a=np.asarray(im,dtype=np.float32);y=a@np.array([.2126,.7152,.0722])
 return {'UL_P90':float(np.percentile(y[:180,:320],90)),'UR_P90':float(np.percentile(y[:180,-320:],90)),'top_median':float(np.median(y[:180])),'bottom_median':float(np.median(y[360:])),'full_P90':float(np.percentile(y,90)),'bottom_std':float(y[360:].std()),'grid_3x3':[float(np.median(y[i*180:(i+1)*180,j*320:(j+1)*320])) for i in range(3) for j in range(3)]}
m={}
for k in keys:
 f=k['frame'];shot=k['shot']
 ims=[read(W/'reference'/f'f{f:04}.png'),read(W/'baseline'/f'f{f:04}.png'),read(W/'render'/f'f_{f:04}.png')]
 assert all(im.size==(960,540) for im in ims)
 m[str(f)]={'shot':shot,'pts':k['pts'],'stats':{tag:stat(im) for tag,im in zip(('reference','R4','ENV'),ims)}}
 for order,tag in [([0,2],'compare'),([0,1,2],'triplet')]:
  p=Image.new('RGB',(960*len(order),570),(15,15,15));d=ImageDraw.Draw(p)
  for j,i in enumerate(order):
   p.paste(ims[i],(960*j,30));d.text((960*j+9,8),['4K source (local)','CLASH R4','ENV14 clash'][i]+f' | {shot} f{f} PTS {k["pts"]:.6f}',fill='white')
  p.save(W/'compare'/f'{tag}_{shot}_f{f:04}.png',compress_level=3)
paths=sorted((W/'render').glob('f_*.png'));assert [p.name for p in paths]==[f'f_{i:04}.png' for i in range(487,730)]
for p in paths:
 with Image.open(p) as im:assert im.size==(960,540)
stream=json.load(open(W/'logs/probe.json'))['streams'][0];assert (stream['width'],stream['height'],stream['r_frame_rate'],int(stream['nb_read_frames']))==(960,540,'30/1',243)
freeze=json.load(open(W/'logs/reopen-freeze.json'));assert freeze['equal'],freeze
build=json.load(open(W/'logs/build-receipt.json'));assert build['before']['linked_libraries']==freeze['input']['linked_libraries']
# Exact actual decoded FX comparison; source original and candidate use identical fps/PTS.
def decode(p):
 raw=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-vf','scale=160:90,format=rgb24','-fps_mode','passthrough','-f','rawvideo','-'])
 return np.frombuffer(raw,np.uint8).reshape(-1,90,160,3)
new=decode(W/'CLASH_env.mp4');old=decode(W.parents[1]/'CLASH/round4/CLASH-R10-round4-960x540.mp4');assert len(new)==len(old)==243
fx={}
for f in range(666,682):
 a=old[f-487].astype(float);b=new[f-487].astype(float)
 fx[str(f)]={'r4_rgb_med':np.median(a.reshape(-1,3),axis=0).tolist(),'env_rgb_med':np.median(b.reshape(-1,3),axis=0).tolist(),'rgb_mae':float(abs(a-b).mean()),'env_blue_fraction':float(((b[:,:,2]>b[:,:,0]+12)&(b[:,:,2]>b[:,:,1]+4)).mean()),'env_gray_mean':float((b@np.array([.2126,.7152,.0722])).mean())}
# Explicitly check white frames are still white, blue insert still blue.
for f in (671,680):assert min(fx[str(f)]['env_rgb_med'])>=245,fx[str(f)]
for f in range(672,680):assert fx[str(f)]['env_blue_fraction']>.8,fx[str(f)]
# cut frame metrics; intentional large changes around FX, not claimed identical motion.
diff=abs(new[1:].astype(float)-new[:-1].astype(float)).mean((1,2,3));cut={str(f):float(diff[f-488]) for f in (563,588,702,707)}
rec={'frames':243,'range':[487,729],'stream':stream,'blend_sha256':sha(W/'CLASH_env.blend'),'video_sha256':sha(W/'CLASH_env.mp4'),'freeze':freeze,'cuts_rgb_mae':cut,'fx':fx,'first_png_sha':sha(paths[0]),'last_png_sha':sha(paths[-1]),'source_sha256':sha(W/'input/clash_R4_final.blend')}
(W/'logs/image-metrics.json').write_text(json.dumps(m,indent=2))
(W/'logs/delivery-receipt.json').write_text(json.dumps(rec,indent=2))
lines=['# ENV14 clash — R4 environment candidate','','2026-12-09 · r10-END-ENV14-20261209e. M5 only.','', '## Delivery','CLASH_env.blend / CLASH_env.mp4; source f487–729, 243 native EEVEE 960×540, 12 spp, 30 fps; render/f_0487.png–f_0729.png. 12 local paired comparisons and triplets covering 5 actual shots plus FX anchors. No original imagery enters render, no upload, no master merge.','','## Changes','- Same geometry-free World sky and irregular charcoal/gravel ground as SHIELD R2. Shot A/C sky lower, B right warm bank, D/E overhead left light; World ray sign verified by SHIELD diagnostic. No solar mesh or opaque dome. Existing R3 ruins and R4 E towers retained, added distant hills/tower silhouettes, peripheral chips, feathered dust and fires. Original contact plane geometry unchanged.','- Existing R4 camera, character pose, hands, spear/sword, original R4 FX meshes, lights and compositor (negative/monochrome/white/blue) preserved. Only whitelisted old environment objects hidden/replaced.','- Current live TITAN library snapshot SHA a219a4453dcb60f9c7c5b06dfe5cf5b32a087796bd45baa4980783370af99ba6; source R4 preview was rendered with earlier link. Thus visual comparison with the original R4 clip includes the upstream library change, whereas current input/output freeze is on the same link.','', '## Reproduce','```bash','cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/ENV14/clash','B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"','"$B" -b "$PWD/input/clash_R4_final.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$PWD/CLASH_env.blend"','"$B" -b "$PWD/CLASH_env.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$PWD"','bash src/render_all.sh','/tmp/fxvenv/bin/python -B src/report.py','```','', '## Source / original R4 / ENV screen ROI','Y prime; fixed windows, not semantic sky or actor segmentation.','', '|Shot|f|Upper median|Bottom median|Full P90|','|---|---:|---|---|---|']
for k in keys:
 d=m[str(k['frame'])]['stats'];fmt=lambda x:' / '.join(f"{d[t][x]:.1f}" for t in ['reference','R4','ENV'])
 lines.append(f"|{k['shot']}|{k['frame']}|{fmt('top_median')}|{fmt('bottom_median')}|{fmt('full_P90')}|")
lines+=['','## FX and freeze',f"Exact 243-frame decoded comparison. White f671/680 RGB medians: {fx['671']['env_rgb_med']} / {fx['680']['env_rgb_med']}. Blue f672–679 all decoded blue fractions >80%; details in logs/delivery-receipt.json. Internal cuts f563/588/702/707 retained (marker and camera matrix hash); RGB MAE at these cuts: {cut}.",f"Independent reopen matched {freeze['input']['protected_objects']} protected object structures, {freeze['input']['sampled_dynamic_objects']} dynamic objects, {freeze['input']['material_count']} materials, all 243 camera/pose matrices, actions, mesh topology, markers and link SHA. Material signature evaluated at a fixed first frame (animated FX shader inputs otherwise differ by frame).",'','## Remaining differences','A f505 source has brighter costume highlights, new global contrast may be too dark; C f607 and E f718 still have brighter left backgrounds than reference. Source model/hand/FX defects remain exactly outside this environment scope. The world sun opening is shot-authored (not one physical sun across all camera cuts). No independent Lor visual sign-off yet.','', '## SHA256',f"{rec['blend_sha256']} CLASH_env.blend",f"{rec['video_sha256']} CLASH_env.mp4",f"{sha(W/'src/apply_env.py')} src/apply_env.py"]
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('DELIVERY',rec['blend_sha256'],rec['video_sha256'],len(paths),len(keys),'cuts',cut)
print('FX', {f:fx[str(f)] for f in [671,675,680]})
