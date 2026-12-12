import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=bpy.data.objects['TITAN_RIG'];sw=bpy.data.objects['TITAN_SWORD_GRIP'];root=bpy.data.objects['TITAN_ROOT']
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
blade=[o for o in sw.children_recursive if o.type=='MESH' and ('Sable' in o.name or 'Cobertor' in o.name)]
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();vv=[e.matrix_world@v.co for v in m.vertices];m.calc_loop_triangles();tr=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vv,tr,all_triangles=True),vv,tr
for f in [1006,1020,1030,1052,1095,1116,1130,1135,1175,1204,1232,1249,1260,1313,1360,1372]:
 s.frame_set(f);bpy.context.view_layer.update()
 out={}
 for o in blade:
  t,v,tri=tree(o)
  for b in body:
   bt,bv,btri=tree(b);ov=t.overlap(bt)
   if ov:
    local=[sw.matrix_world.inverted()@bv[i] for _,j in ov for i in btri[j]]
    out[o.name+'|'+b.name]=[len(ov),[round(min(p[k] for p in local),3) for k in range(3)],[round(max(p[k] for p in local),3) for k in range(3)]]
 print(f,json.dumps(out),flush=True)
