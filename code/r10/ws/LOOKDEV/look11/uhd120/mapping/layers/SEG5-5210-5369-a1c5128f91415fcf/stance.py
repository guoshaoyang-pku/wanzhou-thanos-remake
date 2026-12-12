"""S3 planted opposition, authored on the signed Look10 sword contact."""
import json
from pathlib import Path

def insert(scene,records):
    paths={}
    for name,bone,prop,keys in records:
        ob=scene.objects[name]
        if bone:ob=ob.pose.bones[bone]
        elif prop in ('lens','shift_x','shift_y'):ob=ob.data
        if prop=='rotation_quaternion':ob.rotation_mode='QUATERNION'
        for f,v in keys:
            setattr(ob,prop,v);ob.keyframe_insert(prop,frame=f)
        paths.setdefault(ob.id_data,set()).add(ob.path_from_id(prop))
    for ob,group in paths.items():
        data=ob.animation_data
        for layer in data.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(data.action_slot)
                if not bag:continue
                for c in bag.fcurves:
                    if c.data_path not in group:continue
                    for key in c.keyframe_points:
                        if 2605<=key.co.x<=2684.5:key.interpolation='CONSTANT' if key.co.x==2684.5 else 'LINEAR'
                    c.update()
def apply(scene):
    if scene.get('look11_reverse_stance'):return
    assert scene.get('look10_reverse_press')
    insert(scene,json.loads(Path(__file__).with_name('stance.json').read_text()))
    scene['look11_reverse_stance']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
