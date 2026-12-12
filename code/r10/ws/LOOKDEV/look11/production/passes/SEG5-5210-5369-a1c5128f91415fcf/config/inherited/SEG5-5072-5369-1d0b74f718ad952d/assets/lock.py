"""SEG5 S2–S3. Keep the airborne disc in front of the moving contact surface."""
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
import json

def apply(scene):
    if scene.get('look8_lock'):return
    path=Path(__file__).with_name('lock.json')
    if not path.exists():
        import fit_lock
        path.write_text(json.dumps(fit_lock.solve(scene),ensure_ascii=False))
    records=json.loads(path.read_text())
    changed={}
    for name,key,keys in records:
        parts=name.split('::')
        ob=scene.objects[parts[0]]
        if len(parts)>1:ob=ob.pose.bones[parts[1]]
        if key in ('lens','shift_x','shift_y'):ob=ob.data
        if key=='rotation_quaternion':ob.rotation_mode='QUATERNION'
        for f,v in keys:
            setattr(ob,key,v)
            ob.keyframe_insert(key,frame=f)
        changed.setdefault(ob.id_data,set()).add(ob.path_from_id(key))
    for ob,paths in changed.items():
        for c in ob.animation_data.action.fcurves:
            if c.data_path in paths:
                for pt in c.keyframe_points:
                    if 2536<=pt.co.x<=2684:
                        pt.interpolation='CONSTANT' if pt.co.x in (2604,2684) else 'LINEAR'
                c.update()
    scene['look8_lock']=True
    scene.frame_set(2536)
