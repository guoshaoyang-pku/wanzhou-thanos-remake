# Blender temporal inputs for the DLSS comparison

The experiment exports production EEVEE camera frames before the compositor and display transform. Its output tree on 5090dv22 is `/data/r10render/look4/dlss-experiment/inputs1024/<shot>/`. Store the original floating-point data and EXRs on the farm. The smaller validation files in this directory can be examined on the Mac.

| Shot | Frames at 30 fps | Input | Native reference | History resets |
| --- | --- | --- | --- | --- |
| A3, silver hair and camera move | 35–50 | 1280 × 720 | 3840 × 2160 | 35 |
| A3-quality, same camera | 35–42 | 2560 × 1440 | Same A3 frames | 35 |
| A3-dlaa, native-resolution temporal AA | 35–42 | 3840 × 2160 | Same A3 frames | 35 |
| A3-64-dlaa, 64 EEVEE samples plus DLAA | 35–42 | 3840 × 2160 | Same A3 frames | 35 |
| CLASH, accelerating weapon movement | 598–613 | 1280 × 720 | 3840 × 2160 | 598 |
| SEG2-dust, character landing in dust | 742–753 | 1280 × 720 | 3840 × 2160 | 742 and 743 |

## Formats

Each `in_sequence/NNNN/` directory contains headerless, little-endian float32 arrays. The first row is the top row. `color.f32` is RGBA scene-linear radiance from the native Combined pass with DLSS exposure 1. `depth.f32` is R forward projection depth, near = 0 and far = 1. For forward camera depth Z, the conversion is `(far - near * far / Z) / (far - near)`. The Blender sky sentinel maps to 1. `motion.f32` is RG motion in input pixels, pointing from current to previous frame, +x to the right and +y down. It uses the native EEVEE Vector pass (X, -Y), including camera, mesh deformation and rigid motion. Transparent volumes have no separately tracked velocity field.

`frames.tsv` contains frame index, horizontal and vertical sample offset in pixels, and a 0/1 reset flag. The SR and single-sample DLAA inputs use one EEVEE render sample. A3-64-dlaa adds the same measured camera shift to native-resolution EEVEE renders with 64 internal shading and antialiasing samples. An external Halton (2,3) offset changes the actual lens shift of the rendered camera, keeping the authored animated lens shift. The per-frame sample is in top-left coordinates. A positive offset moves projected geometry by the opposite amount. The exporter measures this with the actual lens projection and checks that it agrees within 0.003 input pixels. Motion excludes differences in the per-frame sampling pattern.

Each `info.json` records dimensions, actual jitter, camera, near and far clips, world and projection matrices, TAA samples and shadow parameters. Native references use unjittered 3840 × 2160 radiance, 64 samples, matching camera time and scene. Every accepted sequence uses the production 1024 MiB shadow pool and at least four shadow rays. CLASH uses the same 0.85 virtual-shadow resolution scale as production. Three native CLASH probes (595, 600, 607) and two SEG4 probes (1985, 2000) completed at this setting without a shadow page overflow. The original 512 MiB experiment overflowed and was excluded from the final reference. Compositing, animated grade, resolution-scaled blur radii and final view transform are applied afterward with the production scene graph to all variants.

## Independent checks

`verify_vectors.py` evaluates animated mesh vertices at the previous, current and next frame. It projects them through the evaluated cameras and checks depth and native vector direction against the visible surface. `verify_warp.py` compares the previous-image sample at the predicted position with the same-pixel and reversed-motion controls over moving textured areas. Disocclusion and motion of transparent surfaces can contribute to all three errors.

`verify_jitter.py` uses paired single-sample renders at f42, with identical camera time and an independent unjittered control. On 21 textured regions the measured feature translation was (+0.375, -0.300) input pixels. Camera projection predicted (+0.437, -0.389). The 0.109-pixel difference includes the error of registering two independently rasterized single-sample images.


At f38, holding the raster and camera fixed, changing from one EEVEE sample to 64 changed mean linear luminance by 0.00009. Enabling the auxiliary depth and motion passes at 64 samples produced an exactly identical Combined image. The 720p and 4K 64-sample means differed by 0.00263 in linear luminance. The fully recomposited native f38 reference also matched the approved native film still to within one 8-bit code value.

The measured median endpoint error for visible moving mesh points was 0.032–0.033 input pixels at A3 f35/36, 0.047/0.160 at CLASH f606/607, and 0.119/0.133 at SEG2 f744/748. SEG2's 10 adjacent pairs after the cut had mean photometric warp error 0.02671, compared with 0.04320 for zero motion and 0.04735 for reversed motion. The first frame on each side of the cut is flagged to reset history.
