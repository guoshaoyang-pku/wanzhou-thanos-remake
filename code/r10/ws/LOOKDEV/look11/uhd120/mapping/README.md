# Look11 scene mapping for 8K120

The frozen source is the 6,884-frame 3840×2160 60 Hz HEVC master with SHA-256 `bc58369e9eea70cded8e60087336069b96b84eab4f12d0392fc34fada99a8650`. The 8K specification evaluates two exposures per mastered frame and ends at output tick 13768, exclusively. The two-second white ending begins at 13528. Its 10-bit limited-range Y′CbCr values are 940, 512 and 512.

## Rendering interface

Deploy `map.json`, `apply.py`, `layers/` and `base/` together. For each `map.runs` entry process `range(run['start'],run['end'])`. A timeline tick `q` maps to original Blender time `(q+run['offset'])/4`. Source time includes the +1 frame offset in the A1 opening and the independent starts in A2–A4. Read `map.scenes[tag].remote` and verify its SHA before opening the scene. Scene-linked files use the production tree layout rooted at `/data/r10render/proj`.

Call `apply(scene,run)` on the freshly opened scene, then restore the run's camera after detaching marker cameras and before rendering. The function applies the sun recipe and signed patch layers and sets the final camera and shadow resolution. Its `guard_frame` is in original 30 Hz source units. A signed outgoing guard protects the source integer's .25, .50 and .75 exposures. It extends target NLA strips up to .75 and preserves continuous curves. Use a freshly loaded source with neutral remapping when switching lighting, layers or guard. A run can be subdivided arbitrarily.

The worker owns frame evaluation and the 8K output. With `frame_map_old=1,frame_map_new=4` the integer animation frame is `q+run['offset']`. With normal 1:1 mapping use the source integer and its subframe explicitly. Set Eevee shadow pool to 1024, minimum ray count to 4 and `scene.eevee.shadow_resolution_scale=run['shadow_scale']`. The value already includes the recorded `factor`. Apply `base/scale_compositor.py:match_framing(scene,7680)` to maintain the authored relative image blur. The original master used 64 temporal samples, RGB 16-bit intermediates and the scene's film, world, compositor and color-management settings. The original PNG writer is included for reference.

## Provenance

`map.json` records the 12 scenes, 25 selected patches, original scripts, assets and approved assembly hashes. `provenance.json` identifies each source exposure by original 60 Hz tick, signed recipe or captured base receipt, and native PNG digest where available. `external-files.json` enumerates linked files by scene and includes observed SHA-256 and packed media counts. The rig and father libraries are the only external dependencies in the frozen scene datastores. Layer asset paths are relative to their individual directories, including the printed dialogue texture.

`python3 -B inputs.py 5369` gives the baseline-equivalent 4K Blender command, signed stage order and application run for any 60 Hz timeline tick. Ordinary images use the original frozen renderer. The approved sword lighting can be reproduced by bypassing sun in the overlay renderer. Its actual 70 native exposures mixed retained integer images with validated half exposures, as recorded in the original signed sword catalog.

`capture_base.py` reads existing remote receipts. `build.py` regenerates the map locally from those receipts and the six installed 4K delivery trees. `verify.py` checks every original anchor and every inherited component against each applied recipe independently. `external_files.py` loads the twelve scenes for a read-only asset inventory. None of these programs renders a frame.
