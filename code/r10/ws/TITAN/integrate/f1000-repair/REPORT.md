# R10 TITAN f1000 — second priority corrective candidate

## Verdict
Independent pose-specific repair, no change to A1/A4 or round2 input. Thumb-to-handle signed nearest-normal proxy substantially improved; shoulder/wrist strain reduced, but visible gaps and layered armor edges remain. Not production-ready.

## Actual mesh grip on re-open
| Item | Baseline | Candidate |
|---|---:|---:|
| L thumb nearest distance (mm) | 0.067 | 0.492 |
| L thumb max negative depth proxy (mm) | 17.836 | 0.718 |
| L palm nearest distance (mm) | 7.347 | 7.347 |
| L palm max negative depth proxy (mm) | 0.000 | 0.000 |
| R thumb nearest distance (mm) | 0.106 | 0.011 |
| R thumb max negative depth proxy (mm) | 5.841 | 1.662 |
| R palm nearest distance (mm) | 2.705 | 3.364 |
| R palm max negative depth proxy (mm) | 0.000 | 2.444 |

Nearest-normal signed distance on evaluated handle triangles; not robust solid intersection proof. Earlier round2 used a different evaluation path and reported L-thumb 27.9 mm. Here the baseline and candidate use the exact same reopened procedure, so compare these numbers only. Thumb optimization updates all three native joint rotations and preserves the rest of grip/weapon attachment. Both palms remain within 10 mm.

## Local edge strain
| Region | p99 before→after | >2x before→after | >2x and >5 cm before→after |
|---|---:|---:|---:|
| shoulder | 2.862→2.051 | 183→79 | 82→18 |
| wrist | 2.822→1.937 | 52→10 | 26→0 |

Pose-space edge constraints were solved only in targeted shoulder and left wrist region, then fitted back to rest space through numerical per-vertex skinning Jacobians. Corrective shape keys driven by TITAN_RIG[OverheadCorrective], independent of other poses; reopened toggle 1→0→1 passed. Setting 0 reverts the local shape correction and original corrective-smooth strength, but not optimized thumb rotations; original baseline.blend is the full rollback. Max displacements capped at .13m shoulder / .075m wrist. No armature topology change. No gauntlet or gems.

Visual QA: normal vs hidden-caps and hidden-all-shells diagnostic renders show that the shoulder/cuff soft mesh and rigid-shell boundaries are still not visually clean. Do not use this as proof of zero tears or zero intersections. Needs closed overlap/transition geometry and shot-level pose review.

## Outputs
- f1000_candidate.blend, baseline.blend; native 960x540 stills and grip closeups under renders/.
- renders/shoulder_AB.png: left original round2 pose, right corrected candidate, identical studio camera.
- qa/repair.json, qa/reopen.json, src/repair.py, src/reopen.py, src/diagnose_cap.py.
- Reproduce with existing Blender: --background --factory-startup --python-exit-code 1 --python src/repair.py; then src/reopen.py.
- Original imported asset rights warning remains in ../../../ATTRIBUTION.md; no upload or publication.

## SHA256
- baseline.blend: bff145453f3df8242caf587eb257c312ad64877650e62bfd0cc53dfab31caab8
- f1000_candidate.blend: 0e795f97861b440ea233e1001cbace57081a9d7f745cc857d6cd823072a66c79
- qa/repair.json: e2ac5b43eb6a540d148702aaf80ceae27cd91fae60dd118b79901df30319c469
- qa/reopen.json: 646534225c00663c4b2220d9f38c09906dda43f675a5e7d0e965c4062ab7ddfe
- src/repair.py: b6795a79ddf3e6c2653e1dd153247dce32471c936333c05a198570ce6cbf344c
- src/reopen.py: 6679e9239b58c85c8ef79fd548009860aa9d482adbe83ae8b90408b7f7c8e849
- renders/shoulder_AB.png: 66a58d072fa25e6d59563c6f4440589c651c2cb5b0735116388f795dd7322ea5
