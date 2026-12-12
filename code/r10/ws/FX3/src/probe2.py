import bpy
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c
s = bpy.context.scene; O = bpy.data.objects
dg = bpy.context.evaluated_depsgraph_get()
def wverts(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); vs = [o.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear(); return vs
def uv(p):
    c = w2c(s, s.camera, V(p)); return (round(c.x, 3), round(1 - c.y, 3), round(c.z, 2))
print('ARMS', [o.name for o in O if o.type == 'ARMATURE'])
tr = O.get('TITAN_RIG'); print('TRIG bones', [b.name for b in tr.pose.bones][:60] if tr else None)
for f in [1393, 1400, 1407, 1464, 1573, 1575, 1842, 1846, 1850]:
    s.frame_set(f)
    tb = [o for o in O if o.name.startswith('TITAN.body')]
    if tb:
        vs = wverts(tb[0]); zs = [v.z for v in vs]; c = sum(vs, V()) / len(vs)
        print('TBODY', f, tb[0].name, 'zmin', round(min(zs), 2), 'zmax', round(max(zs), 2), 'c', [round(x, 2) for x in c], uv(c))
    sw = [o for o in O if o.type == 'MESH' and o.parent and 'SWORD' in (o.parent.name.upper())] or [O.get('TITAN_SWORD_GRIP')]
    E = O['SEG3_Eprop_SB_ELDREDA_PROP']; tip = E.matrix_world @ V((.8239856, 0, 0))
    ev = wverts(O['SEG3_Eprop_武器_mesh.001'])
    print('ETIP', f, [round(x, 2) for x in tip], uv(tip), 'Eprop extent', [round(x, 2) for x in (max(ev, key=lambda p: (p - E.matrix_world.translation).length))])
print('SWORDOBJ', [(o.name, o.type, o.parent.name if o.parent else None) for o in O if 'sword' in o.name.lower() or 'Sword' in o.name][:20])
M = O['SEG3 giant star spear']; me = M.data
used = set(i for p in me.polygons for i in p.vertices)
vs = [me.vertices[i].co for i in used]
print('MAGIC used', len(used), 'x', min(v.x for v in vs), max(v.x for v in vs), 'y', min(v.y for v in vs), max(v.y for v in vs), 'z', min(v.z for v in vs), max(v.z for v in vs))
import collections
hist = collections.Counter(round(v.z, 1) for v in vs)
for z in sorted(hist):
    sl = [v for v in vs if round(v.z, 1) == z]
    print('  z', z, hist[z], 'xr', round(min(v.x for v in sl), 3), round(max(v.x for v in sl), 3), 'yr', round(min(v.y for v in sl), 3), round(max(v.y for v in sl), 3))
print('MAGIC uv layers', [l.name for l in me.uv_layers])
