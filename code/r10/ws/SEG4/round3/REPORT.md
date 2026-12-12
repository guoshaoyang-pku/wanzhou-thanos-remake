# SEG4 round 3 (f1883–f2491, 609 frames) · weapons / C04 / C11 rework

**Result:** weapon-related BVH crossings dropped from 173 frames (round 2) to **0 / 609**, and body-body crossings are 0. All five contact frames now touch for real with zero overlap: the two sword-on-sword clashes are 1.6 mm and 0.0002 mm apart, and the three shield-on-Thanos contacts are 0.07–0.96 mm. Cuts are exact (0 mismatched frames). Occupancy passes ±20 % on **14 / 18** anchors (round 2: 11 / 17) and camera speed passes ±50 % on **11 / 15** shots (round 2: 8 / 15). This is still a blocking build, not a final cut. §5 lists what still fails.

## 0. Deliverables (all in `round3/`)
- `SEG4-r3.blend`: input is `../round2/SEG4-r2.blend`, opened read-only. The Thanos sword went through `r10/src/sword_bronze.py` (6 materials: blade steel, hilt gold).
- `SEG4-r3-960x540.mp4`: 960×540, 30 fps, 609 frames (read back with ffprobe), EEVEE 12 spp via `r10/src/render_seq.py`. Frames are in `frames/f_1883…f_2491.png`.
- `compare/step15_p01–p04.jpg`: one frame every 15, plus the last frame. Source on top, ours below.
- `compare/key_C00…C14.jpg`: key frames for each shot on a 10 % grid.
- `geometry_qa.json` + `qa_summary.txt`: full-frame BVH. `occupancy.json` + `masks/`. `motion.json`. `anim_log*.json`: per-frame resolver decisions and contact searches.
- Scripts in `src/`:
  - `r3lib.py`: posing plus BVH, using the same criteria as qa4.
  - `chore.py`: stance and foot helpers.
  - `anim_r3.py`: per-shot choreography, per-frame collision resolver, contact solver and FX follow-up.
  - `cam4_r3.py` + `framelib.py`: framing solver, with a two-subject `pair` search added.
  - `masks4_r3.py`, `qa4.py`, `qa_summary.py`, `motion_r2.py`/`motion4.py`, `compare.py`, `sheet.py`, `gridsrc.py`, `stills.py`.
  - `tbase.json`: the Thanos base pose, read from SHIELD-r4 f1154.

## 1. Commands
```
bash src/rebuild.sh     # the actual sequence: anim_r3 full pass + incremental --only/--frames patches -> cam4_r3 -> sword_bronze -> masks -> qa4 -> render_seq 960x540 12spp -> ffmpeg -> motion -> compare
```
- `anim_r3.py -- --only C09 [--frames a-b] --out X.blend` re-keys only that shot or frame range.
- `--test f1,f2` renders debug stills from side cameras.

The full animation pass takes about 45 min, most of it C11, which does a contact search on every frame. The other steps take a few minutes each. Blender ran only in `-b` mode. I saw no exit crash this round, and no Blender process of mine is left running.

