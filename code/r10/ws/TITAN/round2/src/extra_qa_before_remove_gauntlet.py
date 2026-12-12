import bpy,math,json,pathlib
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parents[1]
results={}
for label in ('f0','f60','f248','f1000'):
 bpy.ops.wm.open_mainfile(filepath=str(W/f'pose_{label}.blend'))
 a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];s=bpy.data.objects['TITAN_SWORD_GRIP'];sc=bpy.context.scene
 bpy.context.view_layer.update()
 def b(n):return next(x for x in a.pose.bones if x.name.startswith(n+'_'))
 def pos(n):return a.matrix_world@b(n).head
 def world_verts(o):
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
  pts=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return pts
 shoulder=[p for k in ('L','R') for p in world_verts(bpy.data.objects['TITAN.shell.'+k])]
 leg={side:{'hip':list(pos('thigh_'+side)),'knee':list(pos('calf_'+side)),'ankle':list(pos('foot_'+side))} for side in 'lr'}
 for side in leg:
  x=leg[side];v=Vector(x['hip'])-Vector(x['knee']);w=Vector(x['ankle'])-Vector(x['knee'])
  x['knee_flex_deg']=180-math.degrees(v.angle(w))
 allv=[v for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render for v in world_verts(o)]
 results[label]={'bones':len(a.data.bones),'root_z':root.location.z,'min_visible_asset_z':min(v.z for v in allv),'knee':leg,'sword_axis':list((s.matrix_world.to_3x3()@Vector((0,1,0))).normalized()),'shoulder_visible_world_width':max(v.x for v in shoulder)-min(v.x for v in shoulder),'helmet_hidden':bpy.data.objects['TITAN.helmet'].hide_render,'gauntlet_hidden':bpy.data.objects['TITAN.gauntlet'].hide_render,'gems_hidden':bpy.data.objects['TITAN.gems'].hide_render,'packed_images':sum(bool(i.packed_file) for i in bpy.data.images)}
 if label=='f1000':
  target=s.matrix_world.translation
  for name,off in [('both_grip_front',Vector((0,-1.55,.45))),('both_grip_reverse',Vector((.3,1.6,.35)))]:
   cam=bpy.data.objects.new('QA_'+name,bpy.data.cameras.new('QA_'+name));sc.collection.objects.link(cam)
   cam.location=target+off;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=62;sc.camera=cam
   sc.render.filepath=str(W/'renders'/f'f1000_{name}.png');bpy.ops.render.render(write_still=True)
(W/'qa'/'reopen.json').write_text(json.dumps(results,indent=2))
print('REOPEN_QA',json.dumps(results),flush=True)
