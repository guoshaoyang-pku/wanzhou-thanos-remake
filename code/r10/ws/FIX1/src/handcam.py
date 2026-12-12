"""Close-up QA render of the father's right hand from three sides. Blender -b X.blend --python handcam.py -- outdir f1,f2,..."""
import bpy, sys, os
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; fs = [int(x) for x in a[1].split(',')]
s = bpy.context.scene; O = bpy.data.objects
FR = next(o for o in s.objects if o.type == 'ARMATURE' and o.name.startswith('FATHER_RIG'))
hand = next(p for p in FR.pose.bones if p.name.startswith('hand_r_'))
mid = next(p for p in FR.pose.bones if p.name.startswith('middle_01_r_'))
cd = bpy.data.cameras.new('qa'); cd.lens = 50; cam = O.new('qa cam', cd); s.collection.objects.link(cam); s.camera = cam
for m in list(s.timeline_markers): s.timeline_markers.remove(m)
for o in s.objects:
    if o.name.startswith('snap star'): o.hide_render = True; o.animation_data_clear() if False else None
s.render.resolution_x = 640; s.render.resolution_y = 640; s.eevee.taa_render_samples = 8
os.makedirs(out, exist_ok=True)
for f in fs:
    s.frame_set(f)
    c = (FR.matrix_world @ hand.head).lerp(FR.matrix_world @ mid.head, .6)
    for tag, d in (('front', V((0, -1, 0))), ('side', V((-1, 0, 0))), ('side2', V((1, 0, 0)))):
        cam.location = c + d * .9; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (c - cam.location).to_track_quat('-Z', 'Y')
        s.render.filepath = f'{out}/h{f}_{tag}.png'; bpy.ops.render.render(write_still=True)
