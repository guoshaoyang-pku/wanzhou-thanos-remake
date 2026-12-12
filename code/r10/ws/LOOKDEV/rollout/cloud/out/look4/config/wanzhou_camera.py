"""Shot-specific camera timing for the R10 edit. All timecodes are native scene frames.

apply(scene, tag) leaves the active shot bindings, actor timing and lens/FOV unchanged
except when retiming an already animated lens together with its camera. Impact curves
are expressed as image displacement at 384-pixel width, with positive Y down.
"""
from bisect import bisect_right

import bpy
from mathutils import Quaternion

# Flatten the surplus reversals in these native camera moves, retaining their endpoints.
# SEG3 C2 is one original shot (1457–1583). Its auto-detected grading breaks at
# 1519 and 1526 fall inside this rapid, continuous dolly toward the heroine.
SMOOTH = {
    'SEG1': [('S1C tilt / orbit / whip', 434, 452, 3, .72)],
    'CLASH': [('C low wide follow', 609, 628, 2, .53)],
    'SEG3': [('SEG3 C2', 1515, 1534, 4, .94)],
    'SEG4': [('SEG4_C00', 1884, 1921, 3, .70)],
}

# Only these short locked inserts substitute a held camera sample. The source sword
# insert is still before contact and after the rebound; the shield shot follows the
# block for three frames and holds. Keep the original POV, subject and shot length.
TIMING = {
    'SEG2': [('S24 impact insert', ((836, 840.), (840, 840.3), (843, 842.0),
                                    (846, 845.1), (848, 846.1), (851, 846.25)))],
    'SHIELD': [('B04', ((1089, 1091.9), (1091, 1092.), (1093, 1094.2),
                        (1095, 1096.), (1097, 1096.15), (1100, 1096.25)))],
}

# Sparse shot-local offsets. Distant pressure waves barely move the horizon.
# The shield rush snaps once and holds its position before gradually releasing.
# Each interval starts and ends neutral, so the neighbouring shots keep their framing.
IMPULSES = {
    'CLASH': {
        'C low wide follow': [
            (605,0,0),(606,0,0),(607,5,-1.3),(608,5.2,-1.5),(610,-1.8,-2.2),
            (612,-3.5,-1.4),(615,-2,.6),(619,0,0),
            (670,0,0),(672,.8,-1),(673,2,-4.2),(674,1,-5.4),(675,-4,-4),
            (677,2.1,-.8),(679,.6,.3),(682,0,0),
        ],
    },
    'SEG2': {
        'S24 impact insert': [(839,0,0),(842,0,0),(843,-2,-1.8),(844,-2.7,-2.4),
                              (846,1.9,3.1),(847,3.2,4.5),(849,3.3,4.5),(851,2,3.2),(852,0,0)],
    },
    'SHIELD': {
        'B03': [(1018,0,0),(1019,0,0),(1020,-4.6,2.9),(1021,-3.7,2.4),
                (1023,1,-.7),(1026,0,0)],
        'B04': [(1090,0,0),(1091,0,0),(1092,1.3,-2.1),(1093,3,-5.2),
                (1095,3.4,-5.8),(1096,3.2,-5.8),(1100,3,-5.6),(1101,0,0)],
    },
    'SEG4': {
        'SEG4_C03': [(1977,0,0),(1979,.6,-.4),(1981,-.4,.25),(1983,-1,1.3),
                     (1985,.8,1.2),(1987,-.65,.4),(1989,-.6,-1),(1990,.9,-.05),
                     (1992,-.2,.25),(1995,0,0)],
        'SEG4_C08': [(2168,0,0),(2169,0,0),(2170,-.5,4),(2171,.4,6),
                     (2173,-1,2.7),(2174,2.2,1.7),(2175,11,-5.4),(2176,14.4,-8.3),
                     (2178,9,-5.2),(2182,0,0),(2185,0,0),(2186,.2,-6.4),
                     (2187,.1,-3),(2189,3.3,3.8),(2191,1,.2),(2193,-3.8,-1.5),
                     (2194,-8.7,-2.7),(2196,-13,-2),(2199,-6,-1),(2204,0,0)],
        'SEG4_C11': [(2330,0,0),(2331,0,0),(2332,22,2.5),(2333,22.2,2.5),
                     (2336,22.2,2.5),(2343,20.1,2.1),(2353,13,1.1),(2365,4,.4),(2376,0,0)],
        'SEG4_C12': [(2434,0,0),(2436,1.5,-2.5),(2437,2.4,-4.3),(2438,4,-13.8),
                     (2439,4.6,-14.5),(2441,4.7,-9.9),(2443,2.4,-2),(2444,1.2,4.3),
                     (2445,-.4,2.8),(2447,0,0)],
    },
    'SEG5': {
        'S3 2605 reverse lock': [(2635,0,0),(2636,.6,.4),(2637,-.7,-.9),(2639,0,0),
                                 (2641,0,0),(2642,-1,-1.1),(2643,-1.3,-1.2),(2646,0,0)],
    },
}


