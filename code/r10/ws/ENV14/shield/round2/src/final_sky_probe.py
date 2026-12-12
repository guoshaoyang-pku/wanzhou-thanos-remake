import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene; w=Path(sys.argv[sys.argv.index('--')+1]); W,H=160,90
for f in (994,1006,1052,1160,1360):
 s.frame_set(f);bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();c=s.camera
 vs=[];fs=[];names=[];count=[]
 for o in s.objects:
  if o.type!='MESH' or o.hide_render or any(c.hide_render for c in o.users_collection):continue
  mats=[m for m in o.data.materials if m and m.use_nodes]
  if mats and all(any(n.type=='OUTPUT_MATERIAL' and n.inputs['Volume'].is_linked and not n.inputs['Surface'].is_linked for n in m.node_tree.nodes) for m in mats):continue
  e=o.evaluated_get(deps);me=e.to_mesh()
  if not me:continue
  start=len(vs);vs.extend(e.matrix_world@v.co for v in me.vertices)
  fs.extend(tuple(start+i for i in p.vertices) for p in me.polygons);names.extend([o.name]*len(me.polygons));e.to_mesh_clear()
 tree=BVHTree.FromPolygons(vs,fs,all_triangles=False)
 frame=c.data.view_frame(scene=s);xs=[p.x for p in frame];ys=[p.y for p in frame];z=frame[0].z;origin=c.matrix_world.translation;rot=c.matrix_world.to_3x3()
 rows=[]
 for iy in range(H):
  row=[]
  for ix in range(W):
   u=(ix+.5)/W;v=1-(iy+.5)/H
   d=(rot@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),z))).normalized()
   l,n,i,di=tree.ray_cast(origin,d)
   row.append(names[i] if i is not None else '')
  rows.append(row)
 (w/'logs'/f'newmask{f}.json').write_text(json.dumps(rows,ensure_ascii=False))
 print('MASK',f,len(vs),len(fs),flush=True)