## 2. Method (what changed and why)
- **Every frame is keyed** in the reworked shots (C02, C04, C08, C09, C11, C12, C13, C14). With sparse keys, the interpolation between knots puts crossings back.
- **Thanos's sword is double-bladed.** It is held at the middle and each blade is about 1.3 m (world scale 0.777). In the previous rounds the "back" blade lay along the forearm and went into the body. Now the hand path and blade axis are knotted in Thanos's local frame. When a frame's BVH is not clean, the resolver tries, in order:
  1. turning the staff toward perpendicular to the forearm,
  2. rotating it about the forearm by ±20–90°,
  3. pushing it outward 0.15–0.3 m.

  The order is temporally coherent (the previous frame's choice is tried first). It stops at the first candidate that is clean on qa4's own criteria. Sword-on-shield and sword-on-other-body checks are added to the same test.
- **Lindverne's greatsword:** if a frame crosses, the blade direction is blended toward the radial direction (chest → hand) and the hand is pushed outward. In C08 the overlap with the background Thanos is also checked.
- **Clash contact (C09 2244 / 2261):** after Thanos's strike pose is clean, take the common normal of the two blade axes. Lindverne's grip slides along it (her block meets the strike) and a 22-step bisection finds the critical point where the qa4 BVH overlap is just zero. A 4–7 frame hit-stop follows, and her root slides back 0.10 m and 0.08 m (pushed back by the impact).
- **Shield contact (C11 2332–2402):** Dracaene's root slides along the charge axis and bisection finds the zero-overlap touch against Thanos's body, on every frame. Thanos is pushed back 0.33 m during the slow-motion stretch, then both are launched together at 2394–2398.
- **Thanos stance:** the tbase pelvis is offset from the root by (0.584, −0.584, 1.83). All stances are now set by pelvis position. Feet are flattened and the ankle IK sits at z = 0.265, so the soles land at about 1 cm.

## 3. Weapon crossings, frames per shot (qa4, all 609 frames)
|Shot|Frames|Round 2 non-zero|Round 3 non-zero|
|---|---:|---|---:|
|C00–C07, BLACK|299|0|0|
|C08|72|L own blade 39|**0**|
|C09|38|L own blade 2|**0**|
|C10|33|0|0|
|C11|101|D own shield 73, T sword × D shield 64, T body × shield 6|**0**|
|C12|45|T own blade 40|**0**|
|C13|12|T own blade 7|**0**|
|C14|32|T own blade 11|**0**|
|**Total**|609|**173**|**0** (body-body 0)|

Contact distances (qa4 upper bound: two-way vertex-to-triangle distance; BVH overlap 0 at the same time):

|Frame|Pair|Round 2|Round 3|
|---|---|---:|---:|
|2244|T sword ↔ L greatsword|2.20 m|**1.6 mm**|
|2261|T sword ↔ L greatsword|2.21 m|**0.0002 mm**|
|2332|T body ↔ D shield|8.9 mm (with crossing)|**0.23 mm**|
|2342|T body ↔ D shield|14.5 mm (with crossing)|**0.96 mm**|
|2375|T body ↔ D shield|7.0 mm (with crossing)|**0.07 mm**|

## 4. Re-measured occupancy and speed
Occupancy (masks rendered in Workbench with the subject alone; source boxes from `occupancy_spec.json`; one anchor added: C14_2465T):

|Anchor|Source box|Round 3 box|Width err|Height err|±20%|
|---|---|---|---:|---:|---|
|C00_1883|.55,0,1,.88|.58,0,.97,.95|13%|8%|PASS|
|C00_1910|.42,0,.68,1|.40,0,.70,1|18%|0%|PASS|
|C02_1932|.60,.40,.72,.90|.60,.40,.72,.91|2%|2%|**PASS** (round 2: 72%)|
|C04_2022 ring|.25,0,.75,.70|.19,0,.69,.70|0%|0%|PASS|
|C04_2022T Thanos|.40,.42,.62,1|.37,.42,.55,1|15%|0%|**PASS** (round 2: 25%)|
|C05_2080|full frame|0,0,.91,1|9%|0%|PASS|
|C06_2110 eye spacing|.14|.14|0%|—|PASS|
|C07_2134|0,.10,.50,1|.02,.01,.45,1|12%|10%|PASS|
|C08_2165|.48,.35,.70,.85|.49,.34,.70,.86|4%|3%|**PASS** (round 2: 40%)|
|C08_2210|.40,0,.80,1|.39,0,.81,1|5%|0%|PASS|
|C09_2236|.20,.10,.50,1|.18,.12,.51,1|9%|2%|PASS|
|C09_2252|.20,.40,.40,1|.19,.40,.40,1|5%|1%|PASS|
|C10_2285|.30,0,.52,.92|.29,0,.48,.97|17%|6%|PASS|
|C11_2345 Thanos|.45,.10,.85,.90|.46,.10,.78,.90|22%|1%|FAIL (round 2: 41%)|
|C11_2345D Dracaene|.10,.30,.50,.75|.36,.25,.55,.46|52%|54%|FAIL (round 2: 59/65%)|
|C12_2425|.35,.45,.75,.80|.30,.48,.80,.77|24%|16%|FAIL (round 2: 92%)|
|C14_2465 Lindverne|.10,0,.50,1|.11,0,.49,1|4%|0%|PASS|
|C14_2465T Thanos|.50,.55,1,.85|.64,.53,1,1|27%|56%|FAIL (new anchor)|

Speed (phase correlation; median, % of frame width per second; 11.7 = 1 px/frame):

|Shot|Source|Round 2|Round 3|±50%|
|---|---:|---:|---:|---|
|C00|11.7|26.2|26.2|FAIL (not changed this round)|
|C01|148|386|386|FAIL (6-frame FX, not changed)|
|C02|11.7|23.4|11.7|**PASS**|
|C03|11.7|11.7|11.7|PASS|
|C04|11.7|17.6|11.7|PASS|
|C05|20.0|11.7|11.7|PASS|
|C06|20.0|11.7|11.7|PASS|
|C07|26.2|16.6|16.6|PASS|
|C08|37.1|74.1|52.4|**PASS**|
|C09|42.3|26.2|26.2|PASS|
|C10|37.1|134.4|83.7|FAIL|
|C11|11.7|11.7|11.7|PASS|
|C12|63.1|16.6|48.3|**PASS**|
|C13|0.0|11.7|0.0|**PASS** (static camera)|
|C14|0.0|0.0|0.0|PASS|

Cuts: active camera per frame matches the shot table on 0-mismatch over all 609 frames. No T/A pose: every reworked frame is a keyed real-bone pose, and the resolver logs show no failed frames.

## 5. Shot changes and remaining gaps (stated as they are)
- **C04:** the camera is low behind Thanos, so we see his back. He holds the sword straight up overhead with both blades vertical. The purple rings are now centred 1.6 m beyond the upper blade tip, in front of him, scaled ×1.9. Ring box and Thanos box both pass.
- **C08:** the spin slash, jump and overhead plunge were rewritten in Lindverne's body frame, so the blade always points away from her body. At 2200–2207 the blade moves from overhead down to the plunge by passing her right side, so it does not cut through Thanos.
- **C09:** Thanos raises the sword (2236–2242), cuts down at 2244, holds the bind, raises again (2254–2258), cuts again at 2261, and holds the bind. Lindverne blocks with her blade forward and up. Both contacts are real.
- **C11:**
  - The charge now comes in along the camera-left-to-near diagonal (1, 0.85). Dracaene is to Thanos's left and is no longer hidden behind him.
  - Thanos stands in a deep lunge facing her. His sword is held high on his right, and its blades never pass the shield.
  - Dracaene's box is still only about half the source width and height. In the source, her legs are very large in the foreground because of perspective. With her body about 1.25 m long and her shield touching Thanos, a single camera cannot also hold Thanos at 0.8 of frame height. `tmp/c11search.py` scanned lens 16–32, az −60° to 40° and el 0–12°: her width stays around 0.19. Getting the source look needs a re-blocked camera, for example a close wide-angle shot near her feet. I recommend Lor decide whether to give up matching both at once.
  - During the run (2302–2326), Thanos is larger in frame than in the source, where he is a tiny figure in the distance.
- **C12–C14:**
  - Thanos tumbles through 400° and lands. His right arm is overhead with the staff across the front of his head; from 2433 it moves to his side with the staff along his body.
  - During the landing bounce (2428–2437) his body is lifted 0.3–0.85 m by the sword. These are rolling bounce frames and do not exactly match the source, which is a blurred roll.
  - Prone from 2440, with his left palm on the ground and a slow push-up. C13 is a static camera.
  - In C14, Thanos lies behind and to the right of Lindverne. His box is still too tall (56 %) because the near part reaches the bottom edge. Lindverne lifts her greatsword to charge the light.
- **C10:** not re-animated (round 1 action). When she turns at 2288 the shield blocks her body from the camera, which hurts both the shot and the speed (83.7 vs 37.1). I tried three sets of azimuths; this one is the least bad. Fixing it properly needs a reworked hold of the shield in C10.
- Not touched this round: C00/C01 speed (C00 26 vs 11.7), environment, FX look, lip sync.
- Not in a final review: 64 spp definitive render (the preview is 12 spp, per the brief); a frame-by-frame visual sign-off of all 609 frames (I checked the sheets and the key shots); foot sliding (in C11 Thanos's feet slide back with the push, which is the intended physical recoil).
- QA was run on the blend before the last C04/C10/C11 camera re-solves. Those re-solves only change cameras, so geometry is unaffected.

## 6. Hashes
- SEG4-r3.blend SHA256 4c6996ef465376b8dc87eab27dc1c2f05ad1ef3b79fba769aa0238937401101b
- SEG4-r3-960x540.mp4 SHA256 22c70c12affa8d9c4a95cb8dac60305d17035b2b2e11ec5cfa0a519951bef528