def _curves(owner, data_path):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    return sorted((fc for layer in ad.action.layers for strip in layer.strips
                   for bag in [strip.channelbag(ad.action_slot)] if bag
                   for fc in bag.fcurves if fc.data_path == data_path),
                  key=lambda fc: fc.array_index)


def _interpolate(points, t):
    idx = min(max(1, bisect_right([p[0] for p in points], t)), len(points)-1)
    a, b = points[idx-1], points[idx]
    u = max(0., min(1., (t-a[0])/(b[0]-a[0])))
    return tuple(p+(q-p)*u for p, q in zip(a[1:], b[1:]))


def _rewrite(curves, weights, quaternion=False):
    """Sample each slot before modifying it; never edits an unrelated slotted action."""
    if not curves:
        return
    changes = {}
    for frame, taps in weights.items():
        original = [fc.evaluate(frame) for fc in curves]
        vectors = [[fc.evaluate(time) for fc in curves] for time, _weight in taps]
        if quaternion:
            for v in vectors:
                if sum(a*b for a,b in zip(original, v)) < 0:
                    v[:] = [-x for x in v]
        value = [sum(v[i]*w for v, (_,w) in zip(vectors, taps)) for i in range(len(curves))]
        if quaternion:
            value = tuple(Quaternion(value).normalized())
        changes[frame] = value
    for i, fc in enumerate(curves):
        for frame, sampled in changes.items():
            point = fc.keyframe_points.insert(frame, sampled[i], options={'FAST'})
            point.interpolation = 'LINEAR'
        fc.update()


def _path(camera, weights):
    for path in ('location', 'rotation_euler', 'rotation_quaternion'):
        _rewrite(_curves(camera, path), weights, quaternion=(path=='rotation_quaternion'))
    _rewrite(_curves(camera.data, 'lens'), weights)


def _shift(camera, points):
    # In an offline 16:9 horizontal-fit camera Blender measures *both* shifts in
    # sensor widths. Increasing shift_x moves the picture left, shift_y moves it down.
    data = camera.data
    for i, path in enumerate(('shift_x','shift_y')):
        curves = _curves(data, path)
        frames = range(points[0][0], points[-1][0]+1)
        values = {f: (curves[0].evaluate(f) if curves else getattr(data, path)) for f in frames}
        for frame, base in values.items():
            dx,dy = _interpolate(points, frame)
            setattr(data, path, base+(-dx if i==0 else dy)/384.)
            data.keyframe_insert(path, frame=frame)
        curve = _curves(data, path)[0]
        for point in curve.keyframe_points:
            if points[0][0] <= point.co.x <= points[-1][0]:
                point.interpolation = 'LINEAR'
        curve.update()


def apply(scene, tag):
    if scene.get('wanzhou_look4_camera') == tag:
        return {'tag': tag, 'already_applied': True}
    changed = set()
    for name, first, last, radius, strength in SMOOTH.get(tag, []):
        weights = {}
        for f in range(first, last+1):
            # Keep pose and framing at both ends and never sample across an edit.
            r = min(radius, f-first, last-f)
            taps = [(f+i, strength*(r+1-abs(i))/(r+1)**2) for i in range(-r,r+1)]
            weights[f] = [(f,1-strength), *taps]
        _path(scene.objects[name],weights)
        changed.add(name)
    for name, knots in TIMING.get(tag, []):
        weights = {f:[(_interpolate(knots,f)[0],1.)] for f in range(knots[0][0],knots[-1][0]+1)}
        _path(scene.objects[name],weights)
        changed.add(name)
    for name, points in IMPULSES.get(tag, {}).items():
        _shift(scene.objects[name],points)
        changed.add(name)
    if changed:
        scene['wanzhou_look4_camera'] = tag
        scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    return {'tag':tag,'cameras':sorted(changed)}
