# R10 TITAN round 3 — opening integration

## Verdict
First priority delivered: independent A1/A4 Blender files, all 209 native PNGs, 332-frame OPEN video, 28 local top/bottom comparison PNGs. Lor timing E1 passes. No old character or Infinity Gauntlet in the two delivered scenes. Not a claim of exact original appearance, physical shoulder support, or deformation-free action. A4 global motion metric differs from reference; see limits.

## Inputs and scope
- Original A1/A4 r10v3 copied into integrate/input; round2 no-gauntlet rig and two pose references copied. Original files and LOOK were not modified.
- Delete old titan tree (including its hero/intro descendants); preserve original environment, including intro-named sky/rubble/terrain. Append only actor hierarchy and sword, no studio cameras or lights. Helmet hidden; no gauntlet/gem meshes, packed source textures.
- Camera transform/lens/shift/sensor/clipping sampled before and after all 209 frames, independently reopened and compared; max absolute difference 0.0. Source camera action untouched. Scene range A1=1..106, A4=1..103; 30 fps; 960x540 EEVEE 12 samples.

## Timing and shot construction
A1 scene f1 maps to 4K f0; A4 scene f1 maps to 4K f229. Join exactly A1[0,106) + LOOK[106,229) + A4[0,103). LOOK is independently confirmed 960x540/30fps/332 frames. Final is video-only, no original audio.

- Final stream: 960x540, 30/1, 332 frames, 11.066667 s.
- Original verify_timing.py: E1_pass=True; cuts_gt0.3=[106, 154, 229]; other_gt0.2=[].
- A1 locked fraction=1.0; MAD median=1.26. A3 first/half/settle=167/178/183, bg shift after188=6.
- A4 dx first10=0 px and total=41 px, MAD median=6.68. Frozen camera passes, but global phase correlation is influenced by new foreground pose/position; opposite sign vs reference target remains a review issue.

## Performance and geometry checks
| Shot | Old character objects removed | Jaw range | Distinct JawOpen values | Camera max diff | Sample max palm-to-grip min distance (mm) | Sample blade/face overlap pairs |
|---|---:|---|---:|---:|---:|---:|
| A1 | 204 | 0.000–0.819 | 78 | 0.0 | 0.046 | 0 |
| A4 | 188 | 0.010–0.928 | 101 | 0.0 | 0.051 | 0 |

- A1 uses accepted 26.7-degree crouch with small thoracic breath, leftward head turn/tilt for f0–9, eased return by f30, animated emphasis and 2 eyelid pulses. Old Speech / lower jaw sampled every frame and mapped to float JawOpen (not integer); early f15–21 added a small envelope. This is old authored speech timing, not phoneme-level alignment.
- A4 blends accepted crouch and deeper f248 pose, then neutral upright spine/leg controls by f278. Hand FK solves wrist targets, Child-Of stays on hand; sword raised after f263, settles toward right shoulder. Rightward screen target grows to .64. Two eyes blink on authored envelopes.
- Projected head and shell bbox measured from evaluated mesh, not inferred from camera settings. Root uniform scale and position fitted to authored screen anchors; model can be partially below terrain since legs are outside opening crop. Not a foot-contact test.

| Frame (4K) | Head u | Head v down | Shoulder width / frame | JawOpen | Blade-to-right-shell vertex min (mm) |
|---|---:|---:|---:|---:|---:|
| 0 | 0.435 | 0.250 | 0.590 | 0.000 | 490.0 |
| 9 | 0.435 | 0.250 | 0.590 | 0.000 | 481.0 |
| 30 | 0.455 | 0.235 | 0.593 | 0.333 | 491.6 |
| 48 | 0.461 | 0.232 | 0.595 | 0.809 | 483.4 |
| 105 | 0.490 | 0.225 | 0.600 | 0.000 | 456.5 |
| 229 | 0.450 | 0.300 | 0.550 | 0.133 | 515.1 |
| 248 | 0.430 | 0.390 | 0.580 | 0.780 | 528.6 |
| 278 | 0.540 | 0.220 | 0.610 | 0.530 | 577.1 |
| 299 | 0.580 | 0.215 | 0.630 | 0.407 | 31.4 |
| 331 | 0.640 | 0.225 | 0.640 | 0.010 | 30.7 |

