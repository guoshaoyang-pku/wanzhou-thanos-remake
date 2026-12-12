import bpy,sys,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
def vec(v):return tuple(round(t,4) for t in v)
def uv(p):return vec(world_to_camera_view(s,s.camera,p))
for f in [1,17,23,32,47,72,75]:
 s.frame_set(f)
 c=s.camera
 print('CAM',f,vec(c.location),vec(c.rotation_euler),c.data.lens,'DOF',c.data.dof.focus_distance,c.data.dof.aperture_fstop,c.data.dof.focus_object.name if c.data.dof.focus_object else None)
 for o in s.objects:
  if o.type=='ARMATURE' and o.name in ['艾尔妲_arm','德蕾琪娜_arm','林德薇恩_arm']:
   print('ARM',o.name,vec(o.matrix_world.translation),'rootchain',end=' ')
   a=o
   while a:print(a.name,vec(a.location),'act',a.animation_data.action.name if a.animation_data and a.animation_data.action else None,end=' / ');a=a.parent
   print()
   for n in ['頭','首','左ひざ','右ひざ','左足','右足','上半身','下半身','センター']:
    p=o.pose.bones.get(n)
    if p: print('BONE',n,vec(o.matrix_world@p.head),uv(o.matrix_world@p.head),uv(o.matrix_world@p.tail))
   if f==47:print('MATCHBONES',[p.name for p in o.pose.bones if any(k in p.name.lower() for k in ['頭','首','ひざ','膝','knee','head','neck','髪'])][:70])
for o in [s.camera,s.camera.data]:
 ad=o.animation_data
 if ad and ad.action:
  print('CAM ACTION',o.name,ad.action.name,ad.action_slot.handle)
  for l in ad.action.layers:
   for st in l.strips:
    for bag in st.channelbags:
     if bag.slot_handle!=ad.action_slot.handle:continue
     for fc in bag.fcurves:print(fc.data_path,fc.array_index,[(vec(k.co),k.interpolation) for k in fc.keyframe_points])
for o in s.objects:
 if o.name.startswith('SB_'):print('ROOT',o.name,o.type,'parent',o.parent.name if o.parent else None,'loc',vec(o.location),'delta',vec(o.delta_location),'children',len(o.children))
