import bpy,pathlib,collections,math
W=pathlib.Path(__file__).resolve().parent.parent
for name in ('f0','f248','f1000','T','blink'):
 bpy.ops.wm.open_mainfile(filepath=str(W/f'pose_{name}.blend'))
 a=bpy.data.objects['TITAN_RIG'];a.data.pose_position='REST';bpy.context.view_layer.update()
 def verts(o):
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();v=[ev.matrix_world@x.co for x in m.vertices];ev.to_mesh_clear();return v
 obs=[bpy.data.objects['TITAN.body'],bpy.data.objects['TITAN.face']]
 rest={o.name:verts(o) for o in obs};a.data.pose_position='POSE';bpy.context.view_layer.update()
 for o in obs:
  v=verts(o);r=rest[o.name];rows=[]
  for e in o.data.edges:
   i,j=e.vertices;old=(r[i]-r[j]).length;new=(v[i]-v[j]).length
   if old>.002 and new/old>2:rows.append((new-old,new/old,i,j,tuple(round(x,3) for x in (r[i]+r[j])/2)))
  print('EDGE',name,o.name,'gt2',len(rows),'increase_gt2cm',sum(x[0]>.02 for x in rows),'increase_gt5cm',sum(x[0]>.05 for x in rows))
  for _,ratio,i,j,p in sorted(rows,reverse=True)[:5]:
   print('  ',p,round(ratio,2),'old/new',round((r[i]-r[j]).length,3),round((v[i]-v[j]).length,3), 'weights', [[(o.vertex_groups[g.group].name,round(g.weight,2)) for g in o.data.vertices[k].groups if g.weight>.04] for k in (i,j)])
