"""SEG3 low stance: lock the supporting boot as the other steps to take weight."""
import json
from pathlib import Path

import bpy


def apply(scene, keys_path=None):
    if scene.get('wanzhou_brace_step'):
        return
    if keys_path is None:
        keys_path = Path(__file__).with_name('footwork_keys.json')
        if not keys_path.is_file():
            keys_path = Path(__file__).resolve().parents[1]/'ws/LOOKDEV/look7/footwork/footwork_keys.json'
    keys = json.loads(Path(keys_path).read_text())
    rig = scene.objects['TITAN_RIG']
    curves = {}
    for side in 'lr':
        foot = next(p for p in rig.pose.bones if p.name.startswith('foot_'+side+'_'))
        ctrl = rig.pose.bones['CTRL_Foot_IK.'+side.upper()]
        curves[side] = ((ctrl, 'location'), (foot, 'rotation_quaternion'))
    # The preceding shot retains its last pose; every integer frame and every
    # actual intervening exposure in the brief weight transfer is keyed.
    paths = set()
    for tick, row in keys.items():
        frame = int(tick)/2
        for side, channels in curves.items():
            for (bone, prop), value in zip(channels,row[side]):
                setattr(bone,prop,value)
                bone.keyframe_insert(prop, frame=frame, group=bone.name)
                paths.add(bone.path_from_id(prop))
    ad = rig.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            if bag:
                for curve in bag.fcurves:
                    if curve.data_path in paths:
                        for key in curve.keyframe_points:
                            if 1407 <= key.co.x <= 1432.5:
                                key.interpolation='LINEAR'
                        curve.update()
    scene['wanzhou_brace_step']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
