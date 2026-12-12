# Blender -b X.blend --disable-autoexec -P dump_invariants.py -- out.json
# Per frame: active camera name, camera world matrix + lens, every armature's pose-bone world heads, character/weapon object matrices.
import bpy, sys, json, hashlib
out = sys.argv[sys.argv.index('--') + 1]
s = bpy.context.scene; O = bpy.data.objects
arms = sorted(o.name for o in O if o.type == 'ARMATURE')
objs = sorted(o.name for o in O if o.name.startswith(('SEG3_', 'TITAN_ROOT', 'TITAN_SWORD_GRIP', 'SB_DRACAENE', '德蕾琪娜', '武器')) or o.type == 'CAMERA')
res = {}
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f); c = s.camera
    d = {'cam': c.name, 'cam_m': [round(x, 5) for r in c.matrix_world for x in r], 'lens': round(c.data.lens, 4)}
    h = hashlib.sha1()
    for n in arms:
        a = O[n]
        for pb in a.pose.bones:
            p = a.matrix_world @ pb.head; h.update(('%s%.4f%.4f%.4f' % (pb.name, *p)).encode())
    for n in objs:
        h.update(('%s' % [round(x, 4) for r in O[n].matrix_world for x in r]).encode())
    d['pose_sha'] = h.hexdigest(); res[f] = d
json.dump({'arms': arms, 'objs': objs, 'frames': res}, open(out, 'w'))
print('DUMP_DONE', len(res))
