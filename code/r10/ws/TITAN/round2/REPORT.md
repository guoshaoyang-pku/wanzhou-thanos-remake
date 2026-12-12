# R10 TITAN — round 2 delivery / no-gauntlet revision

## Verdict
Gauntlet continuity hard requirement: PASS (7/7 reopened files). Pose, bare-hand and grip proximity improvements: delivered. Not a final animation/production acceptance: raised-arm soft mesh distortion and grip penetration remain; see explicit failures below. This continuation did NOT rebuild the existing model; reopened the successful no-gauntlet build from 13:02, rendered hand close-ups, and refreshed comparison plates. Writes confined to this round2 workspace. No Codex, external upload, purchase, or master changes.

## 1. No Infinity Gauntlet — hard invariant
- Actual removed imported meshes: TITAN.gauntlet (3625 vertices), TITAN.gems (385 vertices); remove unused corresponding Material.003 material and two textures. Not hide-only. Original assets/round1 evidence remain unchanged. Helmet remains separately hidden as previously requested.
- All 7 delivered .blend files reopened: T, f0, f60, blink, f248, f1000, main. No forbidden object, mesh, material, texture. All contain the same 133-bone rig with 28 packed images and no unpacked file images.
- Left bare hand and forearm mirrored from native right component: 1420 source vertices, 1177 after weld; native right body 7313 after weld. Same dark violet skin material; both have 733 vertices with >0.60 hand/finger influence, using the original corresponding finger bones. Left whole mesh: zero unweighted vertices, zero residual right-side weights. Both hands: zero opposite-side weights on selected hand vertices.
- Rendered at 960x540: renders/f0_bare_hand_L.png and renders/f0_bare_hand_R.png (actual opening pose), renders/T_bare_hand_L.png and renders/T_bare_hand_R.png (neutral QA), plus f1000_both_grip_front.png/reverse.png. Armor wrist cuffs are matching normal armor, not Infinity Gauntlet.

## 2. Pose / framing / costume
| Frame | Reference PTS (s) | Torso pitch forward (deg) | Knee flex L/R (deg) | Body alpha height | Root z (m) |
|---|---:|---:|---:|---:|---:|
| f0 | 0 | 26.67 | 78.9/78.9 | 88.1% | 0.00 |
| f60 | 2 | 26.67 | 78.9/78.9 | 88.5% | 0.00 |
| f248 | 8.266687 | 34.44 | 90.4/90.4 | 79.6% | 0.00 |
| f1000 | 33.333312 | -12.89 | 96.2/66.4 | 73.5% | 0.95 |

Pitch is measured from pelvis-to-neck axis, knee flex from joint vectors, and visible height from an independently rendered no-sword alpha mask. f0/f60 crouch instead of standing; f248 bends deeper and has a separate head gesture / jaw opening; f1000 is airborne, lowest asset vertex z=1.306m in adopted scene units (root z=.95m), both knees folded, axis=(.780,.600,-.180) for a backward-angled sword. f0 height 88.1% vs requested approx 85%. Shoulder width expansion up to 15% local mesh coordinate scale; upper arm radial thickness up to 10%, tapered. Actual posed shell width f0 1.710m, f248 1.706m, f1000 1.753m. These are not a claim of exact source silhouette ratios. Darker purple skin, roughness floor .49 for gold, anisotropy .25; studio lighting is not original shot lighting. Camera and expression approximated, not exact match. f0/f60 differ primarily in head/jaw; no full animation. Ground not modeled: min mesh z=-.120/- .125m at opening/deep crouch, so do not claim floor contact.

## 3. Actual hand-to-sword surface QA
BVH nearest triangle on evaluated grip cylinder; hand groups use >.60 weighted vertices. All values in adopted 3.6m character-height scene units. These are mesh surface distances, NOT just bone anchor residual. Signed nearest-normal negative depth is a penetration proxy, not robust closed-volume collision.
| Frame/side | Palm min (mm) | Palm vertices within 10mm | Largest per-digit nearest distance (mm) | Max negative-depth proxy (mm) |
|---|---:|---:|---:|---:|
| f0/R | 0.03 | 18 | 0.77 | 10.3 |
| f60/R | 0.03 | 18 | 0.77 | 10.3 |
| f248/R | 0.03 | 18 | 0.77 | 10.3 |
| f1000/R | 2.71 | 9 | 1.93 | 10.8 |
| f1000/L | 7.35 | 2 | 0.39 | 27.9 |

Palm <10mm gate passes for all tested grasp sides; all five digits have mesh samples <10mm. Fingers are posed individually, with right Child-Of and optional left IK follow; grip shaft center elongated in round2 to fit both hands. **Not collision-free:** f1000 left thumb penetration proxy 27.9mm; other nonzero proxies too. Further corrective thumb opposition / wrist solve needed before close-up animation.

