"""Hold the father's resting jaw throughout his silent throne reveal in SEG6."""
START, LAST = 3030, 3089
JAW = 'C_jaw_86_104'


def jaw_channels(scene):
    rig = scene.objects['FATHER_RIG']
    jaw = rig.pose.bones[JAW]
    anim = rig.animation_data
    path = jaw.path_from_id('rotation_quaternion')
    curves = {
        curve.array_index: curve
        for layer in anim.action.layers for strip in layer.strips
        for bag in strip.channelbags if bag.slot_handle == anim.action_slot_handle
        for curve in bag.fcurves if curve.data_path == path
    }
    assert set(curves) == {0, 1, 2, 3}
    return curves


def apply(scene):
    if scene.get('look9_father_silent_reaction'):
        return
    for curve in jaw_channels(scene).values():
        rest = curve.evaluate(START)
        assert abs(rest - curve.evaluate(LAST)) < 1e-6
        for key in curve.keyframe_points:
            if START <= key.co.x <= LAST:
                key.co.y = rest
                key.handle_left.y = rest
                key.handle_right.y = rest
        curve.update()
    scene['look9_father_silent_reaction'] = True
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
