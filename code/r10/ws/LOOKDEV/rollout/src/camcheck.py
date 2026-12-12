# Blender -b ORIGINAL.blend --python camcheck.py -- LOOK.blend : compares active camera matrix/lens/shift on every frame
import bpy, sys, json
look = sys.argv[sys.argv.index('--') + 1]
def rec():
    s = bpy.context.scene; out = []
    for f in range(s.frame_start, s.frame_end + 1):
        s.frame_set(f); c = s.camera
        out.append((c.name, [round(x, 5) for r in c.matrix_world for x in r], round(c.data.lens, 4), round(c.data.shift_x, 5), round(c.data.shift_y, 5)))
    return out
a = rec()
bpy.ops.wm.open_mainfile(filepath=look, load_ui=False)
for o in bpy.data.objects:   # make the check cheap: skip render-only heavy modifiers
    for m in o.modifiers:
        if m.name == 'NPR_geo': m.show_viewport = False
b = rec()
bad = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
print('CAMCHECK ' + json.dumps(dict(look=look, frames=len(a), mismatched=len(bad), first=bad[:5])))
