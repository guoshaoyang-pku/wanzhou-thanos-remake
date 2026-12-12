import bpy
s=bpy.context.scene
w=s.world;print('WORLD',w.name,[(i.name,tuple(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in w.node_tree.nodes['Background'].inputs])
for n in ['stage plane flat z=0','R3 foreground eroded earth','R3 distant broken ridge','R3 middle serrated ridge','R2 world cloud dome','R2 low moving dust north','R3 distant smoky air east','R3 low warm dust east','R3 mid dusty horizon north','R3 mid dusty horizon south']:
  o=bpy.data.objects[n];import mathutils
  bb=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
  print('BB',n,[round(min(v[i] for v in bb),1) for i in range(3)],[round(max(v[i] for v in bb),1) for i in range(3)],len(o.data.vertices),o.data.materials[0].name, o.data.users)
for m in bpy.data.materials:
  if m.users and not m.library and m.node_tree and any(n.type in('VOLUME_SCATTER','PRINCIPLED_VOLUME','VOLUME_ABSORPTION') for n in m.node_tree.nodes): print('VOLMAT',m.name,m.users)
print('EEVEE',s.eevee.volumetric_start,s.eevee.volumetric_end,s.eevee.volumetric_samples,s.eevee.volumetric_tile_size,s.eevee.use_shadows if hasattr(s.eevee,'use_shadows') else '', s.eevee.use_raytracing, s.eevee.shadow_ray_count, s.eevee.use_volumetric_shadows)
print('CM',s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma,s.display_settings.display_device)
for c in bpy.data.collections:
  if 'ELDREDA' in c.name or 'DRACAENE' in c.name or 'R3 linked' in c.name: print('COLL',c.name,len(c.all_objects))
print('LIBS',[(l.name,l.filepath) for l in bpy.data.libraries])
nt=s.node_tree
for n in nt.nodes:
  print('NODE',n.name,[(i.name,i.default_value if not hasattr(i.default_value,'__len__') else tuple(i.default_value)) for i in n.inputs if hasattr(i,'default_value')], bool(nt.animation_data))
if nt.animation_data and nt.animation_data.action:
  a=nt.animation_data.action
  for la in a.layers:
    for st in la.strips:
      for bag in st.channelbags:
        for fc in bag.fcurves: print('FC',fc.data_path,[(k.co[0],k.co[1],k.interpolation) for k in fc.keyframe_points])
