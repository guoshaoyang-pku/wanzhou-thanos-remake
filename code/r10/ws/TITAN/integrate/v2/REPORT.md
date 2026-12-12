# R10 TITAN integrate v2 — Lor targeted revisions

## Verdict
Delivered and independently reopened: A1/A4 native EEVEE sequences (209 frames), final OPEN (332 frames), 28 top/bottom local reference comparisons. E1 timing pass. A1 pose and facial animation exactly retained; A4 only changes right arm/cap/root from f264 onward. No environment/camera/light changes. Source files and previous integrate output unchanged.

## Sword and framing
The same positive local Y blade tip is tracked continuously. The double-ended sword also has a negative tip, so the latter is below the grip; no blade deletion, flip or separate floating prop. Right hand Child-Of remains intact. Correct positive screen direction via camera-basis perspective projection and wrist FK, reduce broad-face alignment, place grip in front of shoulder, avoid BVH triangle overlap. Depth search then smooth f287–306 with a constrained screen-space Hermite trajectory.

- All 69 frames f263–331: positive tip above grip, angle 55.00–93.26 degrees from screen horizontal (+up), zero blade/face and blade/right-cap triangle overlap pairs in tested blade meshes.
- f278: projected shoulder width 0.794 frame widths; head bbox [0.4297434389591217, 0.012000024318695068, 0.6102566123008728, 0.46553874015808105]; top margin 6.5px; center u=0.520.
- f331: blade angle 54.998 degrees, grip uv=[0.3592679798603058, 0.4100472331047058], positive tip uv=[0.8115658760070801, -0.7382338047027588] (above frame), nearest blade vertex/right cap surface 8.82mm; no triangle overlap. This near-contact is not proof of mechanical load bearing or full collision-free body.
- All lift frames maximum per-frame palm minimum distance 0.070mm; not a full penetration test.
- Grip max image step 37.92 → 26.03px/frame, p95 20.50 → 16.30. Remaining fastest motion is early lift; not a motion-capture match.

## Materials
Skin only: original texture retained, multiplier (.82,.40,.43), Hue/Saturation .76, metallic 0, specular .36, SSS .13, scale .026, radius (1,.38,.24). Eye/teeth unmodified. Bronze roughness floor .68 vs .49, specular .27, anisotropic .44, subtle UV directional micro-bump. No light or environment edits.

Actual rendered RGB8 median patches (960x540, xyxy exclusive; manually chosen interior face patches, not a segmented skin ground truth; lighting-dependent):
- f248 (395, 143, 425, 173): [114.5, 94.0, 140.0] → [134.0, 110.0, 125.0]
- f248 (395, 210, 420, 230): [34.0, 28.0, 51.0] → [47.0, 39.0, 50.5]
- f278 (480, 30, 525, 64): [109.0, 110.0, 138.0]
- f278 (490, 115, 512, 142): [74.0, 70.0, 92.0]
- f331 (595, 38, 640, 74): [91.0, 94.0, 121.0]
- f331 (597, 115, 623, 143): [64.0, 64.0, 85.5]

The f248 forehead is substantially less blue and closer to gray-purple, but highlights remain brighter than the requested approximate source reference; A4 late cool lighting still yields a blue cast. Exact source skin RGB is not claimed, especially across changed camera orientations. Lighting/atmosphere belongs to LOOK.

## Frozen contract / timing
- A1: 106 frames; max camera/light/face/unmodified pose/root deltas 0.0/0.0/0.0/0.0/0.0.
- A4: 103 frames; max camera/light/face/unmodified pose/root deltas 0.0/0.0/0.0/0.0/0.0.
- verify_timing.py unchanged: cuts=[106, 154, 229]; E1_pass=True; extra cuts=[]; A1_locked_frac=1.0.
- A4 dx first10=0, dx total=48, MAD median=7.45. A4 global phase correlation still differs from reference due to changed foreground; camera unchanged.
- 960x540 30/1 fps 332 frames 11.066667s. No source audio. A2/A3 from LOOK-v3 f106–228.

## Reproduction
1. Blender -b --factory-startup --python-exit-code 1 --python src/revise.py -- A1 (and A4).
2. Copy A4_titan.blend to qa/A4_before_smooth.blend; run src/verify.py; copy qa/reopen.json to qa/reopen_before_smooth.json; run src/smooth_grip.py and copy A4_smooth_candidate.blend to A4_titan.blend; rerun src/verify.py.
3. bash src/render_and_join.sh (960x540 EEVEE 12 samples, unchanged Lor verify_timing.py, local-only compare).
No Codex, upload, purchase, master changes. Same upstream attribution/rights caveat as prior REPORT.

## Receipts
- renders/A1: 106 native PNG; first=318501c4cb7327a8427e3513e7f032614da901a1b679b4828efbd72857eb82a0, last=7a2194d6ae523a18f414902adc5822fe601d6f6bc7c193dba342133390864928
- renders/A4: 103 native PNG; first=be981f483c80fa31314ce353d25af5617c6b98058f614b748f60fdde6008768e, last=2bfbedfeb399d56a18f746e93f357bf29cd63e44718d429b32e75783455b845f
- compare/step12_001…028.png: 28 files, f0,12,…324; top original bottom v2; no reference pixels in render scenes.
- A1_titan.blend: 48260093 bytes; SHA256 1abad10253b606ed54d5cf5396dec4847d9af8971d850ede656dfd28f0aca716
- A4_titan.blend: 48338193 bytes; SHA256 6ffe04f45ae4a110a6b6bf41f99e7c07b986a15b1a955d24ea0cca7bde884ab6
- OPEN-0-11s.mp4: 5259341 bytes; SHA256 9801ca1899712e2c952b6fa1086d8799ba3badb3a123d7d7c1b6db8dcdb4d8d9
- revise.py: 14712 bytes; SHA256 756f8c3f1798e5daef99f2647b0ac8c3153a633d07d6989ad5794c083feee2a3
- smooth_grip.py: 3325 bytes; SHA256 64fa6e2b920aa8094f3957e6393c1320427741f89df773d86038c220824839f7
- verify.py: 5257 bytes; SHA256 ec6d1df981fca0e82918f45f7b7e6ce5de2b474878ff8813b518d38174807cb9
- render_and_join.sh: 2123 bytes; SHA256 460bf776e0419c4967986180e4a5c1e1395184b6deed32b19388ef6cc15df7d7
- reopen.json: 120077 bytes; SHA256 c8dd082d63dcafa968a6e7b50487e6675baa8fa4eed691c6b5650e1c4d4033fe
- timing.json: 316 bytes; SHA256 ed5d23475dcb5bcca4fbd98595b66315a39e1c9717d8f8e4bbeabfeff754f16a
- skin_pixels.json: 973 bytes; SHA256 eac405fadf0bf66fb072d80f5bac4d373e9c6a917143d24741938ec0229278e6

## Second priority: f1000 v2 local repair
Isolated f1000-repair/f1000_candidate.blend, see f1000-repair/REPORT.md. Reopened selected grip vertex max signed negative proxy 10.81→2.44mm; shell/body pairs 4006→3150, rigid shells >2x edge count 0. Visible shoulder seam remains a fail. Opening unchanged.
Report SHA256 8c138d3c364b673fbc0591a1ca0195f4accb5e6103758fa1a4f7627cce83e0cc
