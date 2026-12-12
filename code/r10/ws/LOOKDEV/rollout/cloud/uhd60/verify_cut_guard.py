"""Check the two original native frames and the real fractional exposure in Blender.

Run against one archived scene, passing the inclusive native render range after
`--`. Each CUTVERIFY line is one native cut boundary or scene endpoint.
"""
import json
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from cut_guard import _performer, apply


def snapshot(scene, time, objects, environment):
    scene.frame_set(math.floor(time), subframe=time % 1)
    graph = bpy.context.evaluated_depsgraph_get()

    def components(original, include_bones):
        obj = original.evaluated_get(graph)
        values = [float(obj.hide_render), *(v for row in obj.matrix_world for v in row)]
        if include_bones and obj.type == 'ARMATURE':
            for bone in obj.pose.bones:
                values.extend(v for row in bone.matrix for v in row)
        return values

    return ({o.name: components(o, True) for o in objects},
            {o.name: components(o, False) for o in environment})


def differences(a, b):
    result = {}
    for name, values in a.items():
        delta = max(abs(i-j) for i, j in zip(values, b[name]))
        if delta > 2e-5:
            result[name] = round(delta, 6)
    return result


def displacement(a, b):
    # The first component is hide_render. The following 16 are a row-major
    # 4x4 matrix, whose translation occupies the fourth column.
    return math.dist([a[i] for i in (4, 8, 12)], [b[i] for i in (4, 8, 12)])


def main():
    scene = bpy.context.scene
    lo, hi = map(int, sys.argv[sys.argv.index('--')+1:])
    cuts = sorted({hi} | {m.frame-1 for m in scene.timeline_markers if m.camera and lo < m.frame <= hi})
    objects = [o for o in scene.objects if _performer(o)]
    atmosphere = ('dust', 'fog', 'smoke')
    environment = [o for o in scene.objects if o.type in {'CAMERA', 'LIGHT'}
                   or any(token in o.name.lower() for token in atmosphere)]

    def at(frame):
        return snapshot(scene, frame, objects, environment)

    for frame in cuts:
        left, env_left = at(frame)
        half, env_half = at(frame+.5)
        right, _ = at(frame+1)
        changes = apply(scene, frame)
        new_left, _ = at(frame)
        new_half, new_env = at(frame+.5)
        new_right, _ = at(frame+1)

        translation, visibility = {}, {}
        for name in half:
            old = displacement(left[name], half[name])
            new = displacement(left[name], new_half[name])
            if old > .015 and abs(old-new) > .005:
                translation[name] = [round(old, 4), round(new, 4)]
            state = [int(values[name][0]) for values in (left, half, new_half, right)]
            if state[0] != state[1] or state[1] != state[2]:
                visibility[name] = state

        env_delta = differences(env_half, new_env)
        record = dict(
            held={o: len(paths) for o, paths in changes['held'].items()},
            extended=changes['extended'],
            changed=differences(half, new_half),
            integer_before=differences(left, new_left),
            integer_after=differences(right, new_right),
            camera_atmosphere_changes={name: v for name, v in env_delta.items()
                                       if scene.objects[name].type == 'CAMERA'
                                       or any(token in name.lower() for token in atmosphere)},
            moving_character_lights={name: v for name, v in env_delta.items()
                                     if scene.objects[name].type == 'LIGHT'},
            half_motion_actors=len(differences(new_left, new_half)),
            half_motion_fx=len(differences(env_left, new_env)),
            trans=translation,
            hide=visibility,
        )
        print('CUTVERIFY', frame, json.dumps(record, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
