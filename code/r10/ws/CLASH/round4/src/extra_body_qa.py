import bpy,math,json,statistics
from pathlib import Path
from mathutils.bvhtree import BVHTree
W=Path.cwd();s=bpy.context.scene
O={x.override_library.reference.name:x for x in s.objects if x.override_library};a=O['TITAN_RIG'];r=O['TITAN.body'];l=O['TITAN.left_bare_forearm']
def hand_ids(o,side):
 group={g.index:g.name for g in o.vertex_groups}
 return {v.index for v in o.data.vertices if sum(w.weight for w in v.groups if '_'+side+'_' in group[w.group] and any(group[w.group].startswith(k+'_') for k in ('hand','index','middle','ring','pinky','thumb')) )>.60}
def tree(o,ids):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(t.vertices) for t in m.loop_triangles if all(i in ids for i in t.vertices)]
 return BVHTree.FromPolygons(v,t,all_triangles=True),len(t)
ri=hand_ids(r,'r');li=hand_ids(l,'l')
# Strain metrics use rest mesh edge lengths, converted by current world scale.
edges=[(e.vertices[:],(r.data.vertices[e.vertices[0]].co-r.data.vertices[e.vertices[1]].co).length) for e in r.data.edges]
rows=[]
for f in range(487,730):
 s.frame_set(f);bpy.context.view_layer.update()
 x,nt=tree(r,ri);y,mt=tree(l,li);q=len(x.overlap(y))
 rr={'f':f,'left_right_hand_triangle_pairs':q}
 if f in [559,588,603,607,609,625,665,671,676,685,729]:
  e=r.evaluated_get(bpy.context.evaluated_depsgraph_get());v=[x.co.copy() for x in e.data.vertices];scale=e.matrix_world.to_scale().x
  vals=[((v[i]-v[j]).length/d,((v[i]-v[j]).length-d)*scale) for (i,j),d in edges if d*scale>.001]
  vs=sorted(z[0] for z in vals);rr.update({'edge_p99_ratio':vs[int(.99*(len(vs)-1))],'edges_over2':sum(k>2 for k,d in vals),'edges_over2_and_growth_5cm':sum(k>2 and d>.05 for k,d in vals)})
 rows.append(rr)
summary={'sample_count':len(rows),'hand_mesh_triangles':[nt,mt],'max_hand_hand_pairs':max(x['left_right_hand_triangle_pairs'] for x in rows),'frames_nonzero':sum(x['left_right_hand_triangle_pairs']>0 for x in rows),'strain_samples':[x for x in rows if 'edge_p99_ratio' in x]}
(W/'witness/extra_body_qa.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2))
print(json.dumps(summary,indent=2),flush=True)

