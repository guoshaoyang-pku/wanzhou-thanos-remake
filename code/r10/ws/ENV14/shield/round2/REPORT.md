# ENV14 shield R2 — geometry-free warm sky + R4 input

2026-12-09 · r10-END-ENV14-20261209e. M5 only.

## Delivery
SHIELD_env.blend / SHIELD_env.mp4, f990–1383, 394 native EEVEE 960×540 12spp frames, 30 fps. render/ contains the exact sequence; compare/ 15 pairs and 15 source/R4/candidate triplets. No source imagery enters the render. No master merge or upload.

## Root cause / corrections
- Old f994 ablations: disabling old dome changed 280302 pixels (any RGB channel >8); disabling ridge/ground extension changed zero. Surface-ray masks identify large low-luma background areas on the previous dome, not a separate sun object. This supports a sky-shading cause, not an exact manual annotation of Lor’s circle.
- Eliminate all added sky surface geometry, switch to actual World node tree with a camera-ray radiance branch and moderate ambient branch; disable original decorative B06 halo sphere via a render-disabled collection without altering its old Action. Keep contact sparks. World Normal was verified by Raw diagnostic at f994 (actual normal +.325, −.710, −.624; desired ray −.325, +.708, +.626); explicit negate fixes sun placement. Broad warm-white solar lobes on B00/B07/B14, soft low-frequency gray cloud bank; no opaque disk or sun mesh.
- Remove Voronoi/cellular ground lines entirely. Domain-warped multiscale irregular char patches, gravel micro-normal, scattered actual stone chips outside 6.5m. Original central contact plane geometry unchanged.
- New environment only; input is SHIELD-r4.blend. Preserve R4 camera and animation, use same live TITAN link. TITAN library changed on disk during early iterations (old aa43… to a219…); final build/render/reopen use a219a4453dcb60f9c7c5b06dfe5cf5b32a087796bd45baa4980783370af99ba6. Do not compare old model material/pose as if identical. R4 input and R1 products hashes unchanged.

## Reproduce
```bash
cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/ENV14/shield/round2
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
"$B" -b "$PWD/input/SHIELD-r4.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$PWD/SHIELD_env.blend"
"$B" -b "$PWD/SHIELD_env.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$PWD"
bash src/render_all.sh
/tmp/fxvenv/bin/python -B src/report.py
```

## Fixed screen ROI readback (reference / original R4 video / ENV R2)
Y prime is encoded luminance, not semantic segmentation. UL P90 = top-left third, top median = entire upper third, bottom median = lower third.

|Shot|4K f|UL P90|Top median|Bottom median|
|---|---:|---|---|---|
|B00|994|242.2 / 98.0 / 251.1|136.9 / 82.0 / 133.8|58.3 / 82.0 / 130.2|
|B01|1006|250.9 / 97.4 / 254.1|111.2 / 82.6 / 139.6|81.7 / 82.6 / 135.0|
|B02|1013|250.6 / 133.5 / 241.3|168.3 / 83.6 / 191.5|65.0 / 83.6 / 110.0|
|B03|1052|250.9 / 92.9 / 254.9|113.8 / 71.9 / 133.0|52.4 / 29.1 / 35.8|
|B04|1095|73.7 / 63.9 / 37.1|84.3 / 67.9 / 41.3|109.6 / 53.3 / 44.2|
|B05|1108|159.8 / 94.9 / 209.5|168.1 / 93.8 / 194.2|65.3 / 101.4 / 116.9|
|B06|1135|239.7 / 104.9 / 252.1|102.5 / 82.6 / 162.8|46.6 / 53.8 / 67.0|
|B07|1160|232.7 / 92.9 / 226.2|115.4 / 76.5 / 77.2|35.6 / 80.8 / 56.2|
|B08|1175|205.0 / 117.7 / 150.6|70.4 / 99.9 / 94.0|60.3 / 87.7 / 73.1|
|B09|1203|237.0 / 89.0 / 251.1|96.8 / 79.0 / 186.1|83.8 / 80.5 / 121.9|
|B10|1229|96.8 / 84.7 / 50.3|84.1 / 87.2 / 50.7|104.8 / 85.2 / 52.3|
|B11|1249|197.1 / 93.9 / 249.1|138.1 / 78.9 / 221.5|122.6 / 81.6 / 163.0|
|B12|1275|119.3 / 52.7 / 93.3|112.7 / 49.4 / 96.9|29.8 / 74.0 / 44.9|
|B13|1312|157.7 / 76.4 / 54.5|154.3 / 77.0 / 53.5|123.1 / 149.0 / 175.1|
|B14|1360|226.6 / 93.8 / 248.3|85.4 / 76.5 / 148.9|55.4 / 82.6 / 110.7|

## Sky background rays (160×90, actual render sampled at ray blocks)

|f|Prior dome median Y|New world sky median Y|Prior Y<65 %|New Y<65 %|
|---:|---:|---:|---:|---:|
|994|77.0|148.0|37.15|0.01|
|1006|71.0|199.0|46.16|0.01|
|1052|82.0|144.0|31.83|0.00|
|1160|N/A|227.0|0.00|0.00|
|1360|60.0|192.0|53.20|0.01|

These are ray-defined surface/background samples, not a manual black-circle segmentation. New World has no occluding mesh. Old vs new camera differs for four shots per R4, so do not claim exact pixel alignment.

## Freeze / limitations
Independent reopen matched all fields: 1317 protected objects, 562 sampled dynamic objects, 51 material signatures, all 394 camera/pose matrices, Actions, mesh topology, camera markers, external library hash. 394 decoded frames, no missing frames. R4 known action defects not re-solved.
B07 sky covers only a small portion of the frozen low horizon camera; UL P90 approaches source but upper median remains darker. B14 bright bank and some ground/body areas still brighter than source. B04/B05/B10 lighting mismatch remains. World direction is authored per shot (fixed within each shot), not a physically single sun at every cut. New terrain texture is procedural; no claim of subjective Lor visual acceptance. All source images/comparison PNGs stay on M5.

## SHA256
c19e3647babd4601d470c6b0512013ad21ff66d55604aad738b603fd98b9f215 SHIELD_env.blend
18850f2156629eccd26d7f0c7c91ff994f5437bd6ee404180c47051da12ea72e SHIELD_env.mp4
078acc03d355684b066246f6b91d8f3f956f516fb728a8f85e581cd024103fe8 src/apply_env.py
