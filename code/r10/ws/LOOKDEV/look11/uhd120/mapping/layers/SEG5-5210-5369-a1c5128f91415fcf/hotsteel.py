"""SEG5 S3. Short tangential fans launched from the measured steel/rotor seam."""
import json
import math
from pathlib import Path
import random
from mathutils import Vector as V
import ground_support as fx
from ground import add_sparks, key, linear


def point_at(contacts,frame):
    k=math.floor(frame);a,b=contacts[str(k)],contacts[str(k+1)]
    p=V(a['point']).lerp(V(b['point']),frame-k)
    n=V(a['normal']).lerp(V(b['normal']),frame-k).normalized()
    eye=V(a['camera_dir']).lerp(V(b['camera_dir']),frame-k).normalized()
    return p,n,eye


def hot_fans(col,contacts):
    rng=random.Random(2605125)
    mat=fx.spark_material('Grinding iron, cooling', (1,1,1),5.6)
    nt=mat.node_tree;emit=next(n for n in nt.nodes if n.type=='EMISSION')
    info=nt.nodes.new('ShaderNodeObjectInfo')
    nt.links.new(info.outputs['Color'],emit.inputs[0])
    light=fx.bpy.data.lights.new('Heat reflected from steel','POINT')
    light.color=(1.,.285,.04);light.shadow_soft_size=.095;light.use_shadow=False
    light.use_custom_distance=True;light.cutoff_distance=.63
    lamp=fx.bpy.data.objects.new(light.name,light)
    col.objects.link(lamp)
    for f,count,energy in [(2616,16,17),(2627,20,23),(2645,15,16),(2670,27,32)]:
        point,n,eye=point_at(contacts,f)
        lamp.location=point+eye*.055
        lamp.keyframe_insert('location',frame=f)
        for dt,w in [(-.75,0),(0,.7),(.75,1.),(1.5,.44),(3,0)]:
            key(light,'energy',f+dt,w*energy*.60)
        for i in range(count):
            # Narrower downward ejection with rare ricochets up the blade.
            birth=f+rng.choice((0.,0.,.5,.5,1.,1.5,2.))
            origin,n,eye=point_at(contacts,birth)
            origin+=eye*.020+n*.005
            across=V((1,0,0));down=V((0,0,-1))
            side=rng.choices((-1,1),weights=(3,2))[0]
            v=(across*(rng.uniform(.22,.98)*side)+down*(rng.uniform(.38,1.15) if i%5 else -rng.uniform(.25,.84))+eye*rng.uniform(.13,.46)).normalized()
            v*=rng.uniform(3.8,7.4)
            width=rng.uniform(.0034,.0053)
            ob=fx.primitive('Hot outward spark',False);col.objects.link(ob)
            ob.visible_shadow=False;ob.data.materials.append(mat)
            ob.rotation_mode='QUATERNION'
            life=rng.uniform(4.8,8.3)
            fx.visibility(ob,birth,birth+life)
            gold=rng.uniform(.30,.62)
            for age,fac,c in [(0,.26,(1.,.74,.26)),(.48,1.,(1.,gold,.09)),(life*.46,.72,(1.,.28,.028)),(life*.78,.44,(.83,.12,.013)),(life,0.,(.32,.046,.007))]:
                t=age/30
                vel=v*math.exp(-3.6*t)+down*(9.81*t)
                p=origin+v*(1-math.exp(-3.6*t))/3.6+down*(4.905*t*t)
                key(ob,'location',birth+age,p)
                key(ob,'rotation_quaternion',birth+age,vel.to_track_quat('Z','Y'))
                key(ob,'scale',birth+age,(width*fac,width*fac,.0119*vel.length*fac))
                key(ob,'color',birth+age,(*c,1.))
            linear(ob)
    linear(lamp);linear(light)


def apply_with_contacts(scene,contacts):
    if scene.get('look11_hot_steel'):return
    assert scene.get('look10_reverse_press')
    col=fx.bpy.data.collections.new('Look11 steel friction')
    scene.collection.children.link(col)
    add_sparks(fx,col,contacts)
    hot_fans(col,contacts)
    scene['look11_hot_steel']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)


def apply(scene):
    contacts=json.loads(Path(__file__).with_name('press_metal.json').read_text())
    apply_with_contacts(scene,contacts)