- Final f331 blade-to-shoulder sampled distance reduced from ~140mm to ~30.7mm; visibly carried near shoulder, but not proven load-bearing contact. Hand nearest-distance alone is not a penetration proof (round2 known residual digit intersections). No blade-face triangle intersection in sampled frames.
- Existing rigid/soft shoulder seam limitations persist, especially raised right arm. Camera and exact source pose not both independently solved from raw pixels; these are authored target fits and local comparisons. The f1000 overhead correction remains separate second priority.

## Reproduction and outputs
- Input snapshots: input/; reusable pose tables: qa/poses.json (generated with src/pose_input.py).
- Build each shot: Blender -b --factory-startup --python-exit-code 1 --python src/integrate.py -- A1 (and A4).
- Reopen QA: Blender -b --factory-startup --python-exit-code 1 --python src/verify_blend.py.
- Render, concatenate, run Lor timing test, and produce comparison images: bash src/render_and_join.sh. The script uses existing r10/src/render_seq.py and existing miniconda Python for NumPy in verify_timing.py.
- Comparison files compare/step12_001.png…028.png (f=0,12,…324; top 4K reference downscaled, bottom new render, 960x1080). No source pixels in render scenes.
- Attribution and provenance caveat: ../ATTRIBUTION.md. Nested NC-ND source was excluded; chain of rights for downloaded outer glTF remains unresolved. Local evaluation only.

## Receipt
- renders/A1: 106 native PNG frames; first=6d601dc3c7b07088a3f8c0f5a43d65e45b4b45d729a0634d2234368797eb2f93, last=b21ee6d827112e5982a2e436049b1241b47683ad6cdef0bebcee6968c6ab0341
- frozen input copy matches original: A1_r10v3.blend: 14738782 bytes; SHA256 82afa38953ad44362dd32500484a98cc79819cc2da857868f182346c09ca617d
- renders/A4: 103 native PNG frames; first=6061ede0343317d1c5078e65d8f7747d28b2227a83e488351770455417e0381f, last=bb5367892435889dcf5aa9010ad443ac6a8b10b5154f31cb0889e4cba68cd2f7
- frozen input copy matches original: A4_r10v3.blend: 14114125 bytes; SHA256 e338620380da165e457b99e4e623db4a9b17ab115c6fe84506a2bcf85bf8cf35
- comparison PNG count=28; first=7a365bb9efc395596f030aa2a104556e77ca120bc2715cd1b795751ea825e65f, last=b147b60a002fea666406975a56a0bf1799fd29a673ba9d3bc2051713768ca278
- A1_titan.blend: 48303808 bytes; SHA256 7365a72676d3df793f2b63c456e849d294b756723e0051e58754ec2857271d0c
- A4_titan.blend: 48377643 bytes; SHA256 0d041db0f61a8adb092bd7236a0517b76b6d010b8283dd5bcaa72b9938598f28
- OPEN-0-11s.mp4: 4882184 bytes; SHA256 f7d5177b76ae0831244ac8c2edb4503fb8c017c21e372d2fac59ea02576a9d1b
- integrate.py: 15007 bytes; SHA256 f067d8300c5c098a56d69b7b5ce2328971e09baeb5c1bdfaf4bf28a9dc6e596f
- verify_blend.py: 4602 bytes; SHA256 6efc56cafc21e289b6e4b97748b6c2b35ed9dafbf2de47ffdd9ed99b47a9640a
- render_and_join.sh: 2117 bytes; SHA256 928a7144f8a5b69ee7371f89e6bff51fad4defce1f2811996abc43684963bc29
- reopen_integrate.json: 79668 bytes; SHA256 afcce4c569397cdfd14e9cc91142daf19695e8ef3c5bd56fc3c238dd0951e211
- timing.json: 313 bytes; SHA256 bb8957dde012e323fb78aad561db79973100fb64b3e6d1fdf2f2ac5a261841cb

## Second priority: f1000 local candidate
Independent candidate in f1000-repair/f1000_candidate.blend; see f1000-repair/REPORT.md and qa/reopen.json. Thumb penetration proxy and shoulder/wrist strain reduced, but visible shoulder seams remain a fail. No edits to delivered opening scenes.
Report SHA256 277fcd7d3cac821f9f0ab42d91c6d1e9b067fe5c0fd19c117c8a6ddb6dd21ec8
