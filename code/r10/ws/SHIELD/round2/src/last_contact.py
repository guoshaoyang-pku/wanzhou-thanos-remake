import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
t=bpy.data.objects['TITAN_REPLACE_torso'];b=bpy.data.objects['TITAN_REPLACE_blade'];o=bpy.data.objects['TITAN_REPLACE_opposite_blade']
def tree(obj):
 e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices];m.calc_loop_triangles();fs=[tuple(v.vertices) for v in m.loop_triangles];e.to_mesh_clear();return BVHTree.FromPolygons(vs,fs,all_triangles=True)
f=1232;s.frame_set(f);bpy.context.view_layer.update();p=t.location.copy();bb=tree(b);ob=tree(o)
best=None
for d in [.025,.05,.075,.10,.15,.20,.25,.30]:
 for v in [(0,1,0),(1,0,0),(-1,0,0),(0,0,-1),(0,-1,0),(0,0,1)]:
  t.location=p+Vector(v)*d;t.keyframe_insert('location',frame=f);s.frame_set(f);bpy.context.view_layer.update();x=tree(t);c=len(x.overlap(bb))+len(x.overlap(ob))
  if best is None or c<best[0]:best=(c,d,v)
  if c==0:break
 if best[0]==0:break
c,d,v=best;t.location=p+Vector(v)*d;t.keyframe_insert('location',frame=f);s.frame_set(f);bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f');bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r2.blend'))
(O/'last_contact.json').write_text(json.dumps({'frame':f,'residual_triangle_pairs':c,'torso_offset_m':list(Vector(v)*d)},indent=2));print('CONTACT_FIX',best)
