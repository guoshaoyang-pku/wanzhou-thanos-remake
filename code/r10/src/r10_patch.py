"""R10 timing/action patch. Usage:
  Blender -b blend/A?_src.blend --python src/r10_patch.py -- A1|A2|A3|A4 out.blend
Never writes the source blend. Frame convention: R10 scene frame 1 == first 4K source frame of the shot.
A1 4K f0-105 (106f), A2 f106-153 (48f), A3 f154-228 (75f), A4 f229-331 (103f).
See audit/LOR-TIMING.md for the source evidence behind each number.
"""
import bpy, sys, math
from mathutils import Matrix, Vector

shot, out = sys.argv[sys.argv.index('--') + 1:][:2]
S = bpy.context.scene


def fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action:
        return []
    res = []
    for l in ad.action.layers:
        for st in l.strips:
            cb = st.channelbag(ad.action_slot)
            if cb:
                res += list(cb.fcurves)
    return res


def all_action_fcurves():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    yield from cb.fcurves


def shift_all(off):
    for fc in all_action_fcurves():
        for k in fc.keyframe_points:
            k.co.x += off
            k.handle_left.x += off
            k.handle_right.x += off
        fc.update()


def key(idb, path, frame, value, index=-1):
    if index < 0:
        setattr(idb, path, value)
    else:
        v = list(getattr(idb, path)); v[index] = value; setattr(idb, path, v)
    idb.keyframe_insert(path, index=index, frame=frame)


