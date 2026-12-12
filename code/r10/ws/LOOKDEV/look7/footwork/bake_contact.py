"""Bake the two boot controls and ankle orientations on the evaluated SEG3 rig."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

scene = bpy.context.scene
rig = scene.objects['TITAN_RIG']
body = scene.objects['TITAN.body']
directory = Path(__file__).resolve().parent
scene.frame_set(1407)
update = bpy.context.view_layer.update
feet = {}
for side in 'lr':
    names = {g.index for g in body.vertex_groups if g.name.startswith(('foot_'+side+'_', 'ball_'+side+'_'))}
    indices = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in names) > .55]
    foot = next(p for p in rig.pose.bones if p.name.startswith('foot_'+side+'_'))
    control = rig.pose.bones['CTRL_Foot_IK.'+side.upper()]
    feet[side] = (foot, control, indices)

def time_at(frame):
    scene.frame_set(math.floor(frame), subframe=frame % 1)

def sole(side):
    e = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    points = [e.matrix_world @ e.data.vertices[i].co for i in feet[side][2]]
    return min(v.z for v in points)

def smooth(x):
    x = max(0., min(x, 1.))
    return x*x*(3-2*x)

def sample_anchor(side, frame):
    time_at(frame)
    foot, ctrl, _ = feet[side]
    origin = rig.matrix_world @ ctrl.head
    orient = rig.matrix_world.to_quaternion() @ foot.bone.matrix_local.to_quaternion()
    return (origin, orient)

anchors = {'l': (sample_anchor('l',1410), sample_anchor('l',1427)),
           'r': (sample_anchor('r',1409), sample_anchor('r',1430))}
beats = {'l': (1410.,1417.5,.125), 'r': (1417.5,1427.,.145)}
keys = {}
metrics = []
previous = {}
for tick in range(2814,2866):
    frame = tick/2.
    time_at(min(frame,1432.))
    update()
    root_q = rig.matrix_world.to_quaternion()
    row = {}
    for side in 'lr':
        foot, ctrl, _ = feet[side]
        f0, f1, height = beats[side]
        entry = smooth((frame-1407.)/3.5)
        phase = min(1.,max(0., (frame-f0)/(f1-f0)))
        travel = smooth(phase)
        lift = height * math.sin(math.pi*phase)**1.5
        (a, qa), (b, qb) = anchors[side]
        native_ctrl = rig.matrix_world @ ctrl.head
        native_q = root_q @ foot.matrix.to_quaternion()
        native_floor = sole(side)
        target = native_ctrl.lerp(a.lerp(b,travel),entry)
        # Measured rest ankle-to-sole height is ~21 cm. Set it first, then
        # refine against the actual deformed shoe; the two soles differ.
        target.z = (1-entry)*native_ctrl.z + entry*(.21+lift)
        target_q = native_q.slerp(qa.slerp(qb,travel),entry)
        desired_gap = (1-entry)*native_floor + entry*(.002+lift)
        for iteration in range(3):
            m = ctrl.matrix.copy()
            m.translation = rig.matrix_world.inverted() @ target
            ctrl.matrix = m
            update()
            pose = (root_q.inverted() @ target_q).to_matrix().to_4x4()
            pose.translation = foot.head
            foot.matrix = pose
            update()
            err = desired_gap-sole(side)
            if abs(err) < .0008:break
            target.z += err
        q=foot.rotation_quaternion.copy()
        if side in previous: q.make_compatible(previous[side])
        previous[side]=q.copy()
        row[side]=[list(ctrl.location),list(q)]
        ankle = rig.matrix_world @ foot.head
        metrics.append(dict(t=frame,side=side,old=round(native_floor,5),new=round(sole(side),5),
                            goal=round(desired_gap,5),ankle=[round(x,5) for x in ankle],
                            target=[round(x,5) for x in target]))
    keys[str(tick)] = row
(directory/'footwork_keys.json').write_text(json.dumps(keys,separators=(',',':')))
(directory/'calibration.json').write_text(json.dumps(metrics,indent=1))
print('BOOT_CONTACT_BAKED',len(keys), max(abs(m['goal']-m['new']) for m in metrics),flush=True)
