"""Small hot shavings on individual rotor bites between the four large bursts."""
import json
import math
from pathlib import Path
import random

from mathutils import Vector as V
import ground_support as fx
from ground import key, linear
import hotsteel

# Delivery ticks. The four existing large bursts need only a narrow seam accent.
BITES = ((5221,7),(5232,2),(5243,9),(5254,2),(5268,8),(5280,10),
         (5290,2),(5304,9),(5317,7),(5329,10),(5340,2),(5354,8),(5364,6))


def apply(scene):
    if scene.get('look11_tooth_pulses'):
        return
    assert scene.get('look11_hot_steel')
    col=fx.bpy.data.collections['Look11 steel friction']
    contacts=json.loads(Path(hotsteel.__file__).with_name('press_metal.json').read_text())
    mat=fx.spark_material('Freshly sheared steel', (1,1,1),4.6)
    emit=next(node for node in mat.node_tree.nodes if node.type=='EMISSION')
    obj=mat.node_tree.nodes.new('ShaderNodeObjectInfo')
    mat.node_tree.links.new(obj.outputs['Color'],emit.inputs['Color'])
    rng=random.Random(1105221)
    down=V((0,0,-1));across=V((1,0,0))
    for beat,(tick,count) in enumerate(BITES):
        for j in range(count):
            # Most fragments launch on the strike itself. Few trail one tick later.
            f=tick*.5+(0 if j<max(2,count//2) else rng.choice((0.,.5,1.)))
            p,n,eye=hotsteel.point_at(contacts,f)
            p+=eye*.015+n*.003
            kick=1 if beat%3!=1 else -1
            if j%4==3:kick*=-1
            if j<2:
                # Small contact accents ejected at the first bite, under the larger fans.
                v=(across*kick*rng.uniform(.2,.6)+down*.74+eye*.17).normalized()*rng.uniform(3.,4.2)
                width=rng.uniform(.0029,.0036);life=rng.uniform(2.,3.2)
            else:
                v=(across*kick*rng.uniform(.25,.96)+down*rng.uniform(-.22,1.18)+eye*rng.uniform(.15,.48)).normalized()*rng.uniform(3.6,6.3)
                width=rng.uniform(.0030,.0045);life=rng.uniform(3.4,6.2)
            life=min(life,2684.-f)
            ob=fx.primitive('Tooth shaving',False);col.objects.link(ob)
            ob.rotation_mode='QUATERNION';ob.visible_shadow=False;ob.data.materials.append(mat)
            ob['birth_tick']=int(f*2)
            fx.visibility(ob,f,f+life)
            warm=rng.uniform(.37,.55)
            for age,fac,c in [(0,.34,(1.,warm,.055)),(.42,1.,(1.,warm,.064)),
                              (.46*life,.70,(1.,.26,.022)),(.79*life,.36,(.79,.12,.012)),
                              (life,0.,(.24,.035,.004))]:
                t=age/30
                vel=v*math.exp(-4*t)+down*(9.81*t)
                key(ob,'location',f+age,p+v*(1-math.exp(-4*t))*.25+down*4.905*t*t)
                key(ob,'rotation_quaternion',f+age,vel.to_track_quat('Z','Y'))
                key(ob,'scale',f+age,(width*fac,width*fac,.0108*vel.length*fac))
                key(ob,'color',f+age,(*c,1.))
            linear(ob)
    scene['look11_tooth_pulses']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
