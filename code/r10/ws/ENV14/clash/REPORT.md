# ENV14 clash — R4 environment candidate

2026-12-09 · r10-END-ENV14-20261209e. M5 only.

## Delivery
CLASH_env.blend / CLASH_env.mp4; source f487–729, 243 native EEVEE 960×540, 12 spp, 30 fps; render/f_0487.png–f_0729.png. 12 local paired comparisons and triplets covering 5 actual shots plus FX anchors. No original imagery enters render, no upload, no master merge.

## Changes
- Same geometry-free World sky and irregular charcoal/gravel ground as SHIELD R2. Shot A/C sky lower, B right warm bank, D/E overhead left light; World ray sign verified by SHIELD diagnostic. No solar mesh or opaque dome. Existing R3 ruins and R4 E towers retained, added distant hills/tower silhouettes, peripheral chips, feathered dust and fires. Original contact plane geometry unchanged.
- Existing R4 camera, character pose, hands, spear/sword, original R4 FX meshes, lights and compositor (negative/monochrome/white/blue) preserved. Only whitelisted old environment objects hidden/replaced.
- Current live TITAN library snapshot SHA a219a4453dcb60f9c7c5b06dfe5cf5b32a087796bd45baa4980783370af99ba6; source R4 preview was rendered with earlier link. Thus visual comparison with the original R4 clip includes the upstream library change, whereas current input/output freeze is on the same link.

## Reproduce
```bash
cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/ENV14/clash
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$B" -b "$PWD/input/clash_R4_final.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$PWD/CLASH_env.blend"
"$B" -b "$PWD/CLASH_env.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$PWD"
bash src/render_all.sh
/tmp/fxvenv/bin/python -B src/report.py
```

## Source / original R4 / ENV screen ROI
Y prime; fixed windows, not semantic sky or actor segmentation.

|Shot|f|Upper median|Bottom median|Full P90|
|---|---:|---|---|---|
|A|487|48.7 / 153.8 / 77.5|50.2 / 67.0 / 47.6|67.2 / 168.7 / 86.6|
|A|505|61.7 / 146.4 / 66.1|74.3 / 90.3 / 41.8|164.1 / 159.1 / 87.7|
|A|550|65.3 / 141.5 / 27.3|48.7 / 125.1 / 57.0|79.0 / 157.8 / 101.9|
|B|575|99.0 / 162.1 / 182.1|71.3 / 78.7 / 38.0|212.7 / 187.5 / 219.2|
|C|607|93.3 / 164.0 / 103.3|52.5 / 97.6 / 49.5|124.9 / 180.6 / 148.6|
|C|650|100.7 / 165.0 / 83.5|50.8 / 94.3 / 45.5|145.7 / 184.7 / 145.6|
|C|671|251.0 / 250.0 / 251.0|247.0 / 250.0 / 251.0|251.0 / 250.0 / 252.0|
|C|675|47.9 / 61.4 / 62.7|23.0 / 66.2 / 67.4|125.7 / 129.6 / 131.9|
|C|681|103.7 / 163.1 / 57.8|44.7 / 128.9 / 59.3|145.4 / 183.9 / 140.0|
|D|704|172.9 / 153.2 / 201.3|81.3 / 108.4 / 68.1|204.0 / 184.9 / 217.4|
|E|718|153.4 / 187.1 / 170.3|62.3 / 69.9 / 48.3|184.3 / 218.1 / 207.3|
|E|729|173.5 / 190.2 / 178.2|57.2 / 68.2 / 46.0|197.3 / 221.4 / 202.4|

## FX and freeze
Exact 243-frame decoded comparison. White f671/680 RGB medians: [250.0, 250.0, 250.0] / [250.0, 250.0, 250.0]. Blue f672–679 all decoded blue fractions >80%; details in logs/delivery-receipt.json. Internal cuts f563/588/702/707 retained (marker and camera matrix hash); RGB MAE at these cuts: {'563': 86.60555555555555, '588': 82.19564814814815, '702': 84.9624537037037, '707': 80.97064814814814}.
Independent reopen matched 3328 protected object structures, 2276 dynamic objects, 102 materials, all 243 camera/pose matrices, actions, mesh topology, markers and link SHA. Material signature evaluated at a fixed first frame (animated FX shader inputs otherwise differ by frame).

## Remaining differences
A f505 source has brighter costume highlights, new global contrast may be too dark; C f607 and E f718 still have brighter left backgrounds than reference. Source model/hand/FX defects remain exactly outside this environment scope. The world sun opening is shot-authored (not one physical sun across all camera cuts). No independent Lor visual sign-off yet.

## SHA256
6bacced92e9a108e41e60be3b57f91e33b8a1781a8209906f3c7cebd831fd9c6 CLASH_env.blend
74ab8e1fa5604b12277b6f7aeb4906a3c60faef6fc8ff6089a8d5e67b59bb2d6 CLASH_env.mp4
42b5ede357900cbd694ab2c79186b616870ef564c1d5c1b774dc05c8c0177933 src/apply_env.py