## 4. Armor and deformation
Six native UV-derived rigid parts (chest, abdomen, shoulder L/R, cuff L/R) bound to independent controls, paired with flexible inset underlayer; no rigid edge >2x. Continuous UVs retained at welded source vertices. Soft topology still fails extreme motion.
| Frame | Soft body edge p99 ratio | >2x edges | >2x and >5cm growth | Left forearm >2x edges | max foot IK residual (mm) |
|---|---:|---:|---:|---:|---:|
| f0 | 2.064 | 250 | 92 | 2 | 0.029 |
| f60 | 2.064 | 251 | 92 | 2 | 0.029 |
| f248 | 2.199 | 311 | 144 | 1 | 0.157 |
| f1000 | 2.188 | 274 | 106 | 70 | 0.091 |

**Fail:** f1000 shoulder/armpit and cuff transitions still show distortion in local front and side renders; 274 >2x body edges (106 also >5cm), 70 left forearm >2x. No zero-tear / no intersection claim. Counts are not directly comparable to round1 because topology was welded and rigid patches added. Next targeted correction: separate deformable sleeve from isolated shell boundaries with closed transition geometry and use per-pose shoulder/cuff corrective shapes, then verify actual intersection and close-up silhouette; do not increase global smoothing or call rigid edge pass a soft-body pass.

## 5. Files / reproduction
- TITAN_rigged.blend, pose_{T,f0,f60,blink,f248,f1000}.blend.
- compare/{f0,f60,f248,f1000}.png, 1920x540, left reference/right 960x540 native EEVEE (16 spp). Reference PTS retained in reference/*_pts.log; source frames not included in Blender scene.
- renders/ includes body masks, detailed shoulder views and hand close-ups.
- qa.json (measured evaluated edges and mesh grip), qa/reopen.json (seven-file independent reopen), qa/reopen.log, qa/build.log.
- Reproduce from round2: bash src/reproduce.sh (build, reopen, compare, report). Build uses outer local glTF only. src/rig_before_remove_gauntlet.py and qa/before_remove_gauntlet retain pre-removal provenance. Do not use earlier round1/round2 trial blends or screenshots for final character.
- Attribution and provenance: ../ATTRIBUTION.md. Nested NC-ND source is excluded; outer glTF chain of rights unresolved. Local private evaluation only; no publication.

## 6. Receipt

- TITAN_rigged.blend: 47325443 bytes; SHA256 aa43cc1fdd8e3b71596cb471fc15339fdef8c0ae14419043083106c866c7cd94
- src/rig.py: 40668 bytes; SHA256 db6852b77d515019b8394482e027ab40f9028f7ccd0ed83baece57d04eaa414c
- src/extra_qa.py: 5315 bytes; SHA256 76b45893f38a6ed6450c8e2376edb86e2efbcc90e087bbd2a47b7e7a48c9e198
- qa.json: 15870 bytes; SHA256 b5f56d67a85fa85122cf1847e341eefa74e9ad4884e3a76184b7012aec5a2242
- qa/reopen.json: 16116 bytes; SHA256 42a566961385b9b503025b9b31096e8fab7231aedf64f7b848879bc5cc0530d3
- renders/f0_bare_hand_L.png: 765311 bytes; SHA256 5359ca824c26b1f0f23541643246c251afff00189dc890668167e060314afc6a
- renders/f0_bare_hand_R.png: 770340 bytes; SHA256 b3d4277ecea99e5098aa75deb33bbca88dd3e2d75593fdaaa9e048db53a50f4d
- renders/T_bare_hand_L.png: 602015 bytes; SHA256 68a0ae43d264c9b8cb6fe9b28cb2168c534ef68faf26195e5918da7432a19faa
- renders/T_bare_hand_R.png: 618782 bytes; SHA256 eee871777af16e34993dbc98f83d17372025d0b725936ab96c297f6e7dda92ca
- compare/f0.png: 1449556 bytes; SHA256 dcecd0ff4514731db3e9cb4bca4abdcd8d744906efc4c2e169dc7d399943b7dc
- compare/f60.png: 1516729 bytes; SHA256 e851a051237e1ccb65b12fdd1e344bb36ad49f758e7b5d62c0ccfb9ac35eae08
- compare/f248.png: 1397603 bytes; SHA256 c00c18ddecdad438fb06230596732e13d58bb0db71b1c7038208b32d798ddd08
- compare/f1000.png: 900407 bytes; SHA256 af2f46f3f7a6cb663805f7a5b6325104d6f4147c5125b79777bdec3298deb837
