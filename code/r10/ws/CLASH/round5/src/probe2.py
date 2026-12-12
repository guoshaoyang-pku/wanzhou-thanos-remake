import bpy,json
s=bpy.context.scene;O=bpy.data.objects
ha=O['艾尔妲_arm'];hero=O['SB_ELDREDA']
print('KEYED',sorted({fc.data_path.split('"')[1] for fc in ha.animation_data.action.fcurves if 'pose.bones' in fc.data_path}))
print('ARMACT_other',[ (fc.data_path,fc.array_index) for fc in ha.animation_data.action.fcurves if 'pose.bones' not in fc.data_path])
print('HEROACT',[(fc.data_path,fc.array_index,len(fc.keyframe_points)) for fc in hero.animation_data.action.fcurves])
for pb in ha.pose.bones:
  if pb.constraints:print('CON',pb.name,[(c.type,c.name,c.subtarget if hasattr(c,'subtarget') else '',getattr(c,'chain_count',None),c.influence,c.mute) for c in pb.constraints])
print('NB',len(ha.pose.bones))
print('BONES',[b.name for b in ha.data.bones][:200])
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
r=over['TITAN_ROOT'];a=over['TITAN_RIG'];sw=over['TITAN_SWORD_GRIP']
print('TROOTACT',[(fc.data_path,fc.array_index,len(fc.keyframe_points)) for fc in r.animation_data.action.fcurves])
cc=O['C low wide follow'];print('CACT',[(fc.data_path,fc.array_index,len(fc.keyframe_points)) for fc in cc.animation_data.action.fcurves])
print('TKEYED',sorted({fc.data_path.split('"')[1] for fc in a.animation_data.action.fcurves if 'pose.bones' in fc.data_path}))
print('TPROPS',[(fc.data_path) for fc in a.animation_data.action.fcurves if 'pose.bones' not in fc.data_path])
for f in list(range(560,730,6))+[607,701,702]:
  s.frame_set(f)
  h=ha.matrix_world@ha.pose.bones['頭'].head
  print('F',f,'cam',s.camera.name,[round(x,2) for x in s.camera.matrix_world.translation],round(s.camera.data.lens,1),'hero',[round(x,2) for x in hero.matrix_world.translation],round(hero.matrix_world.to_euler().z,2),'head',[round(x,2) for x in h],'troot',[round(x,2) for x in r.matrix_world.translation],round(r.matrix_world.to_euler().z,2),'thead',[round(x,2) for x in a.matrix_world@a.pose.bones[[b.name for b in a.pose.bones if b.name.startswith('head')][0]].head],'sw',[round(x,2) for x in sw.matrix_world.translation])
