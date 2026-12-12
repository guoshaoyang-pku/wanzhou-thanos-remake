import bpy, json,math,collections
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
s=bpy.context.scene;O=bpy.data.objects;W=Path.cwd();G=json.loads((W/'witness/geometry.json').read_text())
p=O['SB_ELDREDA_PROP'];w=O['武器_mesh'];m=O['艾尔妲_mesh'];a=O['艾尔妲_arm'];driver=O['CLASH/primary_right_grip_driver']
def geom(o,solid=False):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q=e.data;q.calc_loop_triangles()
 vs=[e.matrix_world@v.co for v in q.vertices];ts=[(tuple(t.vertices),t.polygon_index) for t in q.loop_triangles if not solid or q.polygons[t.polygon_index].material_index==0]
 return vs,ts,BVHTree.FromPolygons(vs,[t for t,i in ts],all_triangles=True),q
def uv(pt):
 v=world_to_camera_view(s,s.camera,pt);return [round(v.x,3),round(1-v.y,3),round(v.z,3)]
for f in [487,505,529,541,559,563,569,575,577,578,580,582,585,587,588,595,607]:
 s.frame_set(f);bpy.context.view_layer.update()
 vs,ts,bv,me=geom(w,True);v,t,hb,hm=geom(m)
 g={k:p.matrix_world@V(G['weapon_socket_local'][k]) for k in 'LR'}
 pair=bv.overlap(hb);far=[];M=p.matrix_world.inverted();c=collections.Counter()
 for i,j in pair:
  mid=sum((vs[k] for k in ts[i][0]),V())/3
  if min((mid-x).length for x in g.values())>.10:
   q=hm.polygons[t[j][1]].material_index;name=hm.materials[q].name;c[name]+=1;far.append((M@mid).z)
 ps=vs[G['tip_index']];tail=vs[2267]
 hs=[a.matrix_world@a.pose.bones[k].head for k in ['左腕','右腕','左手首','右手首']]
 print(f,'gripUV',uv(g['R']),'tip',uv(ps),'tail',uv(tail),'griploc',list(g['R']),'body_pair',len(pair),'far',len(far),'rangeZ',([round(min(far),3),round(max(far),3)] if far else []),'mat',c.most_common(8),'arms',[[round(x,3) for x in q] for q in hs],flush=True)

