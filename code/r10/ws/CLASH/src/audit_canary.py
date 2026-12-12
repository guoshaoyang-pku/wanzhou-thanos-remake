import bpy,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;O=bpy.data.objects
def verts(o):
 q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return q,[q.matrix_world@v.co for v in q.data.vertices]
def tree(o,mat=None):
 q,v=verts(o);q.data.calc_loop_triangles();p=[tuple(t.vertices) for t in q.data.loop_triangles if mat is None or q.data.polygons[t.polygon_index].material_index==mat];return BVHTree.FromPolygons(v,p,all_triangles=True)
for f in [487,563,588,595,603,606,607,608,609,610,620,650,665,666,671,676,729]:
 s.frame_set(f);bpy.context.view_layer.update();sw=O['PLACEHOLDER sword rig'];wp=O['武器_mesh'];a=tree(wp,0);bl=[O['PLACEHOLDER sword steel '+x] for x in ['positive','negative']]
 hits=sum(len(a.overlap(tree(ob))) for ob in bl)
 b=O['PLACEHOLDER Thanos body root']; hands=[(O['PLACEHOLDER hand '+k].matrix_world.translation-(sw.matrix_world@Vector((0,0,.11*(1 if k=='L' else -1))))).length for k in 'LR']
 torso=O['PLACEHOLDER torso'];u=O['PLACEHOLDER upper L'];e=O['PLACEHOLDER fore L']
 print(f,'bossroot',list(b.location),'sword',list(sw.location),'hand_err_mm',[round(x*1000,2) for x in hands],'weapon_overlap',hits,'arm lengths',round(u.scale.z/.57,3),round(e.scale.z/.57,3))
