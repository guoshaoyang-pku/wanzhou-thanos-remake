"""Keep every frame outside an edit window bit-identical: record the evaluated value of every channel we will key at every
integer frame of the scene, then (after editing) key those recorded values at every frame outside the window. Rendering only
samples integer frames, so the edit cannot leak through Bezier handles or new F-curves' extrapolation."""
import bpy
def channels_of(owners, props=('location', 'rotation_quaternion', 'scale')):
    return [(o, p) for o in owners for p in props]
def record(chs, frames):
    s = bpy.context.scene; rec = {}
    for f in frames:
        s.frame_set(f)
        rec[f] = [tuple(getattr(o, p)) for o, p in chs]
    return rec
def restore(chs, rec, frames):
    s = bpy.context.scene
    for f in frames:
        for (o, p), v in zip(chs, rec[f]):
            setattr(o, p, v); o.keyframe_insert(p, frame=f)
