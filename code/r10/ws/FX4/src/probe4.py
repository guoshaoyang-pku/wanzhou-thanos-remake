import bpy, json, sys
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c
s = bpy.context.scene; O = bpy.data.objects
FR = [int(x) for x in sys.argv[sys.argv.index('--') + 1].split(',')]
def uv(p):
    c = w2c(s, s.camera, V(p)); return [round(c.x, 2), round(1 - c.y, 2), round(c.z, 1)]
def wv(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    vs = [o.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear(); return vs
def ends(vs):
    c = sum(vs, V()) / len(vs); a = max(vs, key=lambda p: (p - c).length); b = max(vs, key=lambda p: (p - a).length)
    return c, a, b
R = lambda p: [round(x, 2) for x in p]
for f in FR:
    s.frame_set(f); d = {'cam': s.camera.name, 'camloc': R(s.camera.matrix_world.translation), 'lens': round(s.camera.data.lens, 1)}
    for tag, names in (('Tsw', ['Line001_Sable_0', 'Line003_Sable_0']), ('Lsw', ['武器_mesh.002']), ('Dsh', ['武器_mesh']), ('Tb', ['TITAN.body']), ('L', ['林德薇恩_mesh']), ('D', ['德蕾琪娜_mesh']), ('E', ['艾尔妲_mesh'])):
        vs = []
        for n in names:
            o = O.get(n)
            if o and not o.hide_render: vs += wv(o)
        if not vs: continue
        c, a, b = ends(vs)
        d[tag] = {'c': R(c), 'cuv': uv(c), 'a': R(a), 'auv': uv(a), 'b': R(b), 'buv': uv(b), 'zmin': round(min(p.z for p in vs), 2)}
    print('P4', f, json.dumps(d, ensure_ascii=False))
