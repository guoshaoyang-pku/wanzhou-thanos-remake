import bpy,pathlib
W=pathlib.Path(__file__).resolve().parents[1]
for k in ['A1','A4']:
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{k}_r10v3.blend'))
 sc=bpy.context.scene;print(k,'ROOTS')
 for o in sc.objects:
  if o.parent is None:print(o.name,o.type,'children',len(o.children_recursive))
 print('scene world',sc.world.name,'color',sc.view_settings.view_transform,sc.view_settings.exposure)
 for o in sc.objects:
  if o.type=='LIGHT':print('LIGHT',o.name,o.data.type,o.data.energy,tuple(o.data.color))
for k in ['TITAN_rigged','pose_f248','pose_T']:
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{k}.blend'))
 a=bpy.data.objects['TITAN_RIG'];r=bpy.data.objects['TITAN_ROOT'];s=bpy.data.objects['TITAN_SWORD_GRIP']
 print(k,'ROOTS',[(o.name,o.type) for o in bpy.context.scene.objects if o.parent is None])
 print('RIG',a.name,a.parent.name,a.matrix_world,'root',r.matrix_world,'sword',s.matrix_world,'constr',[(c.name,c.type,c.influence,c.target.name if c.target else None,c.subtarget if hasattr(c,'subtarget') else None) for c in s.constraints])
 print('BONES')
 for p in a.pose.bones:
  if p.name.startswith(('head','neck','spine','pelvis','hand','upperarm','lowerarm','clavicle','CTRL','thigh','calf','foot','weapon')):
   print(p.name,'location',tuple(round(x,3) for x in p.location),'quat',tuple(round(x,3) for x in p.rotation_quaternion),'mode',p.rotation_mode,'world head',tuple(round(x,3) for x in (a.matrix_world@p.head)))
 print('ROOTCHILDREN',[(o.name,o.type) for o in r.children_recursive])
