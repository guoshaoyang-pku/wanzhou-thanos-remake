from pathlib import Path
import json, hashlib, subprocess, struct, re
W=Path(__file__).resolve().parents[1]; R10=W.parents[2]; q=json.loads((W/'qa/reopen_integrate.json').read_text());t=json.loads((W/'qa/timing.json').read_text());ff=json.loads((W/'qa/ffprobe.json').read_text())['streams'][0]
assert t['E1_pass'] and t['cuts_gt0.3_f0_239']==[106,154,229] and int(ff['nb_frames'])==332
frames={s:json.loads((W/'qa'/f'{s}_fit.json').read_text()) for s in ('A1','A4')}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):return f"{p.name}: {p.stat().st_size} bytes; SHA256 {sha(p)}"
lines=['# R10 TITAN round 3 — opening integration','',
'## Verdict','First priority delivered: independent A1/A4 Blender files, all 209 native PNGs, 332-frame OPEN video, 28 local top/bottom comparison PNGs. Lor timing E1 passes. No old character or Infinity Gauntlet in the two delivered scenes. Not a claim of exact original appearance, physical shoulder support, or deformation-free action. A4 global motion metric differs from reference; see limits.','',
'## Inputs and scope','- Original A1/A4 r10v3 copied into integrate/input; round2 no-gauntlet rig and two pose references copied. Original files and LOOK were not modified.','- Delete old titan tree (including its hero/intro descendants); preserve original environment, including intro-named sky/rubble/terrain. Append only actor hierarchy and sword, no studio cameras or lights. Helmet hidden; no gauntlet/gem meshes, packed source textures.','- Camera transform/lens/shift/sensor/clipping sampled before and after all 209 frames, independently reopened and compared; max absolute difference 0.0. Source camera action untouched. Scene range A1=1..106, A4=1..103; 30 fps; 960x540 EEVEE 12 samples.','',
'## Timing and shot construction','A1 scene f1 maps to 4K f0; A4 scene f1 maps to 4K f229. Join exactly A1[0,106) + LOOK[106,229) + A4[0,103). LOOK is independently confirmed 960x540/30fps/332 frames. Final is video-only, no original audio.','',
f"- Final stream: {ff['width']}x{ff['height']}, {ff['r_frame_rate']}, {ff['nb_frames']} frames, {ff['duration']} s.",
f"- Original verify_timing.py: E1_pass={t['E1_pass']}; cuts_gt0.3={t['cuts_gt0.3_f0_239']}; other_gt0.2={t['other_gt0.2']}.",
f"- A1 locked fraction={t['A1_locked_frac']}; MAD median={t['A1_mad_median']}. A3 first/half/settle={t['A3_first_edge']}/{t['A3_half']}/{t['A3_settle95']}, bg shift after188={t['A3_bg_shift_after188_px']}.",
f"- A4 dx first10={t['A4_dx_first10']} px and total={t['A4_dx_total']} px, MAD median={t['A4_mad_median']}. Frozen camera passes, but global phase correlation is influenced by new foreground pose/position; opposite sign vs reference target remains a review issue.",'',
'## Performance and geometry checks','| Shot | Old character objects removed | Jaw range | Distinct JawOpen values | Camera max diff | Sample max palm-to-grip min distance (mm) | Sample blade/face overlap pairs |','|---|---:|---|---:|---:|---:|---:|']
for s,v in q.items():
 vals=v['frames'];lines.append(f"| {s} | {len(frames[s]['removed'])} | {v['jaw_range'][0]:.3f}–{v['jaw_range'][1]:.3f} | {len(set(round(x['jaw'],4) for x in vals))} | {v['camera_maxdiff']:.1f} | {1000*v['palm_sample_max_m']:.3f} | {v['face_overlap_pairs_samples']} |")
