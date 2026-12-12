"""SEG6 opening close-up. Follow the temple through the head turn, including the blink."""
import math
from mathutils import Matrix, Quaternion, Vector

FIRST, LAST = 2980, 3029


def _axes(forward, side):
    f = forward.normalized()
    normal = f.cross(side).normalized()
    return Matrix((f, normal.cross(f), normal)).transposed()


def _curves(obj):
    ad = obj.animation_data
    return [fc for layer in ad.action.layers for strip in layer.strips
            for bag in strip.channelbags if bag.slot_handle == ad.action_slot_handle
            for fc in bag.fcurves]


def _frame(camera):
    # Lens shifts preserve the camera path, the focal plane and the whip at the cut.
    found = set()
    for fc in _curves(camera.data):
        if fc.data_path not in ('lens', 'shift_x', 'shift_y'):
            continue
        found.add(fc.data_path)
        for key in fc.keyframe_points:
            delta = dict(lens=4, shift_x=-.043, shift_y=.151)[fc.data_path]
            key.co.y += delta
            key.handle_right.y += delta
            key.handle_left.y += delta
        fc.update()
    assert len(found) == 3


def _pose(f):
    # Wrist excursion on the hair, tilt and a small release of the elbow.
    keys = [(2980, -.002, -1.2, -.46), (2990, .006, -2.1, -.49),
            (2997, -.004, -2.8, -.50), (3005, .004, -3.2, -.48),
            (3011, -.005, -4.0, -.53), (3018, .003, -2.7, -.49),
            (3026, .001, -1.1, -.46), (3029, .000, -.6, -.44)]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= f <= b[0]:
            t = (f-a[0])/(b[0]-a[0])
            t = t*t*(3-2*t)
            return [x+(y-x)*t for x,y in zip(a[1:], b[1:])]


def apply(scene):
    if scene.get('look7_gesture'):
        return
    prior = scene.frame_current, scene.frame_subframe
    rig = scene.objects['德蕾琪娜_arm']
    bones = rig.pose.bones
    face = scene.objects['德蕾琪娜_mesh'].data.shape_keys.key_blocks
    scene.frame_set(3004)
    assert scene.camera.name == 'S1 2980 Dracaene CU'
    _frame(scene.camera)
    ref = (rig.matrix_world @ bones['頭'].matrix).inverted()
    channels = ('頭', '右腕', '右ひじ', '右手首')
    samples = []
    previous = {}
    # Solve from unmodified FK. Transport each child by its parent's motion
    # through the twist bones, retaining the original finger articulation.
    for f in range(FIRST, LAST+1):
        scene.frame_set(f)
        mw = rig.matrix_world
        def pos(name):
            return mw @ bones[name].head
        def rot(name):
            return (mw @ bones[name].matrix).to_quaternion()
        rub, tilt, yaw = _pose(f)
        lean = Quaternion((0, 1, 0), math.radians(tilt))
        head = mw @ bones['頭'].matrix
        turn = lean @ (head @ ref).to_quaternion()
        w = head.translation + turn @ (Vector((-.1395+.28*rub, .033, 1.216+rub))-ref.inverted().translation)
        shoulder = pos('右腕')
        arm, fore, hand = pos('右ひじ')-shoulder, pos('右手首')-pos('右ひじ'), pos('右手首')
        axis = w-shoulder
        d = axis.length
        axis.normalize()
        u, l = arm.length, fore.length
        assert abs(u-l) < d < u+l, f
        along = (u*u - l*l + d*d)/(2*d)
        pole = Vector((-.95, yaw, .0))
        side = (pole-axis*axis.dot(pole)).normalized()
        elbow = shoulder + along*axis + side*math.sqrt(u*u-along*along)
        swing = arm.rotation_difference(elbow-shoulder)
        bend = (swing @ fore).rotation_difference(w-elbow) @ swing
        current = _axes(pos('右中指１')-hand, pos('右人指１')-pos('右小指１'))
        target = _axes(Vector((.01, .17, .99)), Vector((-.48, 1, 0)))
        palm = turn @ (target @ current.transposed()).to_quaternion()
        pose = {}
        for name, delta in zip(channels, (lean, swing, swing.inverted() @ bend, bend.inverted() @ palm)):
            world = rot(name)
            q = bones[name].rotation_quaternion @ world.inverted() @ delta @ world
            q.normalize()
            if name in previous and previous[name].dot(q) < 0:
                q.negate()
            pose[name] = q
        previous = pose
        samples.append((f, pose))
    for f, pose in samples:
        for name, q in pose.items():
            bone = bones[name]
            bone.rotation_quaternion = q
            bone.keyframe_insert('rotation_quaternion', frame=f)
    for name, value in (('悲し', .34), ('口角下げ', .16)):
        for f, amount in ((FIRST, .50), (2995, .83), (3011, 1.), (3025, .65), (LAST, .50), (LAST+1, 0)):
            face[name].value = value*amount
            face[name].keyframe_insert('value', frame=f)
    scene['look7_gesture'] = True
    scene.frame_set(prior[0], subframe=prior[1])
