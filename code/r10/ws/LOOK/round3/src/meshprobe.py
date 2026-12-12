import bpy,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;s.frame_set(47);dg=bpy.context.evaluated_depsgraph_get()
def stats(v):
 v=np.array(v);return [np.round(v.min(0),3).tolist(),np.round(v.max(0),3).tolist(),np.round(np.quantile(v,[.02,.98],axis=0),3).tolist()]
for n in ['艾尔妲','德蕾琪娜','林德薇恩']:
 o=bpy.data.objects[n+'_mesh'];ev=o.evaluated_get(dg);m=ev.to_mesh();v=np.array([(ev.matrix_world@x.co)[:] for x in m.vertices])
 face=set();hair=set();head=set()
 for p in m.polygons:
  name=o.material_slots[p.material_index].material.name.split('.')[0]
  if name=='颜':face.update(p.vertices)
  if name in ['前发','后发','前发+','后发+','发','发+','发呆毛','头饰','发饰']:hair.update(p.vertices)
 print(n,'MESH',stats(v),'face',stats(v[list(face)]),'hair',stats(v[list(hair)]))
 f=v[list(face)];h=v[list(hair)];zz=np.min(f[:,2])-.01;hv=h[h[:,2]>=zz];q=np.vstack([f,hv])
 print('head',stats(q),'uv',stats([world_to_camera_view(s,s.camera,Vector(p))[:] for p in q[::4]]))
 ev.to_mesh_clear()
