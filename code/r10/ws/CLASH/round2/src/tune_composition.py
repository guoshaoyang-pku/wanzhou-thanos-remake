import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
W=Path.cwd();p=(W/'src/round2.py').read_text();exec(p[:p.index('# cache inherited channels')])
# Rendered-mask corrective pass. Only B pose and early C camera; C physical animation unchanged.
changes=list(range(563,578))+list(range(588,602))
def qcurve(f,ps):return curve(f,ps)
for f in range(563,578):
 s.frame_set(f);U();cam=O['B close start'];fw=cam.matrix_world.to_quaternion()@V((0,0,-1))
 delta=curve(f,[(563,0),(565,-11),(568,-27),(571,-41),(574,-23),(577,0)])
 driver.rotation_quaternion=Q(-fw,math.radians(delta))@driver.rotation_quaternion;key(driver,f,('rotation_quaternion',));U()
 arm_solve('R',grips['R'].matrix_world.translation.copy(),(.9,-.2,-.6))
 for k in ('upper_arm.R','forearm.R'):key(b[k],f,('location','rotation_quaternion'))
 # A/B weapon angle, center, and body crop shift independently.
 shift=curve(f,[(563,.065),(566,.065),(571,.035),(577,0)])
 cam.rotation_quaternion=cam.rotation_quaternion@Q((0,1,0),math.atan(shift*36/cam.data.lens))
 # slight backoff to match the visible torso, not just the pole extent
 sc=curve(f,[(563,.035),(566,.045),(571,.025),(577,0)])
 center=V((root.location.x,root.location.y,cam.location.z));cam.location=center+(cam.location-center)*(1+sc)
 key(cam,f,('location','rotation_quaternion'))
for f in range(588,602):
 s.frame_set(f);U();cam=O['C low wide follow']
 scale=curve(f,[(588,.045),(595,.13),(601,0)])
 center=V((root.location.x,root.location.y,cam.location.z));cam.location=center+(cam.location-center)*(1+scale)
 tilt=curve(f,[(588,.030),(595,.050),(601,0)])
 cam.rotation_quaternion=cam.rotation_quaternion@Q((1,0,0),tilt)
 key(cam,f,('location','rotation_quaternion'))
# update A/B real readback, keep unchanged C world geometry exact.
G=json.loads((W/'witness/geometry.json').read_text())
for f in range(563,578):
 s.frame_set(f);U();x=G['rows'][f-487];ev=pm.evaluated_get(bpy.context.evaluated_depsgraph_get());x['tip']=list(ev.matrix_world@ev.data.vertices[tipidx].co)
 x['blade_forward_dot']=(prop.matrix_world.to_3x3()@V((0,0,-1))).normalized().x
 for k in 'LR':
  h=b['hand.'+k];palm=arm.matrix_world@(h.head+(h.tail-h.head)*.35)
  x['hand_socket_m'][k]=(palm-prop.matrix_world@V(source['weapon_socket_local'][k])).length
  x['wrist_chain_gap_m'][k]=(wp(h)-arm.matrix_world@b['forearm.'+k].tail).length
(W/'witness/geometry.json').write_text(json.dumps(G,indent=2))
s.frame_set(607);s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_round2_tuned.blend'))
for f in changes:
 s.frame_set(f);s.render.filepath=str(W/'render'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
print('TUNED',changes,flush=True)

