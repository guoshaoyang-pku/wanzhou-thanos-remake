import bpy
s=bpy.context.scene;O=bpy.data.objects
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
a=over['TITAN_RIG']
for pb in a.pose.bones:
  if pb.constraints:print('TCON',pb.name,pb.parent.name if pb.parent else None,[(c.type,c.name,getattr(c,'subtarget',''),getattr(c,'pole_subtarget',''),getattr(c,'chain_count',None),c.influence,c.mute) for c in pb.constraints])
for pb in a.pose.bones:
  if pb.name.startswith('CTRL'):print('CTRL',pb.name,'parent',pb.parent.name if pb.parent else None)
if a.animation_data:
  for d in a.animation_data.drivers:print('DRV',d.data_path,d.driver.expression,[(v.name,[(t.id.name if t.id else None,t.data_path) for t in v.targets]) for v in d.driver.variables])
ha=O['艾尔妲_arm']
for n in ['左手首','右手首']:
  for c in ha.pose.bones[n].constraints:print('HCON',n,c.type,c.target.name if c.target else None,c.subtarget,c.influence,c.owner_space,c.target_space)
if ha.animation_data:
  for d in ha.animation_data.drivers:print('HDRV',d.data_path,d.driver.expression)
  print('HAKEY_INF',[fc.data_path for fc in ha.animation_data.action.fcurves if 'constraints' in fc.data_path])
hp=O['SB_ELDREDA_PROP'];c=hp.constraints[0];print('PROPC',c.target.name,list(c.inverse_matrix))
s.frame_set(607)
dr=O['CLASH/primary_right_grip_driver'];print('DRV607',list(dr.matrix_world),list(hp.matrix_world))
sw=over['TITAN_SWORD_GRIP'];print('SW607',[list(r) for r in sw.matrix_world])
import mathutils
for o in ['Line001_Sable_0','Line003_Sable_0','Cylinder001_Empunadura_0']:
  ob=over[o];e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());vs=[sw.matrix_world.inverted()@ (e.matrix_world@v.co) for v in e.data.vertices]
  print('SWLOCAL',o,[round(min(v[i] for v in vs),3) for i in range(3)],[round(max(v[i] for v in vs),3) for i in range(3)])
print('ROOTS',[ (b.name) for b in ha.pose.bones if (b.name.startswith(('Ctr_B_Hair','Ctr_B_Cape','Skn_L_Cape','Skn_R_Cape','Ctr_L_Cape','Ctr_R_Cape','Ctr_L_Hair','Ctr_R_Hair','Ctr_B_','Skn_B')) and (b.parent is None or not b.parent.name.startswith(b.name.rsplit('_',1)[0])))])
print('PARENTS',{n:ha.pose.bones[n].parent.name for n in ['Ctr_B_Cape_01_1','Ctr_B_Hair_D_01_1','Skn_L_Cape_B_01','Ctr_L_Cape_A_01','Ctr_L_Hair_A_01','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','センター','上半身','下半身']})
