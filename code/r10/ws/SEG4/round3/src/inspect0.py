import bpy,time,numpy as np
from mathutils import Vector as V
S=bpy.context.scene;O=bpy.data.objects
for o in S.objects:
  if o.type in('MESH','ARMATURE','EMPTY') and not o.name.startswith('SEG4 ') and not (o.parent and o.parent.name in ('rigidbodies','joints')) and not o.name.startswith('R2'):
    extra=''
    if o.type=='MESH':extra=len(o.data.vertices)
    print('OBJ',o.name,o.type,o.parent.name if o.parent else None,o.hide_render,extra,[ (c.type,getattr(c,'target',None) and c.target.name,getattr(c,'subtarget','')) for c in o.constraints])
ta=O['TITAN_RIG'];print('TBONES',[b.name for b in ta.pose.bones][:400])
for n in ['德蕾琪娜_arm','林德薇恩_arm']:
  a=O[n];print(n,'scale',a.matrix_world.to_scale(),'arm z',a.pose.bones['右腕'].bone.head_local, 'parent',a.parent.name)
T=O['TITAN_ROOT'];print('T scale',T.scale,T.location)
for f in [2244,2332,2425]:
  S.frame_set(f);t=time.time();dg=bpy.context.evaluated_depsgraph_get()
  n=0
  for o in T.children_recursive:
    if o.type=='MESH' and not o.hide_render:n+=len(o.evaluated_get(dg).data.vertices)
  print('eval',f,n,time.time()-t)
print('markers',[(m.frame,m.camera.name) for m in S.timeline_markers])
