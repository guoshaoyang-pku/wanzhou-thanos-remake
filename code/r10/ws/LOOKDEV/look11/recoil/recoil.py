"""SEG4 C08. Apply the baked reaction to the airborne slash, preserving the next setup."""
import json
from pathlib import Path

def align_flash(scene):
    from mathutils import Vector
    def curves(data):
        a = data.animation_data
        if not a or not a.action:
            return []
        return [c for layer in a.action.layers for strip in layer.strips
                for bag in [strip.channelbag(a.action_slot)] if bag for c in bag.fcurves]
    def slide(data, delta, start, end, motion=None):
        for c in curves(data):
            dy = motion[c.array_index] if motion is not None and c.data_path == 'location' else 0.0
            for k in c.keyframe_points:
                if not start <= k.co.x <= end:
                    continue
                for v in (k.co,k.handle_left,k.handle_right):
                    v.x += delta
                    v.y += dy
            c.update()
    centre=Vector((1.0642,-.327,1.2292))
    scene.frame_set(2199)
    camera=scene.objects['SEG4_C08']
    old_forward=camera.matrix_world.to_quaternion() @ Vector((0,0,-1))
    old_disc=scene.objects['FX4 C08 hit 3 disc']
    origin=old_disc.matrix_world.translation+old_forward*.3
    offset=centre-origin
    materials=set()
    for obj in scene.objects:
        if not obj.name.startswith('FX4 C08 hit 3 '):
            continue
        slide(obj,5.5,2195,2210,offset)
        materials.update(slot.material for slot in obj.material_slots if slot.material)
    for mat in materials:
        if mat.use_nodes:
            slide(mat.node_tree,5.5,2195,2210)
    light=scene.objects['FX4 C08 light']
    slide(light.data,5.5,2199,2201)
    for f,w in ((2196,0),(2199,.10),(2203,.58),(2204.5,1),(2206,.78),(2209,0)):
        scene.frame_set(int(f),subframe=f%1)
        current=light.location.copy()
        light.location=current.lerp(centre,w)
        light.keyframe_insert('location',frame=f)

def apply(scene):
    if scene.get('look11_recoil'):return
    rig=scene.objects['TITAN_RIG']
    for bone in rig.pose.bones:
        if not bone.name.startswith('calf_'):continue
        for c in bone.constraints:
            if c.type!='IK':continue
            for t,mute in [(4355,False),(4356,True),(4461,True),(4462,False)]:
                c.mute=mute
                c.keyframe_insert(data_path='mute',frame=t/2)
    rows=json.loads(Path(__file__).with_name('recoil_keys.json').read_text())
    for obj_name,bone_name,prop,values in rows:
        actor=scene.objects[obj_name]
        item=actor.data if prop in ('shift_x','shift_y','lens','energy') else actor
        if bone_name:item=actor.pose.bones[bone_name]
        for tick,value in values:
            setattr(item,prop,value)
            item.keyframe_insert(data_path=prop,frame=tick/2)
        data=item.id_data
        animation=data.animation_data
        path=item.path_from_id(prop)
        lo=values[0][0]/2;hi=values[-1][0]/2
        for layer in animation.action.layers:
            for strip in layer.strips:
                bag=strip.channelbag(animation.action_slot)
                if not bag:continue
                for c in bag.fcurves:
                    if c.data_path!=path:continue
                    for key in c.keyframe_points:
                        if lo<=key.co.x<=hi:key.interpolation='CONSTANT' if key.co.x==hi else 'LINEAR'
                    c.update()
    align_flash(scene)
    scene['look11_recoil']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
