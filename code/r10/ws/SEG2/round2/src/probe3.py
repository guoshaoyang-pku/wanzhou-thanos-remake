import bpy
from mathutils import Vector as V
s=bpy.context.scene;O=bpy.data.objects
ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=ov['TITAN_RIG'];tm=ov['TITAN.body']
def bb(o):
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());vs=[e.matrix_world@v.co for v in e.data.vertices]
  return [round(min(v[i] for v in vs),3) for i in range(3)],[round(max(v[i] for v in vs),3) for i in range(3)]
for f in [760,800,899,960]:
  s.frame_set(f)
  print('F',f,'titan',bb(tm),'face',bb(ov['TITAN.face']),'lind',bb(O['林德薇恩_mesh']),'drac',bb(O['德蕾琪娜_mesh']),'cam',s.camera.name,s.camera.location[:])
print([p.name for p in ta.pose.bones])
print(ta.keys())
for k in ta.keys(): print(k,ta[k])
dr=O['SB_DRACAENE'];print('drac children',[c.name for c in dr.children_recursive][:20])
print('lind constraints',[(p.name,[c.type for c in p.constraints]) for p in O['林德薇恩_arm'].pose.bones if p.constraints][:20])
