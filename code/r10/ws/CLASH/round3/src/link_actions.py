import bpy,json,math
from pathlib import Path
from mathutils import Vector as V
W=Path.cwd()
p=(W/'src/test_individual.py').read_text();exec(p[:p.index("root=local['TITAN_ROOT'];a=local['TITAN_RIG'];sw=local['TITAN_SWORD_GRIP']")])
r=local['TITAN_ROOT'];a=local['TITAN_RIG'];sw=local['TITAN_SWORD_GRIP']
r.rotation_mode='QUATERNION'
# Only transfer locally authored F-curves as numbers. No Append / copied geometry.
data=json.loads((W/'witness/baked_actions.json').read_text())
for n,ob in [('TITAN_ROOT',r),('TITAN_RIG',a)]:
 ob.animation_data_create()
 ac=bpy.data.actions.new('R3 local shot '+n)
 for v in data[n]['curves']:
  if v['path'].startswith('pose.bones[') and v['path'].endswith('rotation_quaternion'):
   name=v['path'].split('"')[1];ob.pose.bones[name].rotation_mode='QUATERNION'
  fc=ac.fcurves.new(v['path'],index=v['index'],action_group=v['group'] or '')
  fc.keyframe_points.add(len(v['coords'])//2);fc.keyframe_points.foreach_set('co',v['coords'])
  for k,ip in zip(fc.keyframe_points,v['interpolation']):k.interpolation=ip
  fc.update()
 ob.animation_data.action=ac
 print('ACTION',n,len(ac.fcurves),ob.animation_data.action_slot,flush=True)
# All placeholder geometry is hidden; source asset Icosphere was not linked.
for ob in list(bpy.data.objects):
 if ob.name.startswith('PLACEHOLDER '):ob.hide_render=True;ob.hide_set(True)
# Keep original source path. No QA camera/lights in the local assembly.
assert all(x.type not in ('CAMERA','LIGHT') for x in local.values())
assert a.data.library and all(o.data.library for o in local.values() if o.type=='MESH')
assert sw.constraints[0].target==a
bake={r['f']:r for r in json.loads((W/'witness/bake.json').read_text())['rows']}
for f in [487,559,588,607,609,625,685,729]:
 s.frame_set(f);bpy.context.view_layer.update()
 err=math.dist(sw.matrix_world.translation,bake[f]['sword']);print('ACTION CHECK',f,'sword_delta_m',err,'root',list(r.matrix_world.translation),'scale',list(a.matrix_world.to_scale()),'twohand',a['TwoHandGrip'],flush=True)
 assert err<.001,(f,err)
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R3_linked_pose.blend'))

