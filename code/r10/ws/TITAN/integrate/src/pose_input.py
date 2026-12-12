import bpy,pathlib,json
W=pathlib.Path(__file__).resolve().parents[1]
out={}
for k in ['TITAN_rigged','pose_f248','pose_T']:
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{k}.blend'))
 a=bpy.data.objects['TITAN_RIG'];r=bpy.data.objects['TITAN_ROOT'];s=bpy.data.objects['TITAN_SWORD_GRIP']
 out[k]={'bones':{p.name:{'loc':list(p.location),'quat':list(p.matrix_basis.to_quaternion()),'scale':list(p.scale),'basis':[list(x) for x in p.matrix_basis]} for p in a.pose.bones},'props':{n:a[n] for n in ['JawOpen','Smirk','Blink','FaceBrow','TwoHandGrip']},'sword':list(map(list,s.matrix_world))}
 if k=='TITAN_rigged':
  out['objects']=[o.name for o in [r,*r.children_recursive,s,*s.children_recursive]]
  print('IMPORT LIST',[(o.name,o.type,o.hide_render,o.hide_get(),o.parent.name if o.parent else '-') for o in [r,*r.children_recursive,s,*s.children_recursive]])
  print('constraints',[(c.type,c.name,c.influence,c.target.name if getattr(c,'target',None) else '-') for c in s.constraints])
  print('arm anim',a.animation_data.action if a.animation_data else None)
  print('props',out[k]['props'])
(W/'qa/poses.json').write_text(json.dumps(out))
for k in ('A1','A4'):
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{k}_r10v3.blend'))
 sc=bpy.context.scene
 cam=sc.camera
 print(k,'camera',cam.data.type,'sensor',cam.data.sensor_width,'shift',cam.data.shift_x,cam.data.shift_y,'dof',cam.data.dof.use_dof,cam.data.dof.focus_object,cam.data.dof.focus_distance, 'res',sc.render.resolution_x,sc.render.resolution_y)
 print('objects not in root',[(o.name,o.type) for o in sc.objects if o.name!='titan' and o not in bpy.data.objects['titan'].children_recursive])
 jaw=bpy.data.objects['hero/head continuous manifold'].data.shape_keys.key_blocks['Speech / lower jaw']
 vals=[]
 for f in range(sc.frame_start,sc.frame_end+1):
  sc.frame_set(f);vals.append(round(jaw.value,4))
 print('jaw',vals)
