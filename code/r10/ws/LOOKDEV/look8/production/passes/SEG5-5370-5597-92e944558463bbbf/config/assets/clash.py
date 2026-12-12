"""SEG5 shot 4. One articulated pose per key, with continuous quaternion signs."""
from pathlib import Path
import json

def apply(scene):
    if scene.get('look8_clash'):return
    path = Path(__file__).with_name('poses.json')
    if not path.exists():
        import bake
        data=bake.solve(scene)
        insert(scene,data)
        data=bake.fit(scene,data)
        path.write_text(json.dumps(data,ensure_ascii=False))
    else:
        data=json.loads(path.read_text())
    insert(scene,data)
    # Prevent half-frame drift into the next setup even for channels with a
    # small per-axis delta. The shot is rendered in its own Blender process.
    for name in ('TITAN_ROOT','TITAN_RIG','林德薇恩_arm','SB_LINDVERNE','TITAN_SWORD_GRIP'):
        obj=scene.objects[name]
        ad=obj.animation_data
        if not ad or not ad.action:continue
        for c in ad.action.fcurves:
            if c.mute or not c.data_path.endswith(('location','rotation_quaternion','rotation_euler','scale')):continue
            if abs(c.evaluate(2798.5)-c.evaluate(2798))>1e-7:
                k=c.keyframe_points.insert(2798,c.evaluate(2798),options={'FAST'})
                k.interpolation='CONSTANT'
                c.update()
    # The middle of the chest projects forward through the disc. Seat the
    # moving inlay at the end of the shaft, behind the two fixed rim surfaces.
    ring=scene.objects['SEG5 spinning ring / sword-local']
    leaves=[c for c in ring.children if c.name.startswith(('SEG5 petal','SEG5 vein'))]
    assert len(leaves)==8
    for part in leaves:
        part.location.x+=.058
    scene['look8_clash']=True
    scene.frame_set(2685)


def insert(scene,data):
    edited = {}
    for name,bone,prop,keys in data:
        obj=scene.objects[name]
        obj=obj.data if prop in ('lens','shift_x','shift_y') else obj
        if bone:obj=obj.pose.bones[bone]
        if prop=='rotation_quaternion':obj.rotation_mode='QUATERNION'
        for f,val in keys:
            setattr(obj,prop,val)
            obj.keyframe_insert(prop,frame=f)
        edited.setdefault(obj.id_data, set()).add(obj.path_from_id(prop))
    for obj,paths in edited.items():
        ad=obj.animation_data
        for layer in ad.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(ad.action_slot)
                if not bag:continue
                for c in bag.fcurves:
                    if c.data_path in paths:
                        for p in c.keyframe_points:
                            if 2685<=p.co.x<=2798:
                                p.interpolation='LINEAR' if p.co.x<2798 else 'CONSTANT'
                        c.update()
