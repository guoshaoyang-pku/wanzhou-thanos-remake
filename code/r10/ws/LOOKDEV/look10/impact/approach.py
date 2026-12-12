"""Keep the background duel in its own setup during the low boot reveal."""
from math import radians, sin, pi
from mathutils import Quaternion

FIRST = 2799
LAST = 2887
CUT = 2888


def _smooth(t, start, finish):
    u = max(0., min(1., (t - start) / (finish - start)))
    return u * u * (3. - 2. * u)


def _channels(obj, prop):
    action = obj.id_data.animation_data.action
    data_path = obj.path_from_id(prop)
    return sorted((c for c in action.fcurves if c.data_path == data_path),
                  key=lambda c: c.array_index)


def _add(curves, frame, values, hold=False):
    assert len(curves) == len(values)
    for curve, value in zip(curves, values):
        point = curve.keyframe_points.insert(frame, value, options={'FAST'})
        point.interpolation = 'CONSTANT' if hold else 'LINEAR'


def apply(scene):
    lind = scene.objects['SB_LINDVERNE']
    titan = scene.objects['TITAN_ROOT']
    rig = scene.objects['林德薇恩_arm']
    right = rig.pose.bones['右足ＩＫ']
    center = rig.pose.bones['センター']
    skull = rig.pose.bones['頭']
    chest = rig.pose.bones['上半身2']
    changes = []
    # The next shot stages the hero at its own origin, and parks Titan off set.
    # A held outgoing root keeps both spatial moves on that cut.
    for actor in (lind, titan):
        for prop in ('location', 'rotation_quaternion'):
            curves = _channels(actor, prop)
            first = [c.evaluate(FIRST) for c in curves]
            _add(curves, LAST, first, hold=True)
            changes.extend(curves)

    head_channels = _channels(skull, 'rotation_quaternion')
    chest_channels = _channels(chest, 'rotation_quaternion')
    channels = {bone.name: _channels(bone, 'location') for bone in (right, center)}
    # Read the unedited incoming and outgoing values first. These tracks are
    # linear and have no intervening keys in the frozen SEG5 camera setup.
    head_pose = Quaternion([c.evaluate(FIRST) for c in head_channels])
    chest_pose = Quaternion([c.evaluate(FIRST) for c in chest_channels])
    changes.extend(head_channels + chest_channels)
    for c in channels.values():
        changes.extend(c)

    for frame in range(FIRST, LAST + 1):
        # The near (right) foot makes one small testing step after the first
        # foreground footfall. The left ankle stays planted throughout.
        step = _smooth(frame, 2817, 2843)
        lift = sin(pi * step)
        weight = _smooth(frame, 2822, 2855)
        prep = _smooth(frame, 2809, 2821) * (1. - _smooth(frame, 2821, 2843))
        # The rig faces +X in world; its local X is world +Y.
        _add(channels[right.name], frame, (-.21 * step, -.055 * step, .055 * lift), frame == LAST)
        # Center rest axes are local X, -Z, Y. The center bone moves while
        # both ground-space IK chains stay independent of its translation.
        _add(channels[center.name], frame, (.028 * prep - .087 * weight,
                                            .015 * prep + .022 * lift + .025 * weight,
                                            .017 * weight), frame == LAST)
        notice = _smooth(frame, 2803, 2838)
        glance = _smooth(frame, 2810, 2834)
        settle = _smooth(frame, 2847, 2871)
        head = head_pose @ Quaternion((0, 1, 0), radians(-24 * notice + 3 * settle))
        head = head @ Quaternion((1, 0, 0), radians(4.5 * glance - 2.0 * settle))
        chest_rotation = chest_pose @ Quaternion((0, 1, 0), radians(-9 * weight))
        _add(head_channels, frame, head, frame == LAST)
        _add(chest_channels, frame, chest_rotation, frame == LAST)

    for curve in changes:
        curve.update()
