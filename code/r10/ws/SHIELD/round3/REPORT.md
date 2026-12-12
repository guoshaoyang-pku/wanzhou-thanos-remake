# SHIELD R3 — local handoff to Lor

**Status: rendered; qualified handoff, not final collision clearance.**

## Assets and reproduction
- Final editable: SHIELD-r3.blend
- Preview: SHIELD-preview-r3.mp4, 960x540 / 30 fps / 394 frames (f990–1383), 13.133333 s.
- Source and R2 SHA unchanged. All writes confined to SHIELD/round3.
- 56 selected direct linked object ID overrides, 34 mesh data linked; no Append, no QA cameras/lights. Sword is a separate source root with its Child Of pointing at the local TITAN_RIG override. No named source collection. The individual-ID method avoids the hierarchy resync errors observed in the discarded trials. Old proxy hidden; source asset unchanged.
- Linked mesh/armature changes with preserved IDs are read on reopening. Local pose and grip animation remains an override; control/structural changes require rerun and revalidation. The grip template was calibrated from the TITAN pose_f1000 snapshot.
- Nominal height 3.223795 m vs hero 1.40165 m (2.30x); real sword 3.113 m.
- src/rebuild.sh contains the reconstruction sequence; all component steps executed individually, not rerun end-to-end as a shell script. Encoding is H.264; byte-identical output not guaranteed. Source files and local dependencies required.

## Specified corrections
- B6 f1116–1153: hero left foreground, Titan right middle distance, shot-only emissive halo. At f1135 head screen x 0.125 / 0.591 and depths 1.024 / 3.621 m.
- B4 f1095: diagonal native blade -27.93 deg; contact preserved. B5 f1108 front-facing silver shield, front normal dot camera 0.647. Physical orientation, not a texture swap.
- Other camera changes are replacement-asset crop compensation and B3/B5 motion restoration; R2 hero/weapon timings and 14 cuts retained.

## Motion: source / final / target (percent frame width per second)

|Shot|Source|Final|Target|Pass|
|---|---:|---:|---:|---|
|B00|131.54|133.62|131.53752431797184|True|
|B01|35.16|26.20|35|True|
|B02|0.00|281.74|N/A|2-frame excluded|
|B03|11.72|11.72|11.7|True|
|B04|33.15|33.15|33|True|
|B05|124.31|181.53|124|True|
|B06|42.25|37.06|42|True|
|B07|11.72|11.72|11.7|True|
|B08|63.02|49.72|63|True|
|B09|83.67|64.70|84|True|
|B10|227.54|199.56|228|True|
|B11|94.48|75.04|95|True|
|B12|0.00|0.00|0|True|
|B13|11.72|11.72|11.7|True|
|B14|11.72|11.72|11.7|True|

14/14 measurable; B00 only last nine frames of full source shot, matched to same interval. B02 excluded (two frames). Camera mismatch 0/394.

## Geometry readback
- Nine original contact anchors preserved, real sword-to-anchor maximum across contacts 0.100 mm (intentional 0.10 mm gap), shield-to-anchor max <0.001 mm.
- All measured objects stay above ground; min z: {'hero_min_z': 0.0029218336567282677, 'shield_min_z': 0.004999974742531776, 'titan_min_z': 0.0020160868298262358, 'sword_min_z': 0.011999059468507767}
- Maximum actual wrist-to-grip error 23.56 mm; sword-center error 0.0010 mm.
- BVH triangle overlap counts by frames: {'hero_shield': 0, 'hero_sword': 0, 'shield_sword': 0, 'titan_shield': 0, 'titan_hero': 0, 'titan_blade': 210, 'titan_grip': 394}
- Titan blade/body residual 210/394 (initial replacement 290/394); grip 394/394 includes legitimate hold contact, not a certified penetration count. Shoulder/armpit deformation and hand/thumb issues remain; do not claim zero internal penetration.

## Occupancy regressions
11/15 vs R2 15/15. Failed shots (relative width/height error):
- B01: 34.8% / 0.0%
- B03: 3.0% / 30.1%
- B07: 21.0% / 10.0%
- B14: 28.6% / 4.8%

Retained all 14 speed passes instead of another crop iteration; these four shots need occupancy cleanup on next approved pass.

## Review artifacts
- compare/step15_page01–05.jpg (28 pairs, every 15 frames plus f1383; top source / bottom R3).
- compare/key_B*.jpg and key pages (15 shot keys).
- preview_receipt.json, motion_receipt.json, visible_occupancy.json, geometry.json, geometry-final.log, link_receipt.json, retarget_receipt.json, patch_receipt.json.

## SHA256
- R2: c9360ec766c6f24e7fa4e5877de808d0cfe140adfd735fed7804b094e36542c3
- TITAN: aa43cc1fdd8e3b71596cb471fc15339fdef8c0ae14419043083106c866c7cd94
- R3 blend: efb6763de08c104fa2edef0e52b0a7f998190d9b5f9604d881d86871c9f76707
- R3 video: 9dcdd70ee54326bb9fc40a1ff038ec9054a0c9c5d5aa0524eb803f3cbf6f1e8b
