"""Run in the frozen SEG5 scene, with the delivery renderer's cut_guard on PYTHONPATH."""
from math import dist
from pathlib import Path
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from approach import apply
from cut_guard import apply as hold_at_cut


def track(scene):
    rig = scene.objects['林德薇恩_arm']
    pelvis = rig.pose.bones['腰']
    head = rig.pose.bones['頭']
    planted = rig.pose.bones['左足首']
    stepping = rig.pose.bones['右足首']
    result = {}
    for tick in range(5595, 5779):
        scene.frame_set(tick // 2, subframe=(tick % 2) * .5)
        cam = scene.camera
        def xyz(bone):
            return rig.matrix_world @ bone.head
        head_uv = world_to_camera_view(scene, cam, xyz(head))
        ankle_uv = world_to_camera_view(scene, cam, xyz(planted))
        result[tick] = dict(pelvis=tuple(xyz(pelvis)), head=tuple(xyz(head)),
                            planted=tuple(xyz(planted)), stepping=tuple(xyz(stepping)),
                            size=head_uv.y-ankle_uv.y, depth=head_uv.z,
                            camera=(cam.name, tuple(cam.matrix_world.translation),
                                    tuple(cam.matrix_world.to_quaternion()), cam.data.lens))
    return result


def measure(rows):
    a, b = rows[5598], rows[5774]
    return dict(
        hip_peak_speed_mps=max(60 * dist(rows[t]['pelvis'], rows[t-1]['pelvis'])
                                for t in range(5599, 5775)),
        depth_at_open_m=a['depth'], depth_on_last_integer_m=b['depth'],
        hip_net_advance_m=a['pelvis'][1]-b['pelvis'][1],
        projected_head_to_ankle_percent_at_93_87s=100*rows[5632]['size'],
        projected_head_to_ankle_percent_at_95_73s=100*rows[5744]['size'],
        plant_ankle_excursion_m=max(dist(rows[t]['planted'], a['planted']) for t in range(5598, 5775)),
        right_ankle_peak_height_above_stance_m=max(rows[t]['stepping'][2] for t in range(5598, 5775))-a['stepping'][2],
        right_ankle_end_height_delta_m=b['stepping'][2]-a['stepping'][2])


def same_pose(a, b):
    return all(dist(a[k], b[k]) < 1.e-5 for k in ('pelvis','head','planted','stepping'))


scene = bpy.context.scene
before = track(scene)
apply(scene)
hold_at_cut(scene, 2887)
after = track(scene)
result = {'before': measure(before), 'after': measure(after)}
result['isolation'] = dict(
    checked_ticks=[5595, 5778],
    unchanged_neighbors=all(same_pose(before[t], after[t]) for t in before if t < 5598 or t >= 5776),
    unchanged_camera_tracks=all(before[t]['camera'] == after[t]['camera'] for t in before),
    outgoing_pose_held_on_5775=same_pose(after[5774], after[5775]))
assert all(result['isolation'].values())
assert 0.05 < result['after']['hip_net_advance_m'] < .15
assert result['after']['hip_peak_speed_mps'] < .25
assert result['after']['plant_ankle_excursion_m'] < .001
assert abs(result['after']['right_ankle_end_height_delta_m']) < .001
(here/'validation.json').write_text(json.dumps(result, indent=2)+'\n')
