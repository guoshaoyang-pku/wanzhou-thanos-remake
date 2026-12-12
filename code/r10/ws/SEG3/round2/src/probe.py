import bpy
s=bpy.context.scene
print('RANGE',s.frame_start,s.frame_end,s.render.fps,s.camera.name)
for m in sorted(s.timeline_markers,key=lambda m:m.frame):print('MARKER',m.frame,m.name,m.camera.name if m.camera else None)
for o in s.objects:
  if o.type=='CAMERA':
    ad=o.animation_data;fc=[(c.data_path,len(c.keyframe_points),c.keyframe_points[0].co.x,c.keyframe_points[-1].co.x) for c in ad.action.fcurves] if ad and ad.action else []
    print('CAM',o.name,o.data.lens,o.data.sensor_width,o.data.sensor_fit,o.rotation_mode,o.parent,fc[:3], o.data.dof.use_dof)
for n in ['SB_DRACAENE','SB_DRACAENE_PROP','德蕾琪娜_mesh','武器_mesh','TITAN_ROOT','TITAN_SWORD_GRIP','TITAN_RIG']:
  o=bpy.data.objects.get(n)
  if not o:print('MISSING',n);continue
  print('OBJ',n,o.type,o.parent.name if o.parent else None,[ (c.type,c.name,getattr(c,'target',None) and c.target.name,getattr(c,'subtarget',''),c.influence) for c in o.constraints],o.animation_data and o.animation_data.action and o.animation_data.action.name, o.library, o.override_library is not None)
D=bpy.data.objects['SB_DRACAENE'];print('DCHILD',[c.name for c in D.children])
for f in (1383,1384,1420):
  s.frame_set(f);DS=bpy.data.objects['SB_DRACAENE_PROP']
  print(f,'D',tuple(round(x,3) for x in D.matrix_world.translation),tuple(round(x,1) for x in D.matrix_world.to_euler()),'DS',tuple(round(x,3) for x in DS.matrix_world.translation),tuple(round(x,1) for x in DS.matrix_world.to_euler()))
for o in s.objects:
  if o.type=='ARMATURE':print('ARM',o.name,o.parent.name if o.parent else None)
print('LIGHTS',[o.name for o in s.objects if o.type=='LIGHT'])
print('WORLD',s.world.name if s.world else None,'ENGINE',s.render.engine)
print('NOBJ',len(s.objects))
