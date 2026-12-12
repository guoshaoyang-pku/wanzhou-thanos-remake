"""Refine the two continuous SEG1 running shots on the native Titan rig."""
import math
from pathlib import Path
import bpy
from mathutils import Matrix, Quaternion, Vector

FIRST, LAST = 332, 404

def apply(scene):
    if scene.get('look5_run_version') == 1:
        return
    over = {o.override_library.reference.name:o for o in scene.objects if o.override_library}
    rig, grip = over['TITAN_RIG'], over['TITAN_SWORD_GRIP']
    assert grip.constraints[0].target == rig
    def bone(name):
        return next(b for b in rig.pose.bones if b.name == name or b.name.startswith(name+'_'))
    update = bpy.context.view_layer.update
    def orient(pivot, delta):
        head=pivot.head.copy()
        pivot.matrix=Matrix.Translation(head) @ delta.to_matrix().to_4x4() @ Matrix.Translation(-head) @ pivot.matrix
        update()
    def aim(pivot, tip, direction):
        delta=(tip.head-pivot.head).normalized().rotation_difference(Vector(direction).normalized())
        orient(pivot,delta)
    def align_wrist(wrist, knuckle, forearm_dir, limit):
        cur=(knuckle.head-wrist.head).normalized()
        q=cur.rotation_difference(forearm_dir.normalized())
        if q.angle > 0.0001:
            orient(wrist,Quaternion(q.axis,min(q.angle,math.radians(limit))))
    def armor(side):
        cl,up,cap=bone('clavicle_'+side),bone('upperarm_'+side),bone('CTRL_Armor.'+side.upper())
        def offset(b):
            return (b.matrix.to_3x3() @ b.bone.matrix_local.to_3x3().inverted()).to_quaternion()
        q=offset(cl).slerp(offset(up),.42)
        cap.matrix=Matrix.Translation(up.head)@q.to_matrix().to_4x4()@Matrix.Translation(-cap.bone.head_local)@cap.bone.matrix_local
        update()
        return cap
    span=(bone('index_01_l').bone.head_local-bone('pinky_01_l').bone.head_local).normalized()
    prev={}
    original=scene.frame_current
    for frame in range(FIRST,LAST+1):
        scene.frame_set(frame)
        update()
        # The feet were already planted. The arm on the opposite side leads when its foot is in front.
        phase=(bone('foot_l').head.y-bone('foot_r').head.y)/103.0
        phase=max(-1.0,min(1.0,phase))
        baseline={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        right_hand=bone('hand_r').matrix.to_quaternion().copy()
        spine=bone('spine_04')
        orient(spine,Quaternion((0,0,1),math.radians(-6*phase)) @ Quaternion((1,0,0),math.radians(9)))
        touched=[spine]
        for side in 'lr':
            upper,lower,wrist,knuckle=[bone(k+'_'+side) for k in ('upperarm','lowerarm','hand','middle_01')]
            if side=='l':
                theta=math.radians(-15+45*phase)
                flex=math.radians(180-(96-15*phase))
                aim(upper, lower, (.27,-math.sin(theta),-math.cos(theta)))
                aim(lower, wrist, (-.11,-math.sin(theta+flex),-math.cos(theta+flex)))
                align_wrist(wrist,knuckle,wrist.head-lower.head,19)
                # The native finger roll axes differ. Measure the palm width in bind space
                # so each phalanx folds inward across that span.
                for digit in ('index','middle','ring','pinky'):
                    for j,deg in enumerate((52,70,38),1):
                        b=bone(f'{digit}_{j:02d}_l')
                        axis=b.bone.matrix_local.to_3x3().inverted()@(-span)
                        b.rotation_quaternion=Quaternion(axis.normalized(),math.radians(deg))
                        touched.append(b)
                update()
                thumb_target=bone('index_02_l').head.lerp(bone('middle_01_l').head,.30)
                for j,cap in ((1,19),(2,16)):
                    b=bone(f'thumb_{j:02d}_l')
                    next_joint=bone(f'thumb_{j+1:02d}_l')
                    align_wrist(b,next_joint,thumb_target-b.head,cap)
                    touched.append(b)
            else:
                aim(upper,lower,(-.60,.18+.35*phase,-.67+.08*phase))
                aim(lower,wrist,(-.51,-.68+.08*phase,-.64))
                # Keep native blade attitude while removing the largest departure of the wrist from the forearm.
                m=right_hand.to_matrix().to_4x4()
                m.translation=wrist.head
                wrist.matrix=m
                update()
                align_wrist(wrist,knuckle,wrist.head-lower.head,16)
            touched += [upper,lower,wrist,armor(side)]
        # Begin in the authored entry pose while the runner is far offscreen, then ease into the sprint.
        t=min(1.0,(frame-FIRST)/9); t=t*t*(3-2*t)
        for b in touched:
            if t<1:
                b.matrix_basis=baseline[b.name].lerp(b.matrix_basis,t)
            b.rotation_mode='QUATERNION'
            q=b.rotation_quaternion.copy()
            if b.name in prev:
                q.make_compatible(prev[b.name])
                b.rotation_quaternion=q
            prev[b.name]=q.copy()
            b.keyframe_insert(data_path='rotation_quaternion',frame=frame)
            if b.name.startswith('CTRL_Armor'):
                b.keyframe_insert(data_path='location',frame=frame)
        update()
    scene.frame_set(original)
    scene['look5_run_version']=1

if __name__=='__main__':
    import os
    apply(bpy.context.scene)
    dest=Path(os.environ['WANZHOU_REVIEW_SCENE'])
    dest.parent.mkdir(exist_ok=True,parents=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=True,compress=True)
    print('RUN_SCENE_SAVED',dest,flush=True)
