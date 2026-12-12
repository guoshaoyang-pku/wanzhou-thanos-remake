# f1000 — R10 v2 targeted second-priority repair

## Verdict
Delivered isolated f1000_candidate.blend plus native comparison renders and measured reopened QA. Dual-hand grip passes the 10mm nearest-surface gate and 3mm signed-normal penetration-proxy gate on the selected weighted vertices. Shoulder shell-body overlaps reduced but visible seams remain: NOT production-ready. No edits to either opening scene or earlier candidates.

## Plate repair
Baseline is the previous f1000_candidate with local shoulder and wrist correctives. Exact UV/nearest rest vertex correspondence for all four armor patches. A/B attempts deform shell edges toward underlying surface; rejected because p99 edge stretch and triangle overlap remain high. C/D are robust Kabsch rigid fits, preserving plate thickness/shape. D selected by lower total shell-body intersections, not because it proves clean seams.

- Four shell-body triangle-pair counts: 4006 → 3150 (21.4% reduction). These counts include intentional layered surfaces; not depth or a proof of tear-free mesh.
- D per-plate edge p99 and >2x edges:
  - TITAN.shell.L: p99 1.000856, >2x 0.
  - TITAN.shell.R: p99 1.000197, >2x 0.
  - TITAN.shell.Chest: p99 1.000129, >2x 0.
  - TITAN.shell.Abdomen: p99 1.000064, >2x 0.
- New pose-specific OverheadPlateFit toggles 1→0→1 on all four shell shape keys after reopening. Previous OverheadCorrective also toggles correctly. The complete rollback is baseline.blend.
- Actual front and side comparisons still show angular junctions and exposed seams around raised arms; an anatomically segmented closed cap/sleeve redesign remains required. Do not integrate this into production animation as a clean final.

## Grip
Six digits adjusted locally with full weighted-vertex handle-nearest triangle objective, native finger bones only; preserved grip constraints and previous thumb repair. All palms/digits: nearest distance <10mm, no selected vertex with signed nearest-normal negative depth >3mm. Signed-normal proxy is not closed-volume collision proof.

- Max negative-depth proxy across both hands: 10.815 → 2.444 mm (reopened).
- R palm: min 3.364 mm, max negative proxy 2.444 mm, >3mm count 0.
- R index: min 0.013 mm, max negative proxy 1.610 mm, >3mm count 0.
- R middle: min 0.029 mm, max negative proxy 2.284 mm, >3mm count 0.
- R ring: min 0.010 mm, max negative proxy 0.988 mm, >3mm count 0.
- R pinky: min 0.330 mm, max negative proxy 1.427 mm, >3mm count 0.
- R thumb: min 0.011 mm, max negative proxy 1.662 mm, >3mm count 0.
- L palm: min 7.992 mm, max negative proxy 0.000 mm, >3mm count 0.
- L index: min 0.702 mm, max negative proxy 0.862 mm, >3mm count 0.
- L middle: min 0.894 mm, max negative proxy 0.914 mm, >3mm count 0.
- L ring: min 0.597 mm, max negative proxy 1.254 mm, >3mm count 0.
- L pinky: min 0.063 mm, max negative proxy 0.648 mm, >3mm count 0.
- L thumb: min 0.492 mm, max negative proxy 0.718 mm, >3mm count 0.

## Files
- f1000_candidate.blend, baseline.blend; native final_full, final_grip_front/reverse, rigid_AB_front/side and four rejected/accepted-trial render sets in renders/.
- src/plate_fit.py, src/rigid_fit.py, src/grip_refine.py, src/reopen_final.py; run in that order with existing Blender -b --factory-startup --python-exit-code 1 --python PATH.
- qa/plate_fit.json, qa/rigid_fit.json, qa/grip_refine.json, qa/reopen_final.json. Same matte bronze / gray-purple material treatment as opening v2; no light changes.
- Private local evaluation only. No source uploads, master edits, Codex or asset purchase. Original asset provenance caveat unchanged.

## SHA256
- baseline.blend: 0e795f97861b440ea233e1001cbace57081a9d7f745cc857d6cd823072a66c79
- f1000_candidate.blend: 05e01b20e663e9f686e9ab5d3e8c92cdf44ed7cf893af402bfafca8ae028bb8e
- qa/reopen_final.json: d764f04509df410ad5ef2ec02a62a26bb174f8fd653749b1ee09e7613ee96201
- qa/rigid_fit.json: 23282aa2eedfe9612e93f8521e6a5c18465db0f6bebae00dbdbea9c28a6bc8cb
- qa/grip_refine.json: bef2bc5cc0198384440b838e84173f7b491eaf461e8a8e2525cebcedbd7ac634
- renders/rigid_AB_front.png: 2b74f385f932d1c03c81a9c55de1b6bdc3cf04ca46505ac581f676108478c14c
- renders/rigid_AB_side.png: e1ecb9f560f82ca42ecd6c0bbf188b5858ffd2e0bfe2ed53e8cdb9c330f176a7
