import bpy,json,math
from pathlib import Path
from mathutils import Vector
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects;a=O['艾尔妲_arm'];h=a.pose.bones['左手首'];e=a.pose.bones['左ひじ'];p=O['SB_ELDREDA_PROP'];lc=next(c for c in h.constraints if c.name=='R10 two handed grip L')
for f in range(487,587):
 s.frame_set(f);h.location=(0,0,0);h.keyframe_insert('location',frame=f)
 lc.influence=0;lc.keyframe_insert('influence',frame=f)
# Preserve f587–729 fully constrained wrist. The local location has no effect under COPY_TRANSFORMS.
s.frame_set(587);h.location=(0,0,0);h.keyframe_insert('location',frame=587);lc.influence=1;lc.keyframe_insert('influence',frame=587)
# Hide ONLY helper meshes forever, keep original actual mesh animated as before.
c=bpy.data.collections['SUNBRINGER_DRACAENE'];hidden=0
for o in list(c.all_objects):
 if o.type=='MESH' and o.name!='德蕾琪娜_mesh':
  o.animation_data_clear();o.hide_render=True
  hidden+=1
print('HIDDEN_PHYSICS_MESHES',hidden,flush=True)
# Make helper hide toggles constant; no accidental fractional render visibility.
for ac in bpy.data.actions:
 for fc in ac.fcurves:
  if 'hide_render' in fc.data_path:
   for k in fc.keyframe_points:k.interpolation='CONSTANT'
old=json.loads((W/'witness/geometry.json').read_text());meta=old['weapon_socket_local']
for x in old['rows']:
 f=x['f'];s.frame_set(f);bpy.context.view_layer.update()
 x['left_grip_influence']=lc.influence
 x['wrist_chain_gap_m']['L']=(a.matrix_world@h.head-a.matrix_world@e.tail).length
 palm=a.matrix_world@(h.head+(h.tail-h.head)*.35);x['hand_socket_m']['L']=(palm-p.matrix_world@Vector(meta['L'])).length
(W/'witness/geometry.json').write_text(json.dumps(old,indent=2))
print('MAX_LEFT_CHAIN',max((x['wrist_chain_gap_m']['L'],x['f']) for x in old['rows']),flush=True)
s.frame_set(607);s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_round2_final.blend'))
for f in [541,559,583]:
 s.frame_set(f);s.render.filepath=str(W/'canary'/f'final_f{f:04}.png');bpy.ops.render.render(write_still=True)

