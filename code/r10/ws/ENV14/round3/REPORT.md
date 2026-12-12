# ENV14 opening R3 — cloud detail only

Request r10-END-ENV14-20261209d. Both shots 209 native EEVEE 960×540 / 12 spp / 30fps frames; complete MP4s, editable blends, six local paired comparisons.

Only sky shader bright-slit radiance and compositor glare were changed relative to the accepted R2 recipe: modulated luminous clouds by the existing domain-warped density, reduced core intensity 16→5, slightly boosted the textured A4/A1 bank, reduced Fog Glow. No lighting, camera, pose, sword or material changes to actors. R2 sources and outputs unchanged.

Run from this directory (new TITAN input: copy it into input/ and use the same shot range):
```bash
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
for sh in A1 A4; do
  "$B" -b "$PWD/input/${sh}_titan.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/apply_env.py" -- "$sh" "$PWD/${sh}_env.blend"
  "$B" -b "$PWD/${sh}_env.blend" --disable-autoexec -t 3 --python-exit-code 1 --python "$PWD/src/samples.py" -- "$sh" "$PWD"
done
bash src/render_all.sh
/tmp/fxvenv/bin/python -B src/report.py
```

|4K frame|Slit Y P90 source/R2/R3|White Y>249 % source/R2/R3|Dark right median source/R2/R3|
|---:|---|---|---|
|0|243.3 / 254.3 / 235.4|0.63 / 23.82 / 0.70|98.7 / 79.8 / 79.8|
|60|229.3 / 249.3 / 223.6|0.47 / 10.49 / 0.99|66.1 / 83.4 / 83.4|
|105|229.1 / 245.7 / 217.7|0.27 / 3.19 / 1.01|58.6 / 85.5 / 85.5|
|248|250.2 / 254.9 / 238.1|25.21 / 29.68 / 0.00|82.0 / 64.7 / 64.7|
|278|250.1 / 252.0 / 230.4|26.55 / 14.67 / 1.00|83.7 / 75.6 / 75.6|
|331|249.8 / 254.9 / 239.4|17.44 / 29.66 / 0.85|74.4 / 64.8 / 64.8|

ROI x0–319,y0–179; encoded luma Y prime. Right dark ROI x800–959,y0–129. These are fixed screen windows, not semantic sky masks.

R3 eliminates most white clipping but A4 bright bank now underexposes the source somewhat, especially f278; preserve as a candidate, Lor can tune radiance. R3 initial sample teardown hit a Metal NSException after saving all A1 samples; separate final builds and saved-scene render processes completed. All original action curves, camera and evaluated actor transforms, geometry and 13 actor material signatures match on reload. No source pixels in render, no upload, no Codex.

## SHA256
```text
90aef99562689cf341c8af53325d54068f9aa5501b7c5b25b319c37873a85c1a  A1_env.blend
188c6fedeb3583a293b0724b513b9aad660e74e8528e0d38890bc0a686c50b24  A4_env.blend
c410d83c0913f9ced80b8f6a916c8bcb1f7abdd78db83cec6ba94b691232224e  A1_env.mp4
8e9adf75b25c1c1a000dd904a0bfbd8a8000dbc69340844282b81e8129091140  A4_env.mp4
cd92d2e43003ef28f45234424ec3bc37ce1f1e493c10d81d0295f397ce3477ea  src/apply_env.py
```
