import bpy
from bpy_extras.object_utils import world_to_camera_view as w2c
s=bpy.context.scene
for f in (1576,1586):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.collections['FX3'].all_objects:
        if o.hide_render or o.type not in ('MESH','CURVE'): continue
        e=o.evaluated_get(dg)
        try: m=e.to_mesh()
        except Exception: continue
        if m is None: continue
        uvs=[w2c(s,s.camera,o.matrix_world@v.co) for v in m.vertices]
        if uvs: print(f,o.name,'u',round(min(p.x for p in uvs),2),round(max(p.x for p in uvs),2),'v',round(1-max(p.y for p in uvs),2),round(1-min(p.y for p in uvs),2), 'scale',[round(x,2) for x in o.matrix_world.to_scale()])
        e.to_mesh_clear()
