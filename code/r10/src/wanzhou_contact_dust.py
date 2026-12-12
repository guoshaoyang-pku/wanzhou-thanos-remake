"""Short world-space scattering plumes and grit from measured sole contacts."""
import math
import random
import bpy
from mathutils import Matrix, Vector


def key(item, prop, f, value):
    setattr(item, prop, value)
    item.keyframe_insert(data_path=prop, frame=f)


def node(nt, kind, name):
    n=nt.nodes.new(kind)
    n.label=name
    return n


def dust_material(label, start, life, strength, seed):
    mat=bpy.data.materials.new(label)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    link=tree.links.new
    coords=node(tree,'ShaderNodeTexCoord','Container coordinates')
    distance=node(tree,'ShaderNodeVectorMath','Distance to puff centre')
    distance.operation='DISTANCE'
    distance.inputs[1].default_value=(.5,.5,.5)
    link(coords.outputs['Generated'],distance.inputs[0])
    border=node(tree,'ShaderNodeValToRGB','Feather to zero inside bounds')
    border.color_ramp.interpolation='EASE'
    for el,pos,val in zip(border.color_ramp.elements,(.12,.5),(1,0)):
        el.position=pos
        el.color=(val,val,val,1)
    link(distance.outputs['Value'],border.inputs[0])
    noise=node(tree,'ShaderNodeTexNoise','Advect coherent dust detail')
    noise.noise_dimensions='4D'
    noise.inputs['Scale'].default_value=4
    noise.inputs['Detail'].default_value=2.8
    noise.inputs['Roughness'].default_value=.63
    noise.inputs['Distortion'].default_value=.38
    link(coords.outputs['Generated'],noise.inputs['Vector'])
    key(noise.inputs['W'],'default_value',start,seed)
    key(noise.inputs['W'],'default_value',start+life,seed+.38)
    breakup=node(tree,'ShaderNodeValToRGB','Patchy density')
    for el,pos,val in zip(breakup.color_ramp.elements,(.29,.70),(0,1)):
        el.position=pos
        el.color=(val,val,val,1)
    link(noise.outputs['Fac'],breakup.inputs[0])
    shape=node(tree,'ShaderNodeMath','Soft three-dimensional profile')
    shape.operation='MULTIPLY'
    link(border.outputs[0],shape.inputs[0])
    link(breakup.outputs[0],shape.inputs[1])
    density=node(tree,'ShaderNodeMath','Contact pulse')
    density.operation='MULTIPLY'
    link(shape.outputs[0],density.inputs[0])
    for age,amp in [(0,0),(2,.72),(4,1),(8,.65),(life,0)]:
        key(density.inputs[1],'default_value',start+age,strength*amp)
    scatter=node(tree,'ShaderNodeVolumeScatter','Earth dust, no emission')
    scatter.inputs['Color'].default_value=(.47,.395,.31,1)
    scatter.inputs['Anisotropy'].default_value=.23
    link(density.outputs[0],scatter.inputs['Density'])
    link(scatter.outputs[0],node(tree,'ShaderNodeOutputMaterial','').inputs['Volume'])
    return mat


def visibility(obj, f, end):
    for t,hidden in [(f-1,True),(f,False),(end,False),(end+1,True)]:
        key(obj,'hide_render',t,hidden)


