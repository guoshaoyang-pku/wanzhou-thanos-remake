"""World-space fall and grounded hold. S4 and S5 use separate layouts."""
from pathlib import Path
import json
from mathutils import Quaternion as Q,Vector as V

def insert(s,records):
    changed={}
    for n,b,p,keys in records:
        obj=s.objects[n]
        if b:obj=obj.pose.bones[b]
        elif p in ('lens','shift_x','shift_y'):obj=obj.data
        if p=='rotation_quaternion':obj.rotation_mode='QUATERNION'
        for f,v in keys:
            setattr(obj,p,v)
            obj.keyframe_insert(p,frame=f)
        changed.setdefault(obj.id_data,{})[obj.path_from_id(p)]=(keys[0][0],keys[-1][0])
    for ob,props in changed.items():
        ad=ob.animation_data
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(ad.action_slot)
                if not bag:continue
                for c in bag.fcurves:
                    if c.data_path not in props:continue
                    lo,hi=props[c.data_path]
                    for pt in c.keyframe_points:
                        if lo<=pt.co.x<=hi:
                            pt.interpolation='CONSTANT' if pt.co.x in (2798,2887) else 'LINEAR'
                    c.update()

def mute_ik(s):
    t=s.objects['TITAN_RIG']
    for b in t.pose.bones:
        if b.name.startswith('calf_'):
            for c in b.constraints:
                if c.type=='IK':c.mute=True

def apply(scene):
    if scene.get('look10_fall'):return
    folder=Path(__file__).resolve().parent
    path=folder/'fall.json'
    if not path.is_file():
        from solve10 import solve
        data=solve(scene)
        path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
    else:
        data=json.loads(path.read_text())
    mute_ik(scene)
    first=bool(scene.get('look8_clash'))
    insert(scene,data['close' if first else 'far'])
    if first:
        import ground9
        ground9.apply(scene,data['contacts'])
        scene.objects['S4 2685 diagonal lunge'].data.dof.use_dof=False
    scene['look10_fall']=True
    scene.frame_set(2685 if first else 2799)
