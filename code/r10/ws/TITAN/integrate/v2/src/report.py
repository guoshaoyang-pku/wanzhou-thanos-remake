from pathlib import Path
import hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[1]
q=json.loads((W/'qa/reopen.json').read_text());before=json.loads((W/'qa/reopen_before_smooth.json').read_text())
t=json.loads((W/'qa/timing.json').read_text());ff=json.loads((W/'qa/ffprobe.json').read_text())['streams'][0]
assert t['E1_pass'] and t['cuts_gt0.3_f0_239']==[106,154,229] and int(ff['nb_frames'])==332
a=q['A4']['frames'];z=a[34:];m=a[49];e=a[-1]
assert len(z)==69 and all(x['tip_angle']>0 and x['blade_face_pairs']==0 and x['blade_cap_pairs']==0 for x in z)
assert 50<=e['tip_angle']<=60 and abs(m['shoulder_width']-.8)<.02
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p):return f'{p.name}: {p.stat().st_size} bytes; SHA256 {sha(p)}'
def rgb(path,box):
 b=subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-'])
 x,y,X,Y=box
 from statistics import median
 return [median([b[(j*960+i)*3+k] for j in range(y,Y) for i in range(x,X)]) for k in range(3)]
samples=[]
for name,box in [('A4_020',(395,143,425,173)),('A4_020',(395,210,420,230))]:
 samples.append({'frame':248,'box':box,'v1':rgb(W.parent/'preview'/f'{name}.png',box),'v2':rgb(W/'renders/A4/f_0020.png',box)})
for f,boxes in [(50,[(480,30,525,64),(490,115,512,142)]),(103,[(595,38,640,74),(597,115,623,143)])]:
 for box in boxes:samples.append({'frame':228+f,'box':box,'v2':rgb(W/'renders/A4'/f'f_{f:04}.png',box)})
(W/'qa/skin_pixels.json').write_text(json.dumps(samples,indent=2))
lines=['# R10 TITAN integrate v2 — Lor targeted revisions','',
'## Verdict','Delivered and independently reopened: A1/A4 native EEVEE sequences (209 frames), final OPEN (332 frames), 28 top/bottom local reference comparisons. E1 timing pass. A1 pose and facial animation exactly retained; A4 only changes right arm/cap/root from f264 onward. No environment/camera/light changes. Source files and previous integrate output unchanged.','',
'## Sword and framing','The same positive local Y blade tip is tracked continuously. The double-ended sword also has a negative tip, so the latter is below the grip; no blade deletion, flip or separate floating prop. Right hand Child-Of remains intact. Correct positive screen direction via camera-basis perspective projection and wrist FK, reduce broad-face alignment, place grip in front of shoulder, avoid BVH triangle overlap. Depth search then smooth f287–306 with a constrained screen-space Hermite trajectory.','',
f"- All 69 frames f263–331: positive tip above grip, angle {min(x['tip_angle'] for x in z):.2f}–{max(x['tip_angle'] for x in z):.2f} degrees from screen horizontal (+up), zero blade/face and blade/right-cap triangle overlap pairs in tested blade meshes.",
f"- f278: projected shoulder width {m['shoulder_width']:.3f} frame widths; head bbox {m['head_bbox']}; top margin {m['head_bbox'][1]*540:.1f}px; center u={(m['head_bbox'][0]+m['head_bbox'][2])/2:.3f}.",
f"- f331: blade angle {e['tip_angle']:.3f} degrees, grip uv={e['grip_uv']}, positive tip uv={e['tip_uv']} (above frame), nearest blade vertex/right cap surface {e['blade_cap_min_m']*1000:.2f}mm; no triangle overlap. This near-contact is not proof of mechanical load bearing or full collision-free body.",
f"- All lift frames maximum per-frame palm minimum distance {max(x['palm_min_m'] for x in z)*1000:.3f}mm; not a full penetration test.",
f"- Grip max image step {before['A4']['max_grip_step_px']:.2f} → {q['A4']['max_grip_step_px']:.2f}px/frame, p95 {before['A4']['p95_grip_step_px']:.2f} → {q['A4']['p95_grip_step_px']:.2f}. Remaining fastest motion is early lift; not a motion-capture match.", '',
'## Materials','Skin only: original texture retained, multiplier (.82,.40,.43), Hue/Saturation .76, metallic 0, specular .36, SSS .13, scale .026, radius (1,.38,.24). Eye/teeth unmodified. Bronze roughness floor .68 vs .49, specular .27, anisotropic .44, subtle UV directional micro-bump. No light or environment edits.','',
'Actual rendered RGB8 median patches (960x540, xyxy exclusive; manually chosen interior face patches, not a segmented skin ground truth; lighting-dependent):']
for s in samples:lines.append('- f'+str(s['frame'])+' '+str(s['box'])+': '+(str(s['v1'])+' → ' if 'v1' in s else '')+str(s['v2']))
lines+=['','The f248 forehead is substantially less blue and closer to gray-purple, but highlights remain brighter than the requested approximate source reference; A4 late cool lighting still yields a blue cast. Exact source skin RGB is not claimed, especially across changed camera orientations. Lighting/atmosphere belongs to LOOK.','',
'## Frozen contract / timing']
for s,v in q.items():
 lines.append(f"- {s}: {len(v['frames'])} frames; max camera/light/face/unmodified pose/root deltas "+'/'.join(str(max(x[k] for x in v['frames'])) for k in ('camera_diff','light_diff','face_diff','unchanged_pose_diff','unchanged_root_diff'))+'.')