lines+=['','- A1 uses accepted 26.7-degree crouch with small thoracic breath, leftward head turn/tilt for f0–9, eased return by f30, animated emphasis and 2 eyelid pulses. Old Speech / lower jaw sampled every frame and mapped to float JawOpen (not integer); early f15–21 added a small envelope. This is old authored speech timing, not phoneme-level alignment.','- A4 blends accepted crouch and deeper f248 pose, then neutral upright spine/leg controls by f278. Hand FK solves wrist targets, Child-Of stays on hand; sword raised after f263, settles toward right shoulder. Rightward screen target grows to .64. Two eyes blink on authored envelopes.','- Projected head and shell bbox measured from evaluated mesh, not inferred from camera settings. Root uniform scale and position fitted to authored screen anchors; model can be partially below terrain since legs are outside opening crop. Not a foot-contact test.','',
'| Frame (4K) | Head u | Head v down | Shoulder width / frame | JawOpen | Blade-to-right-shell vertex min (mm) |','|---|---:|---:|---:|---:|---:|']
for s,keys,off in [('A1',[1,10,31,49,106],0),('A4',[1,20,50,71,103],229)]:
 for k in keys:
  v=q[s]['frames'][k-1];u,y,w=v['head_u_v_shoulder'];lines.append(f"| {off+k-1} | {u:.3f} | {y:.3f} | {w:.3f} | {v['jaw']:.3f} | {1000*v['blade_to_shoulder_vertex_min_m']:.1f} |")
lines+=['','- Final f331 blade-to-shoulder sampled distance reduced from ~140mm to ~30.7mm; visibly carried near shoulder, but not proven load-bearing contact. Hand nearest-distance alone is not a penetration proof (round2 known residual digit intersections). No blade-face triangle intersection in sampled frames.','- Existing rigid/soft shoulder seam limitations persist, especially raised right arm. Camera and exact source pose not both independently solved from raw pixels; these are authored target fits and local comparisons. The f1000 overhead correction remains separate second priority.','',
'## Reproduction and outputs','- Input snapshots: input/; reusable pose tables: qa/poses.json (generated with src/pose_input.py).','- Build each shot: Blender -b --factory-startup --python-exit-code 1 --python src/integrate.py -- A1 (and A4).','- Reopen QA: Blender -b --factory-startup --python-exit-code 1 --python src/verify_blend.py.','- Render, concatenate, run Lor timing test, and produce comparison images: bash src/render_and_join.sh. The script uses existing r10/src/render_seq.py and existing miniconda Python for NumPy in verify_timing.py.','- Comparison files compare/step12_001.png…028.png (f=0,12,…324; top 4K reference downscaled, bottom new render, 960x1080). No source pixels in render scenes.','- Attribution and provenance caveat: ../ATTRIBUTION.md. Nested NC-ND source was excluded; chain of rights for downloaded outer glTF remains unresolved. Local evaluation only.','',
'## Receipt']
for s,n in [('A1',106),('A4',103)]:
 files=sorted((W/'renders'/s).glob('f_*.png'))
 assert [p.name for p in files]==[f'f_{i:04d}.png' for i in range(1,n+1)]
 lines.append(f"- renders/{s}: {n} native PNG frames; first={sha(files[0])}, last={sha(files[-1])}")
 src=W/'input'/f'{s}_r10v3.blend';orig=R10/'blend'/f'{s}_r10v3.blend'
 assert sha(src)==sha(orig)
 lines.append('- frozen input copy matches original: '+info(src))
comp=sorted((W/'compare').glob('step12_*.png'));assert len(comp)==28 and all(struct.unpack('>II',p.read_bytes()[16:24])==(960,1080) for p in comp)
lines.append(f"- comparison PNG count={len(comp)}; first={sha(comp[0])}, last={sha(comp[-1])}")
for name in ('A1_titan.blend','A4_titan.blend','OPEN-0-11s.mp4','src/integrate.py','src/verify_blend.py','src/render_and_join.sh','qa/reopen_integrate.json','qa/timing.json'):
 lines.append('- '+info(W/name))
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('REPORT', (W/'REPORT.md').stat().st_size)
