import bpy, sys
s = bpy.context.scene
print('SCENE', s.name, s.frame_start, s.frame_end, s.render.engine)
print('MARKERS', [(m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers])
for o in sorted(s.objects, key=lambda o: o.name):
    cs = [(c.type, c.name, getattr(c, 'target', None) and c.target.name, getattr(c, 'subtarget', '')) for c in o.constraints]
    print('OBJ', o.type, repr(o.name), 'parent=', o.parent and o.parent.name, o.parent_type, o.parent_bone, 'lib=', bool(o.library), 'ovr=', bool(o.override_library), 'hide_r=', o.hide_render, 'act=', o.animation_data and o.animation_data.action and o.animation_data.action.name, cs)
