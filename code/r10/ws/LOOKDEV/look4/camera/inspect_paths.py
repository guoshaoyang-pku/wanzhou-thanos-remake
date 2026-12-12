"""Inspect the real animator channels, cut markers, modifiers and compositor for each archived look."""
import bpy, json, os, sys
from pathlib import Path

def curves(owner):
    ad = owner.animation_data
    if not ad or not ad.action:
        return []
    return [fc for layer in ad.action.layers for strip in layer.strips
            for bag in [strip.channelbag(ad.action_slot)] if bag for fc in bag.fcurves]

dst, *inputs = sys.argv[sys.argv.index('--')+1:]
all_files = {}
for path in inputs:
    if not os.path.isfile(path):
        continue
    bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
    scene = bpy.context.scene
    cameras = {m.camera for m in scene.timeline_markers if m.camera}
    if scene.camera: cameras.add(scene.camera)
    rows = []
    for cam in sorted(cameras, key=lambda o:o.name):
        r = {'name':cam.name,'parent':cam.parent.name if cam.parent else None,
             'constraints':[(c.name,c.type) for c in cam.constraints],
             'rotation_mode':cam.rotation_mode,'lens':cam.data.lens,'sensor':cam.data.sensor_width,
             'matrix_basis':[list(x) for x in cam.matrix_basis]}
        for owner, key in ((cam, 'object'),(cam.data,'data')):
            rs = []
            for fc in curves(owner):
                if fc.data_path not in ('location','rotation_euler','rotation_quaternion','lens','shift_x','shift_y','delta_rotation_euler','delta_location'):
                    continue
                rs.append(dict(path=fc.data_path,index=fc.array_index,keys=len(fc.keyframe_points),
                               modifiers=[m.type for m in fc.modifiers],
                               interp=sorted({k.interpolation for k in fc.keyframe_points}),
                               samples=[round(fc.evaluate(f),6) for f in range(scene.frame_start,scene.frame_end+1)]))
            r[key] = rs
        rows.append(r)
    nt=scene.node_tree
    all_files[Path(path).stem]={'range':[scene.frame_start,scene.frame_end],'markers':[(m.frame,m.camera.name if m.camera else None,m.name) for m in scene.timeline_markers if m.camera], 'cameras':rows,
          'comp_transform':[(n.name,n.bl_idname) for n in (nt.nodes if nt else []) if any(k in n.bl_idname for k in ('Transform','Translate','Rotate','MovieDistortion','Lensdist'))]}
Path(dst).write_text(json.dumps(all_files,ensure_ascii=False,separators=(',',':')))
print('CAMERA_AUDITED',list(all_files))
