# TITAN R10 — asset rig candidate / NOT final integration

## Status
Native rig candidate delivered and reopened; not a final pass. Shoulder/underarm deformation and source likeness remain below Lor acceptance. No change outside this workspace. No Codex, upload or publication.

## Provenance / selection
Read LOR-PLAN, README, LOR-TIMING and AGY P0. Both outer glTF archives include CC-BY-4.0 license.txt; credit in ATTRIBUTION.md. **The nested character source archive has a conflicting CC-BY-NC-ND-4.0 license from TheSitthikorn and closely matching topology/weights**. It was inspected for provenance but excluded from the build. Do not treat the outer license as a verified chain of rights; private evaluation only pending original rights clarification. Sword source FBX is not selected: glTF already provides assembled material textures and all 25 rigid meshes.

## Rig
Imported weighted outer glTF (122 bones; 5 weighted meshes: 8668 body, 3625 gauntlet, 385 gems, 2973 face, 1233 helmet = 16884 vertices). Retained original face and body deform groups; added 4 leg IK controllers and 1 left grip controller (127 total). Helmet is independent and hidden, not deleted. Leg joint centers unchanged, thigh/calf rest axes aligned to ankle and knee, IK with poles, no stretch; left upper/lower-arm axes aligned for optional two-hand IK. Targeted shoulder/elbow weights and corrective smooth; original lower body, face and weapon weighting preserved except intended joint axis and control changes. Native jaw, eyelid, lip corner and brow bones weighted; custom controls JawOpen/Blink/Smirk/FaceBrow on TITAN_RIG. Skin-only material warmer, eyes and teeth retain original material. No external custom runtime scripts needed after file reopen; drivers are simple property expressions.

Sword 25 parts, packed PBR textures; rigid grip center anchored to right hand using Child Of. TwoHandGrip on TITAN_RIG enables actual left IK + wrist rotation to right-hand child CTRL_Grip_L. Separate pose blends contain pose-specific sword inverse. Right-hand palm anchor is native weapon_r joint, not measured physical finger contact. Left-hand target is +0.28 m along sword handle. The left infinity gauntlet remains; confirm costume continuity against source before integrating.

## Outputs and reproduction
- TITAN_rigged.blend (f0 default pose); pose_T.blend, pose_f0.blend, pose_f60.blend, pose_blink.blend, pose_f248.blend, pose_f1000.blend.
- renders/T.png, f0.png, f60.png, blink.png, f248.png, f1000.png, plus detail/side PNG for f60/f248/f1000. All 960×540 EEVEE Next, 16 spp.
- compare/f0.png, f60.png, f248.png, f1000.png: left 4K source downsampled, right native render, 1920×540. Source PTS respectively 0, 2.000000, 8.266687, 33.333312 s. Source frames are only local comparison images; not part of any rendered scene. These are matching frame labels and approximate poses, NOT original-camera matched or shot composited. T is standalone studio QA.
- src/reproduce.sh (from this workspace: bash src/reproduce.sh); src/rig.py, src/qa_face.py, src/qa_follow.py, src/edge_audit.py; build.log, qa.json, face.json, follow.json, edge.log. v1/v2/v3 retain evidence from earlier local iterations.

## Measured
All QA units in meters under 3.6 m adopted character height. This is a workspace convention, not measured source height. Rendered images inspected visually: bare head, actual layered armor, front sword face, visible lip opening and eyelid closure; f0 smirk subtle, f248 forward bend approximately posed; f1000 both hands overhead but not full leap. No source match claim.

- Reopen: 127 bones, 30 packed images, 0 unpacked file images; helmet hidden = True.
- Face deformation (same pose, weighted-vertex centroids, NOT literal visible mouth aperture): lip anchor gap 34.3 → 56.5 mm at JawOpen=.62; eyelid anchor gaps L/R 10.3/10.2 → 3.5/3.8 mm at Blink=1. Smirk=.75 moves 270 vertices >1 mm, max 5.1 mm.
- Two-hand re-opened test: base left grip error 0.0006 mm, after right wrist +0.12 rad 0.0013 mm; disable 32.56 mm, re-enable 0.0013 mm. This verifies dependency, not collision/contact.
- Two leg IK joint target residuals and mesh edge strain in qa.json (evaluated mesh edge length / neutral evaluated pose length; excludes <2mm edges; not a triangle collision test).

|pose|body p99 stretch|body edges >2×|face edges >2×|gauntlet edges >2×|max foot IK residual (mm)|
|---|---:|---:|---:|---:|---:|
|T|1.345|49|0|0|0.000|
|f0|1.495|66|0|0|0.003|
|f60|1.495|66|0|0|0.003|
|blink|1.495|66|6|0|0.003|
|f248|1.571|82|0|0|0.047|
|f1000|2.056|249|0|105|0.023|

## Acceptance / remaining failures
**Not accepted for production.** f60/f248 shoulder and underarm still show excessive deformation, especially at raised arms; no-zero-tear claim. In f1000, 249 body edges >2× and 111 with absolute growth >5 cm, plus 105 gauntlet edges >2×. Some stretch is skin/cloth, not all is literal tear, but visual distortion in raised armpit/upper armor is evident. V1→final f1000 p99 2.467→2.056, count 320→249, while opening f0 p99 worsened (1.292→1.495). Therefore final is a test candidate, not a uniform improvement. v3 was better on opening and f248 metrics; v4 stronger forward posture and slightly better overhead metrics. No collision-free proof, no actual foot-floor contact proof, no exact camera/silhouette alignment. Static render QA only, no full animation.

Next: isolate rigid upper gold shell and breastplate from soft cloth (by geometry/UV/material mask, not just global weight smoothing), bind shell to independent shoulder accessory controls and define clavicle/upper-arm lift relationship. Fix gauntlet finger armor and validate true physical grasp using mesh collision checks. Start with f60 and f248 shoulder/armpit/abdomen closeup and f1000 stress pose, reject if visible cracks or severe local elongation. Refit f0 smirk/camera and source armor silhouette before integration. No automatic insertion into Lor master.

## Receipt

- TITAN_rigged.blend: 48954415 bytes, SHA256 19d14b83aebe088ce93c3451281f225fbc7f2a3d1c7fd3059ffae512d2fb267e
- src/rig.py: 21029 bytes, SHA256 b0018fc333206d2c5cb6e78278d6072478a0c885d6946b24626456f7995463a1
- qa.json: 5123 bytes, SHA256 cc8ecf4809a42dc3878deff074109c7fce905f5a533b2b5fa8fb01edb304ca9b
- face.json: 2029 bytes, SHA256 9377572b91c1bf14ccf4d0346831174a12f50da1481d7a191e6fe11ff73ffc55
- follow.json: 1303 bytes, SHA256 5d2878fed07a5a9961e6357780235ccb84eda41dbbb8e33973cea0f683fefe82
- ATTRIBUTION.md: 1287 bytes, SHA256 4abec366ea6b6158f4623d14d03fbce5fc69d01b6ebe754c0f164d83f3285736
