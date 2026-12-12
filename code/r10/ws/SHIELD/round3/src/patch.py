"""Local R3 correction pass, preserves the nine actual contact anchors and R2 animation."""
import bpy,math,json
from pathlib import Path
from mathutils import Vector,Quaternion,Matrix
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector;Z=V((0,0,1))
# Reuse rig solver definitions without executing its animation builder.
exec((O/'src/retarget.py').read_text().split('# Capture the unchanged baseline')[0])
R3=json.loads((O/'retarget_receipt.json').read_text());F=R3['frames']
tpl=json.loads((O/'grip-template.json').read_text());factor=2.3*1.40165/3.6
rel={side:(V(tpl['hands'][side]['sword_local_position'])*factor,Quaternion(tpl['hands'][side]['sword_local_q'])) for side in 'rl'}
co=sw.constraints[0];orig_inv=co.inverse_matrix.copy()
wfix={}
# B4 diagonal pressure requires a small additional pelvis reach adjustment in seven frames.
# Correct only unreachable pose, keep world blade matrix fixed, both hand and shoulder reach real.
for f in range(1089,1101):
 if max(F[str(f)]['wrist_error_m'].values())<.025:continue
 s.frame_set(f);up();W=sw.matrix_world.copy();center=W.translation.copy();q=W.to_quaternion();goals={side:center+q@rel[side][0] for side in 'rl'}
 qs={side:q@rel[side][1] for side in 'rl'}
 co.influence=0;r['TwoHandGrip']=0;r.update_tag();up()
 oldhip=world(b('pelvis')).copy()
 for it in range(8):
  err=[]
  for side in 'rl':
   a,k,h=[b(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
   d=goals[side]-world(a);reach=(world(k)-world(a)).length+(world(h)-world(k)).length-.035
   if d.length>reach:err.append(d.normalized()*(d.length-reach))
  if not err:break
  off=sum(err,V())/len(err);target(b('pelvis'),world(b('pelvis'))+off*.85)
 direction=root.rotation_quaternion@V((0,-1,0));right=root.rotation_quaternion@V((1,0,0))
 for side in 'rl':
  a=b('upperarm_'+side);pole=world(a)+right*(.31 if side=='l' else -.31)-direction*.45-Z*.25
  arm_to(side,goals[side],pole);wrist_orient(side,qs[side])
 pb=r.pose.bones['CTRL_Grip_L']
 pb.matrix=r.matrix_world.inverted()@Matrix.Translation(goals['l'])@qs['l'].to_matrix().to_4x4()@Matrix.Scale(r.matrix_world.to_scale().x,4)
 r['TwoHandGrip']=1;r.update_tag();up();capfit(0)
 A=r.matrix_world@b('hand_r').matrix;sw.matrix_basis=orig_inv.inverted()@A.inverted()@W;co.influence=1;up()
 key(sw,f);key(b('pelvis'),f);key(pb,f)
 for side in 'rl':
  for n in ['upperarm','lowerarm','hand']:key(b(n+'_'+side),f)
  key(r.pose.bones['CTRL_Armor.'+side.upper()],f)
 r.keyframe_insert('["TwoHandGrip"]',frame=f)
 up();wfix[f]={'old_wrist_error_m':F[str(f)]['wrist_error_m'],'new_wrist_error_m':{side:(world(b('hand_'+side))-goals[side]).length for side in 'rl'},'pelvis_shift_m':(world(b('pelvis'))-oldhip).length,'sword_center_error_m':(sw.matrix_world.translation-center).length}
 print('B4_REACH',f,wfix[f],flush=True)
# Capture R2 camera action; only change B0, B4, B5, B6 plus scale/crop compensation of new actor.
oldcam={}
for a,bb in zip(cuts,cuts[1:]):
 for f in range(a,bb):
  s.frame_set(f);c=s.camera;oldcam[f]=(c.location.copy(),c.rotation_quaternion.copy(),c.data.lens)
# explicit base shots from actual rendered trial views. Preserve the timing and relative movement of the old cameras.
base={
 1:(1006,(.54,-2.22,.28),(.55,2.0,2.85),29,.86),
 3:(1052,(-.25,-1.55,.20),(-.31,.40,1.18),29,.85),
 6:(1135,(.05,-.75,.15),(.19,1.08,2.10),24,.45),
 9:(1203,(1.15,-.80,.36),(-.10,1.3,2.13),31,.86),
 14:(1360,(1.10,-2.35,.30),(.72,1.0,2.35),32,.90)
}
for i,(kf,loc,at,lens,g) in base.items():
 a,bb=cuts[i],cuts[i+1];c=bpy.data.objects[f'B{i:02d}'];l0,q0,z0=oldcam[kf];q=(V(at)-V(loc)).to_track_quat('-Z','Y')
 for f in range(a,bb):
  s.frame_set(f);l1,q1,z1=oldcam[f]
  c.location=V(loc)+q@(q0.inverted()@(l1-l0))*g
  c.rotation_quaternion=q@Quaternion().slerp(q0.inverted()@q1,g)
  c.data.lens=lens*(1+g*(z1/z0-1));key(c,f,('location','rotation_quaternion'));c.data.keyframe_insert('lens',frame=f)
# B11 only pitch compensation to recover head and upper body of new taller rig, keep original orbit.
for f in range(1236,1262):
 s.frame_set(f);c=s.camera;l,q,z=oldcam[f]
 c.rotation_quaternion=q@Quaternion((1,0,0),math.radians(7.5));key(c,f,('rotation_quaternion',))
# B0 and B4: reduce camera drift around existing shot key, without altering timing or weapon anchors.
for a,bb,kf,g in [(990,999,994,.22),(1089,1101,1095,.22)]:
 l0,q0,z0=oldcam[kf]
 for f in range(a,bb):
  s.frame_set(f);c=s.camera;l,q,z=oldcam[f]
  c.location=l0.lerp(l,g);c.rotation_quaternion=q0.slerp(q,g);c.data.lens=z0+(z-z0)*g
  key(c,f,('location','rotation_quaternion'));c.data.keyframe_insert('lens',frame=f)
# B5: actual shield rotates in R2; camera crosses its edge into silver front, not a material flip.
# Match B5 existing whip, use smooth interpolation from edge-on to front in first 8 frames.
for f in range(1101,1116):
 s.frame_set(f);up();c=s.camera;lo,qo,zo=oldcam[f]
 cen=S.matrix_world@V((0,0,-.6287));n=S.rotation_quaternion@V((0,-1,0));n.z=0;n.normalize()
 tan=V((n.y,-n.x,0))
 if (lo-cen).dot(tan)<0:tan=-tan
 blend=1-smooth((f-1101)/8)
 # edge-on at f1101, retain R2 end and front presentation; turn around physical shield.
 length=V((lo.x-cen.x,lo.y-cen.y,0)).length
 pos=cen+(n*.16+tan*.987)*max(1.6,length);pos.z=lo.z
 c.location=lo.lerp(pos,blend*.92)
 q=(cen+V((.0,.0,.04))-c.location).to_track_quat('-Z','Y')
 c.rotation_quaternion=qo.slerp(q,blend*.68);c.data.lens=zo
 key(c,f,('location','rotation_quaternion'));c.data.keyframe_insert('lens',frame=f)
# Spatial halo in B6: actual emissive disk in distant world, local camera-relative placement at shot key;
# only visible on B06. No reference footage, no new lights from source TITAN QA.
s.frame_set(1135);up();c=s.camera
pos=c.location+c.rotation_quaternion@V((-7,4,-16))
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.32,location=pos)
flare=bpy.context.object;flare.name='R3 B06 distant warm optical halo';mat=bpy.data.materials.new('R3 B06 warm haze core');mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear()
em=nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.79,.48,1);em.inputs[1].default_value=13;out=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs[0],out.inputs[0]);flare.data.materials.append(mat)
for f,val in [(990,True),(1115,True),(1116,False),(1153,False),(1154,True),(1383,True)]:
 flare.hide_render=val;flare.keyframe_insert('hide_render',frame=f)
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r3.blend'))
(O/'patch_receipt.json').write_text(json.dumps({'reach_corrections':wfix,'camera_bases':base,'B0_B4_drift_multipliers':[.22,.22],'B5':'physical silver face revealed via edge-to-front arc','B6_halo':'3D emissive sphere, shot-only','B11_pitch_deg':7.5},indent=2))
print('PATCH_DONE',flush=True)
for f in [994,1006,1052,1095,1101,1108,1115,1116,1130,1135,1153,1203,1249,1360]:
 s.frame_set(f);s.render.filepath=str(O/'samples'/f'patched_{f}.png');bpy.ops.render.render(write_still=True)