def ease(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def piecewise(f, pts):
    """pts: [(frame, value)], smoothstep between."""
    if f <= pts[0][0]:
        return pts[0][1]
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f <= f1:
            return v0 + (v1 - v0) * ease((f - f0) / (f1 - f0))
    return pts[-1][1]


def add_delta_rot(ob, axis, pts, f0, f1):
    """Bake an additive delta_rotation_euler[axis] curve on top of whatever exists."""
    base = {}
    for f in range(f0, f1 + 1):
        S.frame_set(f); base[f] = ob.delta_rotation_euler[axis]
    for f in range(f0, f1 + 1):
        key(ob, 'delta_rotation_euler', f, base[f] + piecewise(f, pts), axis)


def shapekey_set(obname, block, pts):
    o = bpy.data.objects[obname]
    kb = o.data.shape_keys.key_blocks[block]
    for f, v in pts:
        kb.value = v
        kb.keyframe_insert('value', frame=f)


if shot == 'A1':
    # Old blend frames 1-84 == reference f24-107 == 4K f22-105. Add the 22 frames the VS card used to cover.
    shift_all(22)
    S.frame_start, S.frame_end = 1, 106
    head = bpy.data.objects['titan/head']
    # 4K f0-f9 (zoomed source check): face turned to screen-left, crown slightly to screen-left, chin a bit down,
    # closed-mouth sly smile; back to the old pose by f28. Axes checked by render: +x nod down, +y crown to
    # screen-right, +z face to screen-right.
    add_delta_rot(head, 2, [(1, -0.26), (9, -0.23), (20, -0.07), (28, 0.0)], 1, 28)
    add_delta_rot(head, 1, [(1, -0.10), (9, -0.09), (20, -0.03), (28, 0.0)], 1, 28)
    add_delta_rot(head, 0, [(1, 0.06), (9, 0.05), (28, 0.0)], 1, 28)
    for ob, blk in (('intro/upper teeth glimpse', 'Speech aperture'),
                    ('intro/lip aperture', 'Speech aperture'),
                    ('hero/head continuous manifold', 'Speech / lower jaw')):
        shapekey_set(ob, blk, [(1, 0.04), (18, 0.04), (23, 0.02)])
    # Source A1 is a forward lean that slowly comes up over the shot.
    titan = bpy.data.objects['titan']
    add_delta_rot(titan, 0, [(1, 0.16), (60, 0.13), (106, 0.05)], 1, 106)
    # Source A1: over the two lines the head travels from screen-left/low to centre/up, with stress nods.
    add_delta_rot(head, 2, [(28, 0.0), (50, 0.06), (75, 0.10), (106, 0.16)], 28, 106)
    add_delta_rot(head, 0, [(28, 0.0), (36, 0.07), (44, 0.0), (60, 0.06), (68, -0.02), (84, 0.06), (92, -0.04), (106, -0.06)], 28, 106)
    add_delta_rot(titan, 2, [(1, 0.0), (40, 0.03), (106, 0.07)], 1, 106)

elif shot == 'A2':
    # Timing already matches (48f). Distant Titan: source is crouched/hunched with planted sword, not upright.
    titan = bpy.data.objects['titan']
    titan.delta_rotation_euler[0] += 0.12
    titan.delta_location[2] -= 0.30

elif shot == 'A3':
    # Foreground entry must settle by shot+34 (4K f188) and then hold; old camera settled at +39.
    cam = S.camera
    remap = {12: 17, 27: 26, 40: 35}
    for idb in (cam, cam.data):
        for fc in fcurves(idb):
            for k in fc.keyframe_points:
                f = round(k.co.x)
                if f in remap:
                    d = remap[f] - k.co.x
                    k.co.x += d; k.handle_left.x += d; k.handle_right.x += d
            fc.update()
    for idb in (cam, cam.data):
        for fc in fcurves(idb):
            kp = {round(k.co.x): k for k in fc.keyframe_points}
            if 35 in kp:
                for f in (58, 75):
                    if f in kp:
                        kp[f].co.y = kp[35].co.y; kp[f].handle_left.y = kp[f].handle_right.y = kp[35].co.y
                kp[35].handle_left.y = kp[35].handle_right.y = kp[35].co.y
            fc.update()

elif shot == 'A4':
    titan = bpy.data.objects['titan']
    # Stronger lean-in peaking at shot f20 (4K f248 "没事"), upright by ~f50 (4K f278).
    add_delta_rot(titan, 0, [(1, 0.0), (12, 0.12), (20, 0.18), (32, 0.08), (48, 0.0)], 1, 103)
    add_delta_rot(titan, 1, [(1, 0.0), (12, -0.08), (20, -0.12), (34, -0.03), (50, 0.0)], 1, 103)
    # Camera: front-loaded orbit to camera-right (background moves screen-left) + push-in during the rise.
    cam = S.camera
    pivot = Vector((0.1, 0.0, 2.3))
    mats = {}
    for f in range(1, 104):
        S.frame_set(f)
        th = piecewise(f, [(1, 0.0), (10, 0.05), (20, 0.14), (30, 0.24), (55, 0.32), (103, 0.38)])
        push = piecewise(f, [(1, 0.0), (28, 0.0), (52, 0.12), (103, 0.14)])
        M = cam.matrix_world.copy()
        R = Matrix.Translation(pivot) @ Matrix.Rotation(th, 4, 'Z') @ Matrix.Translation(-pivot)
        M = R @ M
        loc = M.translation.copy(); loc = loc + (pivot - loc) * push
        M.translation = loc
        mats[f] = M
    for fc in list(fcurves(cam)):
        if fc.data_path in ('location', 'rotation_euler'):
            cam.animation_data.action.layers[0].strips[0].channelbag(cam.animation_data.action_slot).fcurves.remove(fc)
    prev = None
    for f in range(1, 104):
        M = mats[f]
        cam.location = M.translation
        e = M.to_euler(cam.rotation_mode, prev) if prev else M.to_euler(cam.rotation_mode)
        cam.rotation_euler = e; prev = e
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)

else:
    raise SystemExit('unknown shot ' + shot)

S.frame_set(S.frame_start)
bpy.ops.wm.save_as_mainfile(filepath=out, copy=False, compress=False)
print('R10_PATCH_OK', shot, out, S.frame_start, S.frame_end)
