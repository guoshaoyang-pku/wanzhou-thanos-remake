import bpy
s=bpy.context.scene
print('RANGE',s.frame_start,s.frame_end,s.render.engine)
for m in sorted(s.timeline_markers,key=lambda m:m.frame):print('MARK',m.frame,m.name,m.camera.name if m.camera else None)
for o in sorted(s.objects,key=lambda o:o.name):
  if o.type in('MESH',) and o.name.startswith(('R2','R3','R4 C blue')):continue
  ad=o.animation_data;act=ad.action.name if ad and ad.action else None
  print('OBJ',o.type,repr(o.name),'par=',o.parent.name if o.parent else None,o.parent_bone if o.parent_type=='BONE' else '','act=',act,'ovr' if o.override_library else '','hide',o.hide_render,[(c.type,c.name,getattr(c,'target',None) and c.target.name,getattr(c,'subtarget','')) for c in o.constraints])
for a in bpy.data.actions:
  rng=a.frame_range;print('ACT',repr(a.name),a.users,tuple(rng),len(a.fcurves))
