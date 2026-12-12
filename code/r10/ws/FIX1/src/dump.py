"""camcheck-style per-frame fingerprint.
Blender -b X.blend --python dump.py -- out.json f0 f1
For every frame: active camera name+matrix+lens; for every scene object: world matrix (1e-4), render visibility;
for armatures also every pose-bone matrix. Stored as per-object list of short hashes (one per frame)."""
import bpy, sys, json, hashlib
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; f0, f1 = int(a[1]), int(a[2])
s = bpy.context.scene
objs = sorted(s.objects, key=lambda o: o.name)
H = {o.name: [] for o in objs}; H['__camera__'] = []
def r(m): return ','.join('%.4f' % x for row in m for x in row)
for f in range(f0, f1 + 1):
    s.frame_set(f)
    c = s.camera
    H['__camera__'].append(hashlib.md5((c.name + r(c.matrix_world) + '%.4f' % c.data.lens).encode()).hexdigest()[:8])
    for o in objs:
        t = r(o.matrix_world) + str(o.hide_render) + str(o.visible_get())
        if o.type == 'ARMATURE' and o.pose:
            t += ''.join(r(pb.matrix) for pb in o.pose.bones)
        H[o.name].append(hashlib.md5(t.encode()).hexdigest()[:8])
json.dump({'file': bpy.data.filepath, 'f0': f0, 'f1': f1, 'h': H}, open(out, 'w'))
print('DUMP_DONE', len(objs), f1 - f0 + 1)