def burst(collection, name, contact, pos, heading, size, life):
    rng=random.Random(contact)
    axis=Vector((*heading,0)).normalized()
    side=Vector((-axis.y,axis.x,0))
    centre=Vector((*pos,.01))
    bed=bpy.data.materials.get('Look5 dry basalt') or bpy.data.materials.new('Look5 dry basalt')
    bed.diffuse_color=(.15,.12,.095,1)
    for j in range(5):
        start=contact+1+(j%3)
        mat=dust_material(name+' scattering '+str(j),start,life,6.5/size,rng.uniform(-6,6))
        bpy.ops.mesh.primitive_cube_add(size=2)
        puff=bpy.context.object
        puff.name=name+' puff '+str(j)
        for c in list(puff.users_collection):c.objects.unlink(puff)
        collection.objects.link(puff)
        puff.data.materials.append(mat)
        spread=axis*rng.uniform(.2,.62)+side*rng.uniform(-.58,.58)
        base=centre+spread*size*.20
        width=size*rng.uniform(.30,.59)
        h=width*rng.uniform(.29,.49)
        for age,grow,dist in [(0,.22,0),(4,.70,.34),(life,1.38,1)]:
            key(puff,'location',start+age,base+spread*dist*size+Vector((0,0,h*(.18+.63*dist))))
            key(puff,'scale',start+age,(width*grow,width*grow*.83,h*grow))
        visibility(puff,start,start+life)
    for j in range(8):
        start=contact+1+rng.randrange(3)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1)
        grit=bpy.context.object
        grit.name=name+' grit '+str(j)
        for c in list(grit.users_collection):c.objects.unlink(grit)
        collection.objects.link(grit)
        grit.data.materials.append(bed)
        radius=rng.uniform(.004,.012)*math.sqrt(size)
        grit.scale=(radius*1.4,radius,radius*.68)
        sideways=(axis*rng.uniform(.3,1.2)+side*rng.uniform(-.78,.78))*size
        vel=rng.uniform(.85,1.65)*math.sqrt(size)
        origin=centre+side*rng.uniform(-.075,.075)
        age=0
        while True:
            t=age/30
            h=vel*t-4.905*t*t
            key(grit,'location',start+age,origin+sideways*t+Vector((0,0,max(radius,h))))
            if h<0 and age>2:break
            age+=1
        visibility(grit,start,start+age)


def apply(scene, tag):
    events = {
        'SEG2': [('Lindverne landing',743,(-.535,-1.193),(.08,1),.94,15)],
        'SEG3': [('Titan heel strike',1385,(.282,1.854),(1,.20),1.18,16),
                 ('Lindverne sprint',1396,(.128,.663),(1,.18),.74,10),
                 ('Lindverne pivot',1403,(2.203,-.001),(-1,-.46),.84,13),
                 ('Lindverne landing',1479,(.395,.56),(.93,.36),.98,17)]}
    fx = bpy.data.collections.new(tag+' contact dust')
    scene.collection.children.link(fx)
    for entry in events[tag]:
        burst(fx,*entry)
    if tag == 'SEG3':
        # This shield is staged on its rim after the cut. The preceding SHIELD
        # scene owns the hand-held block, and the fallen character is independent.
        shield=scene.objects['武器_mesh']
        assert shield.parent and shield.parent.name=='武器_arm'
        # Render visibility animation on the inherited mesh could restore it.
        # A shot-specific excluded collection also suppresses cast shadows.
        for c in list(shield.users_collection):
            c.objects.unlink(shield)
        stored=bpy.data.collections.new('SEG3 stored ground shield')
        stored.hide_render=True
        stored.hide_viewport=True
        scene.collection.children.link(stored)
        stored.objects.link(shield)
        # She had been leaning on the removed shield, with even her lowest
        # vertex 12 cm above ground. Lay the full rig on its supported side.
        # The support plane was fitted on the evaluated f1384 character mesh.
        fallen=scene.objects['SB_DRACAENE']
        assert fallen.parent is None
        centre=Vector((-.45992,-.82841,.49773))
        support=Vector((-.276700,.201034,.939693)).normalized()
        level=support.rotation_difference(Vector((0,0,1))).to_matrix().to_4x4()
        rest=bpy.data.objects.new('SEG3 sideways ground contact',None)
        scene.collection.objects.link(rest)
        rest.matrix_world=Matrix.Translation(Vector((centre.x,centre.y,.1830))) @ level @ Matrix.Translation(-centre)
        fallen.parent=rest
    print('CONTACT_DUST_READY',tag,len(events[tag]),len(fx.objects))
