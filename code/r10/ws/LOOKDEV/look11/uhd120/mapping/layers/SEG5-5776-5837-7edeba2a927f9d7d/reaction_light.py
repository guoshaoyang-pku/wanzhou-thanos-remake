"""Restore the face and shoulder highlight detail in SEG5's one-second reaction close-up."""
import bpy

START, NEXT_CUT = 2888, 2919
PORTRAIT_POWER = 1.80
SKIN_FACTOR = 0.73


def _shot_keys(socket):
    tree = socket.id_data
    ad = tree.animation_data
    path = socket.path_from_id("default_value")
    curves = [curve for layer in ad.action.layers for strip in layer.strips
              for bag in strip.channelbags if bag.slot_handle == ad.action_slot_handle
              for curve in bag.fcurves if curve.data_path == path]
    keys = {}
    for curve in curves:
        frames = {int(key.co.x): key for key in curve.keyframe_points}
        assert START in frames and NEXT_CUT in frames, path
        assert frames[START].interpolation == 'CONSTANT', path
        keys[curve.array_index] = (curve, frames[START])
    assert keys, path
    return keys


def _set(key_and_curve, value):
    curve, key = key_and_curve
    delta = value - key.co.y
    key.co.y = value
    key.handle_left.y += delta
    key.handle_right.y += delta
    curve.update()


def apply(scene):
    if scene.get("look7_reaction_light"):
        return
    group = bpy.data.node_groups['Wanzhou shot lighting']
    cdl = scene.node_tree.nodes['EPIC_cdl']
    skin = _shot_keys(group.nodes['Skin light'].outputs[0])[0]
    power = _shot_keys(cdl.inputs['Color Power'])
    slope = _shot_keys(cdl.inputs['Color Slope'])
    # Retain the calibrated midtone pivot as the steep highlight curve rolls back.
    for channel in range(3):
        old_power, old_slope = power[channel][1].co.y, slope[channel][1].co.y
        assert abs(old_power - 2.5) < 1e-5
        pivot = old_slope ** (1 / (1 / old_power - 1))
        _set(power[channel], PORTRAIT_POWER)
        _set(slope[channel], pivot ** (1 / PORTRAIT_POWER - 1))
    _set(skin, skin[1].co.y * SKIN_FACTOR)
    scene["look7_reaction_light"] = True
    scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