lines += [f"- verify_timing.py unchanged: cuts={t['cuts_gt0.3_f0_239']}; E1_pass={t['E1_pass']}; extra cuts={t['other_gt0.2']}; A1_locked_frac={t['A1_locked_frac']}.",f"- A4 dx first10={t['A4_dx_first10']}, dx total={t['A4_dx_total']}, MAD median={t['A4_mad_median']}. A4 global phase correlation still differs from reference due to changed foreground; camera unchanged.",f"- {ff['width']}x{ff['height']} {ff['r_frame_rate']} fps {ff['nb_frames']} frames {ff['duration']}s. No source audio. A2/A3 from LOOK-v3 f106–228.",'',
'## Reproduction','1. Blender -b --factory-startup --python-exit-code 1 --python src/revise.py -- A1 (and A4).','2. Copy A4_titan.blend to qa/A4_before_smooth.blend; run src/verify.py; copy qa/reopen.json to qa/reopen_before_smooth.json; run src/smooth_grip.py and copy A4_smooth_candidate.blend to A4_titan.blend; rerun src/verify.py.','3. bash src/render_and_join.sh (960x540 EEVEE 12 samples, unchanged Lor verify_timing.py, local-only compare).','No Codex, upload, purchase, master changes. Same upstream attribution/rights caveat as prior REPORT.','',
'## Receipts']
for s,n in [('A1',106),('A4',103)]:
 files=sorted((W/'renders'/s).glob('f_*.png'));assert len(files)==n and all(struct.unpack('>II',x.read_bytes()[16:24])==(960,540) for x in files)
 lines.append(f"- renders/{s}: {n} native PNG; first={sha(files[0])}, last={sha(files[-1])}")
c=sorted((W/'compare').glob('step12_*.png'));assert len(c)==28 and all(struct.unpack('>II',x.read_bytes()[16:24])==(960,1080) for x in c)
lines.append('- compare/step12_001…028.png: 28 files, f0,12,…324; top original bottom v2; no reference pixels in render scenes.')
for name in ('A1_titan.blend','A4_titan.blend','OPEN-0-11s.mp4','src/revise.py','src/smooth_grip.py','src/verify.py','src/render_and_join.sh','qa/reopen.json','qa/timing.json','qa/skin_pixels.json'):
 lines.append('- '+info(W/name))
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('REPORT_OK',len(lines), (W/'REPORT.md').stat().st_size)
print('SKIN',samples)
