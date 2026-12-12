import bpy,pathlib,numpy as np
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(W/'baseline.blend'))
a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT']
def arr(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=np.array([e.matrix_world@p.co for p in m.vertices]);e.to_mesh_clear();return v
for o in [bpy.data.objects['TITAN.body'],bpy.data.objects['TITAN.left_bare_forearm']]:
 print('OBJ',o.name,len(o.data.vertices),[(m.name,m.type) for m in o.modifiers])
 X=arr(o);a.data.pose_position='REST';bpy.context.view_layer.update();R=arr(o);a.data.pose_position='POSE';bpy.context.view_layer.update()
 E=np.array([e.vertices[:] for e in o.data.edges]);dr=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1);dx=np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1);mid=(R[E[:,0]]+R[E[:,1]])/2;mid[:,2]-=root.location.z
 idx=np.where((dr>.002)&(dx>2*dr)&(dx-dr>.05))[0]
 for i in idx[np.argsort((dx-dr)[idx])[-12:][::-1]]:
  u,v=E[i];print('EDGE',u,v,'mid',np.round(mid[i],3).tolist(),'length',round(dr[i],3),round(dx[i],3),'weights',[[ (o.vertex_groups[g.group].name,round(g.weight,2)) for g in o.data.vertices[j].groups if g.weight>.1] for j in (u,v)])
 print('RANGE',len(idx),np.round(mid[idx].min(axis=0),3).tolist(),np.round(mid[idx].max(axis=0),3).tolist())
 print('regions',[((lo,hi),int(((mid[idx,2]>=lo)&(mid[idx,2]<hi)).sum())) for lo,hi in [(0,1),(1,2),(2,2.3),(2.3,2.6),(2.6,2.9),(2.9,3.2),(3.2,4)]])
