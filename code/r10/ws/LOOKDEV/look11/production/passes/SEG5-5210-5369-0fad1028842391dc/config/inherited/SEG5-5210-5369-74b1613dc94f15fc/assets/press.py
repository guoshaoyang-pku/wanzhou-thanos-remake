"""SEG5 reverse clash: opposed arm chains, framed contact and short friction streaks."""
from pathlib import Path
import json
import math
import random

import bpy
from mathutils import Vector


def _contact_effect(scene, contact):
    rng=random.Random(2605)
    mat=bpy.data.materials.new('Look10 hot metal')
    mat.use_nodes=True
    mat.node_tree.nodes.clear()
    emit=mat.node_tree.nodes.new('ShaderNodeEmission')
    emit.inputs[0].default_value=(1.,.46,.115,1.)
    emit.inputs[1].default_value=6.
    out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(emit.outputs[0],out.inputs[0])
    coll=bpy.data.collections.new('Look10 contact sparks')
    scene.collection.children.link(coll)
    # The contact is between a cold ring and a metal edge. Each blade scrape
    # has a single short glint and a handful of tapered, separate flecks.
    light=bpy.data.lights.new('Look10 contact reflection','POINT')
    light.color=(1.,.53,.22)
    light.shadow_soft_size=.18
    light.use_shadow=False
    light.use_custom_distance=True
    light.cutoff_distance=.96
    lamp=bpy.data.objects.new(light.name,light)
    coll.objects.link(lamp)
    for f in (2604,2685):
        light.energy=0
        light.keyframe_insert('energy',frame=f)
    for start,count,energy in [(2616,3,17.),(2627,4,26.),(2645,3,18.),(2670,6,40.)]:
        origin=Vector(contact[start])
        lamp.location=origin+Vector((-.025,-.13,.065))
        lamp.keyframe_insert('location',frame=start)
        for dt,value in [(-1,0.),(0,energy),(1,.47*energy),(3,0.)]:
            light.energy=value
            light.keyframe_insert('energy',frame=start+dt)
        for j in range(count):
            delay=(j%3)*.34
            length=rng.uniform(.050,.132)
            width=rng.uniform(.0018,.0031)
            velocity=Vector((rng.uniform(-.62,.48),rng.uniform(-.70,-.24),rng.uniform(-.62,.90))).normalized()
            axis=velocity.orthogonal().normalized()*width
            side=velocity.cross(axis)
            points=[-velocity*length*.52,axis,side,-axis,-side,velocity*length*.48]
            faces=[(0,1,2),(0,2,3),(0,3,4),(0,4,1),(5,2,1),(5,3,2),(5,4,3),(5,1,4)]
            mesh=bpy.data.meshes.new('Look10 tapered hot fleck')
            mesh.from_pydata(points,[],faces);mesh.materials.append(mat)
            ob=bpy.data.objects.new(f'Look10 fleck {start}/{j}',mesh)
            coll.objects.link(ob);ob.visible_shadow=False
            speed=rng.uniform(.040,.065);duration=rng.uniform(2.0,4.4)
            offset=Vector((-.01,-.025,.01))
            for t,sz in [(-.14,0.),(0.,.35),(.72,1.),(duration,.0)]:
                el=max(t,0.)
                ob.location=origin+offset+velocity*(el*speed)-Vector((0,0,.004*el**2))
                ob.scale=(sz,)*3
                ob.keyframe_insert('location',frame=start+delay+t)
                ob.keyframe_insert('scale',frame=start+delay+t)
            for c in ob.animation_data.action.fcurves:
                for k in c.keyframe_points:k.interpolation='LINEAR'
    for c in light.animation_data.action.fcurves:
        for k in c.keyframe_points:k.interpolation='LINEAR'


def apply(scene):
    if scene.get('look10_reverse_press'):
        return
    assert scene.get('look8_lock')
    data=json.loads(Path(__file__).with_name('press.json').read_text())
    touched={}
    for name,bone,prop,keys in data['tracks']:
        ob=scene.objects[name]
        if prop in ('lens','shift_x','shift_y'):ob=ob.data
        if bone:ob=ob.pose.bones[bone]
        if prop=='rotation_quaternion':ob.rotation_mode='QUATERNION'
        for frame,value in keys:
            setattr(ob,prop,value)
            ob.keyframe_insert(prop,frame=frame)
        touched.setdefault(ob.id_data,set()).add(ob.path_from_id(prop))
    for ob,paths in touched.items():
        for curve in ob.animation_data.action.fcurves:
            if curve.data_path in paths:
                for key in curve.keyframe_points:
                    if 2605 <= key.co.x <= 2684:
                        key.interpolation='CONSTANT' if key.co.x==2684 else 'LINEAR'
                curve.update()
    _contact_effect(scene,{f:coords for f,coords,*_ in data['contact']})
    scene['look10_reverse_press']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
