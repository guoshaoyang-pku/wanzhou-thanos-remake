from pathlib import Path
import json, hashlib, subprocess, struct
W=Path(__file__).resolve().parents[1]
q=json.loads((W/'qa.json').read_text());a=json.loads((W/'qa/reopen.json').read_text())
assert set(a)=={'T','f0','f60','blink','f248','f1000','main'}
for k,v in a.items():
 assert not any(v[n] for n in ('gauntlet_objects','gauntlet_meshes','gauntlet_materials','gauntlet_textures')),k
 assert v['hands']['l']['unweighted_vertices']==0 and v['hands']['l']['right_weight_whole_mesh']==0
frames=('f0','f60','f248','f1000')
def mask(k):
 data=subprocess.check_output(['ffmpeg','-v','error','-i',str(W/'renders'/f'{k}_bodymask.png'),'-vf','alphaextract','-f','rawvideo','-pix_fmt','gray','pipe:1'])
 ys=[i//960 for i,x in enumerate(data) if x>127];return (max(ys)-min(ys)+1)/540*100
def pts(k):return next(x.split('pts_time:')[1].split()[0] for x in (W/'reference'/f'{k}_pts.log').read_text().splitlines() if 'pts_time:' in x)
def mm(x):return 1000*x
lines=['# R10 TITAN — round 2 delivery / no-gauntlet revision','',
'## Verdict','Gauntlet continuity hard requirement: PASS (7/7 reopened files). Pose, bare-hand and grip proximity improvements: delivered. Not a final animation/production acceptance: raised-arm soft mesh distortion and grip penetration remain; see explicit failures below. This continuation did NOT rebuild the existing model; reopened the successful no-gauntlet build from 13:02, rendered hand close-ups, and refreshed comparison plates. Writes confined to this round2 workspace. No Codex, external upload, purchase, or master changes.','',
'## 1. No Infinity Gauntlet — hard invariant','- Actual removed imported meshes: TITAN.gauntlet (3625 vertices), TITAN.gems (385 vertices); remove unused corresponding Material.003 material and two textures. Not hide-only. Original assets/round1 evidence remain unchanged. Helmet remains separately hidden as previously requested.','- All 7 delivered .blend files reopened: T, f0, f60, blink, f248, f1000, main. No forbidden object, mesh, material, texture. All contain the same 133-bone rig with 28 packed images and no unpacked file images.','- Left bare hand and forearm mirrored from native right component: 1420 source vertices, 1177 after weld; native right body 7313 after weld. Same dark violet skin material; both have 733 vertices with >0.60 hand/finger influence, using the original corresponding finger bones. Left whole mesh: zero unweighted vertices, zero residual right-side weights. Both hands: zero opposite-side weights on selected hand vertices.','- Rendered at 960x540: renders/f0_bare_hand_L.png and renders/f0_bare_hand_R.png (actual opening pose), renders/T_bare_hand_L.png and renders/T_bare_hand_R.png (neutral QA), plus f1000_both_grip_front.png/reverse.png. Armor wrist cuffs are matching normal armor, not Infinity Gauntlet.','',
'## 2. Pose / framing / costume','| Frame | Reference PTS (s) | Torso pitch forward (deg) | Knee flex L/R (deg) | Body alpha height | Root z (m) |','|---|---:|---:|---:|---:|---:|']
for k in frames:
 v=a[k];ks=list(v['knee'].values());lines.append(f"| {k} | {pts(k)} | {q[k]['torso_tilt_deg']:.2f} | {ks[0]['knee_flex_deg']:.1f}/{ks[1]['knee_flex_deg']:.1f} | {mask(k):.1f}% | {v['root_z']:.2f} |")
lines+=['','Pitch is measured from pelvis-to-neck axis, knee flex from joint vectors, and visible height from an independently rendered no-sword alpha mask. f0/f60 crouch instead of standing; f248 bends deeper and has a separate head gesture / jaw opening; f1000 is airborne, lowest asset vertex z=1.306m in adopted scene units (root z=.95m), both knees folded, axis=(.780,.600,-.180) for a backward-angled sword. f0 height 88.1% vs requested approx 85%. Shoulder width expansion up to 15% local mesh coordinate scale; upper arm radial thickness up to 10%, tapered. Actual posed shell width f0 1.710m, f248 1.706m, f1000 1.753m. These are not a claim of exact source silhouette ratios. Darker purple skin, roughness floor .49 for gold, anisotropy .25; studio lighting is not original shot lighting. Camera and expression approximated, not exact match. f0/f60 differ primarily in head/jaw; no full animation. Ground not modeled: min mesh z=-.120/- .125m at opening/deep crouch, so do not claim floor contact.','',
'## 3. Actual hand-to-sword surface QA','BVH nearest triangle on evaluated grip cylinder; hand groups use >.60 weighted vertices. All values in adopted 3.6m character-height scene units. These are mesh surface distances, NOT just bone anchor residual. Signed nearest-normal negative depth is a penetration proxy, not robust closed-volume collision.','| Frame/side | Palm min (mm) | Palm vertices within 10mm | Largest per-digit nearest distance (mm) | Max negative-depth proxy (mm) |','|---|---:|---:|---:|---:|']
for k in frames:
 for side in ('r','l'):
  g=q[k].get('grip_surface_'+side)
  if not g:continue
  lines.append(f"| {k}/{side.upper()} | {mm(g['palm']['min_m']):.2f} | {g['palm']['within_1cm']} | {max(mm(x['min_m']) for n,x in g.items() if n!='palm'):.2f} | {max(mm(x['negative_max_m']) for x in g.values()):.1f} |")
lines+=['','Palm <10mm gate passes for all tested grasp sides; all five digits have mesh samples <10mm. Fingers are posed individually, with right Child-Of and optional left IK follow; grip shaft center elongated in round2 to fit both hands. **Not collision-free:** f1000 left thumb penetration proxy 27.9mm; other nonzero proxies too. Further corrective thumb opposition / wrist solve needed before close-up animation.','',
'## 4. Armor and deformation','Six native UV-derived rigid parts (chest, abdomen, shoulder L/R, cuff L/R) bound to independent controls, paired with flexible inset underlayer; no rigid edge >2x. Continuous UVs retained at welded source vertices. Soft topology still fails extreme motion.','| Frame | Soft body edge p99 ratio | >2x edges | >2x and >5cm growth | Left forearm >2x edges | max foot IK residual (mm) |','|---|---:|---:|---:|---:|---:|']
for k in frames:
 b=q[k]['TITAN.body'];l=q[k]['TITAN.left_bare_forearm']
 lines.append(f"| {k} | {b['edge_p99']:.3f} | {b['edges_gt2']} | {b['gt2_and_growth_gt5cm']} | {l['edges_gt2']} | {mm(max(q[k]['IK'].values())):.3f} |")
lines+=['','**Fail:** f1000 shoulder/armpit and cuff transitions still show distortion in local front and side renders; 274 >2x body edges (106 also >5cm), 70 left forearm >2x. No zero-tear / no intersection claim. Counts are not directly comparable to round1 because topology was welded and rigid patches added. Next targeted correction: separate deformable sleeve from isolated shell boundaries with closed transition geometry and use per-pose shoulder/cuff corrective shapes, then verify actual intersection and close-up silhouette; do not increase global smoothing or call rigid edge pass a soft-body pass.','',
'## 5. Files / reproduction','- TITAN_rigged.blend, pose_{T,f0,f60,blink,f248,f1000}.blend.','- compare/{f0,f60,f248,f1000}.png, 1920x540, left reference/right 960x540 native EEVEE (16 spp). Reference PTS retained in reference/*_pts.log; source frames not included in Blender scene.','- renders/ includes body masks, detailed shoulder views and hand close-ups.','- qa.json (measured evaluated edges and mesh grip), qa/reopen.json (seven-file independent reopen), qa/reopen.log, qa/build.log.','- Reproduce from round2: bash src/reproduce.sh (build, reopen, compare, report). Build uses outer local glTF only. src/rig_before_remove_gauntlet.py and qa/before_remove_gauntlet retain pre-removal provenance. Do not use earlier round1/round2 trial blends or screenshots for final character.','- Attribution and provenance: ../ATTRIBUTION.md. Nested NC-ND source is excluded; outer glTF chain of rights unresolved. Local private evaluation only; no publication.','',
'## 6. Receipt','']
paths=['TITAN_rigged.blend','src/rig.py','src/extra_qa.py','qa.json','qa/reopen.json','renders/f0_bare_hand_L.png','renders/f0_bare_hand_R.png','renders/T_bare_hand_L.png','renders/T_bare_hand_R.png']+[f'compare/{k}.png' for k in frames]
for n in paths:
 p=W/n;b=p.read_bytes()
 if p.suffix=='.png':
  dims=struct.unpack('>II',b[16:24]);assert dims==((1920,540) if n.startswith('compare/') else (960,540))
 lines.append(f"- {n}: {len(b)} bytes; SHA256 {hashlib.sha256(b).hexdigest()}")
(W/'REPORT.md').write_text('\n'.join(lines)+'\n')
print('REPORT', (W/'REPORT.md').stat().st_size,'bytes')
