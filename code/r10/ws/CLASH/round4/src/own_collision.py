import bpy,math,json,collections
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
s=bpy.context.scene;O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP']
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
def tags(o,ids):
 m=o.data;g={v.index:v.name for v in o.vertex_groups};c=collections.Counter()
 for i in ids:
  for w in m.vertices[i].groups:
   if w.weight>.25:c[g[w.group]]+=w.weight
 return c.most_common(8)
for f in [603,604,605,607,671,675,687,702,703,704,705,706,707,714,724,729]:
 s.frame_set(f);bpy.context.view_layer.update()
 print('FRAME',f,'root',list(O['TITAN_ROOT'].location),'sword',list(w.matrix_world.translation))
 for st in [O['Line001_Sable_0'],O['Line003_Sable_0']]:
  sv,stt,bt=geom(st)
  for n,o in O.items():
   if n.startswith('TITAN.') and o.type=='MESH' and not o.hide_render:
    v,t,b=geom(o);p=bt.overlap(b)
    if p:
     inds={k for i,j in p for k in t[j]};sm=[w.matrix_world.inverted()@sv[k] for i,j in p for k in stt[i]]
     print(st.name,n,len(p),'locY',round(min(v.y for v in sm),3),round(max(v.y for v in sm),3),'bone',tags(o,inds))
