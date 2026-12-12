"""Keep adjacent shot setups separate in a one-exposure Blender process.

Call with the outgoing *source* integer. Actions remain in source-time units
even when the production renderer remaps its 60 Hz ticks to source frames.
"""
from bisect import bisect_left


_TRANSFORMS = {'location', 'rotation_euler', 'rotation_quaternion', 'rotation_axis_angle', 'scale'}


def _performer(ob):
    if ob.type == 'ARMATURE':
        return True
    if ob.type not in {'EMPTY', 'MESH', 'CURVE'}:
        return False
    name = ob.name.casefold()
    if any(part in name for part in ('sb_', 'titan_root', 'sword', 'grip', 'weapon', 'hand_socket',
                                       'wrist socket', 'paper', 'teaser foot', '武器')):
        return True
    parent = ob.parent
    while parent is not None:
        if parent.type == 'ARMATURE':
            return True
        parent = parent.parent
    return False


def _curves(action, slot):
    if action.is_action_legacy:
        yield from action.fcurves
        return
    if not slot:
        return
    for layer in action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(slot)
            if bag:
                yield from bag.fcurves


def _point(points, time):
    i = bisect_left(points, time - 1e-4, key=lambda k: k.co.x)
    if i < len(points) and abs(points[i].co.x - time) < 1e-4:
        return points[i]
    return None


def _jump(curve, left, right, prop):
    # Only consider the single keyed interval that touches both sides of the
    # edit. Ordinary motions on either side provide its local scale.
    a, b = left.co.y, right.co.y
    if left.interpolation == 'CONSTANT':
        return False
    dt = right.co.x - left.co.x
    prev = abs(a - curve.evaluate(left.co.x - dt))
    nxt = abs(curve.evaluate(right.co.x + dt) - b)
    span = abs(b - a)
    floor = {'location': .02, 'rotation_euler': .045, 'rotation_quaternion': .035,
             'rotation_axis_angle': .045, 'scale': .025}.get(prop, .06)
    return span > floor and span > 3.5 * prev + 1e-5 and span > 2.1 * nxt + 1e-5


def _isolate_curves(action, slot, start, step, checked_pose):
    groups = {}
    for fc in _curves(action, slot):
        path = fc.data_path
        prop = path.rsplit('.', 1)[-1]
        if (prop not in _TRANSFORMS or fc.mute or not len(fc.keyframe_points)):
            continue
        left = _point(fc.keyframe_points, start)
        right = _point(fc.keyframe_points, start + step)
        if left is None or right is None:
            continue
        groups.setdefault(path, []).append((fc, left, _jump(fc, left, right, prop)))
    changed = []
    for path, items in groups.items():
        if path not in checked_pose and not any(jump for _, _, jump in items):
            continue
        # A rotation is one transform. Holding quaternion components separately
        # can invent a third orientation between the two authored setups.
        for fc, left, _ in items:
            if left.interpolation != 'CONSTANT':
                left.interpolation = 'CONSTANT'
                fc.update()
        changed.append(path)
    return changed


def apply(scene, original_frame_before_cut: int):
    result = {'held': {}, 'extended': {}}
    frame = int(original_frame_before_cut)
    for ob in scene.objects:
        ad = ob.animation_data
        if not ad or not _performer(ob):
            continue
        # In S22 the baked two-bone IK swings in opposite directions across
        # the cut. The individual bone curves look like normal high-speed
        # motion, but their composed sword grip rotates 103 degrees in half
        # a frame. Preserve just its outgoing arm pose in this setup.
        checked_pose = set()
        if frame == 795 and ob.name == 'TITAN_RIG' and 'SEG2 LIND sword right grip driver' in scene.objects:
            for bone in ('upperarm_r_67_61', 'lowerarm_r_64_62', 'hand_r_61_63'):
                checked_pose.add(f'pose.bones["{bone}"].rotation_quaternion')
        bindings = []
        if ad.action:
            bindings.append((ad.action, ad.action_slot, frame, 1.0))
        for track in ad.nla_tracks:
            if track.mute:
                continue
            for strip in track.strips:
                if strip.mute or strip.type != 'CLIP' or not strip.action:
                    continue
                if abs(strip.frame_end-frame) < 1e-4 and strip.extrapolation == 'NOTHING':
                    # Keep both ranges in step. Extending just the raw scene
                    # range wraps the old action endpoint to the first pose.
                    # This catalog's end clips use constant action extrapolation.
                    # Extending past their last key therefore holds the end pose.
                    scale = strip.scale
                    strip.action_frame_end += 0.5 / scale
                    strip.frame_end_raw = frame + 0.5
                    result['extended'].setdefault(ob.name, []).append(strip.name)
                if not strip.frame_start <= frame or frame+1 > strip.frame_end + 1e-4:
                    continue
                if strip.use_animated_time or strip.use_reverse or abs(strip.repeat-1) > 1e-5:
                    continue
                step = 1.0 / strip.scale
                begin = strip.action_frame_start + (frame-strip.frame_start)*step
                bindings.append((strip.action, strip.action_slot, begin, step))
        for action, slot, time, step in bindings:
            changed = _isolate_curves(action, slot, time, step, checked_pose)
            if changed:
                result['held'].setdefault(ob.name, []).extend(changed)
    return result
