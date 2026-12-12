import bpy, pathlib, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
W=pathlib.Path(__file__).resolve().parents[1]
for shot in ['A1','A4']:
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{shot}_r10v3.blend'))
 sc=bpy.context.scene;print('SHOT',shot,sc.frame_start,sc.frame_end,sc.render.engine,sc.camera.name,sc.camera.data.lens)
 for ob in sc.objects:
  if ob.type in ('CAMERA','LIGHT','ARMATURE') or any(k in ob.name.lower() for k in ('titan','hero','intro','sword','blade','grip','weapon')):
   print('OB',ob.name,ob.type,'parent',ob.parent.name if ob.parent else '-', 'loc',tuple(round(x,3) for x in ob.location),'world',tuple(round(x,3) for x in ob.matrix_world.translation),'scale',tuple(round(x,3) for x in ob.scale),'hide',ob.hide_render,'anim',ob.animation_data.action.name if ob.animation_data and ob.animation_data.action else '-')
   if ob.type=='MESH' and ob.data.shape_keys:
    sk=ob.data.shape_keys
    print(' SHAPE',[(k.name,k.value) for k in sk.key_blocks],sk.animation_data.action.name if sk.animation_data and sk.animation_data.action else '-')
 for f in (sc.frame_start,sc.frame_start+19,sc.frame_start+49,sc.frame_end):
  sc.frame_set(f)
  print('FRAME',f,'CAM',list(map(list,sc.camera.matrix_world)),sc.camera.data.lens)
  for ob in sc.objects:
   if ob.type=='EMPTY' and (ob.parent is None or any(x in ob.name.lower() for x in ('head','sword','wrist'))):
    print(' E',ob.name,tuple(round(x,3) for x in ob.matrix_world.translation),tuple(round(x,3) for x in ob.matrix_world.to_euler()))
 print('COLLECTIONS',[(c.name,len(c.objects),len(c.children)) for c in bpy.data.collections])
 print('OTHER',[(o.name,o.type) for o in sc.objects if not any(k in o.name.lower() for k in ('titan','hero','intro','sword','blade','grip','weapon'))][:100])
