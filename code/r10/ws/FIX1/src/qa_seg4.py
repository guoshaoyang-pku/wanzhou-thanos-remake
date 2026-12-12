"""Per-frame BVH overlap: Thanos sword parts vs Thanos body meshes. Blender -b X.blend --python qa_seg4.py -- f0 f1 out.json"""
import bpy, sys, json
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; f0, f1, out = int(a[0]), int(a[1]), a[2]
s = bpy.context.scene; O = bpy.data.objects
sw = O['TITAN_SWORD_GRIP']
parts = [o for o in sw.children_recursive if o.type == 'MESH' and not o.name.startswith('FX4')]
blades = [o for o in parts if 'Sable' in o.name or 'Cobertor' in o.name]
handle = [o for o in parts if o not in blades]
body = [o for o in s.objects if o.type == 'MESH' and o.name.startswith('TITAN.') and o.name != 'TITAN.helmet']
def tree(obs):
    v = []; t = []; dg = bpy.context.evaluated_depsgraph_get()
    for o in obs:
        if o.hide_render: continue
        e = o.evaluated_get(dg); m = e.data; m.calc_loop_triangles(); off = len(v)
        v.extend(e.matrix_world @ p.co for p in m.vertices); t.extend(tuple(off + i for i in q.vertices) for q in m.loop_triangles)
    return BVHTree.FromPolygons(v, t, all_triangles=True) if t else None
res = {}
for f in range(f0, f1 + 1):
    s.frame_set(f)
    tb_ = tree(body); bl = tree(blades); hd = tree(handle)
    res[f] = dict(blade_body=len(bl.overlap(tb_)) if bl and tb_ else 0, handle_body=len(hd.overlap(tb_)) if hd and tb_ else 0)
    per = {}
    for o in body:
        t1 = tree([o])
        if t1 and bl:
            n = len(bl.overlap(t1))
            if n: per[o.name] = n
    res[f]['blade_parts'] = per
json.dump(res, open(out, 'w'))
print('QA', json.dumps(res))
