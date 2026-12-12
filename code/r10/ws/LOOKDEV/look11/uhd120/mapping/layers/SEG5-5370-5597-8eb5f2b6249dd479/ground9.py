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
    for el,pos,val in zip(border.color_ramp.elements,(.092,.5),(1,0)):
        el.position=pos
        el.color=(val,val,val,1)
    link(distance.outputs['Value'],border.inputs[0])
    noise=node(tree,'ShaderNodeTexNoise','Advect coherent dust detail')
    noise.noise_dimensions='4D'
    noise.inputs['Scale'].default_value=5.7
    noise.inputs['Detail'].default_value=2.8
    noise.inputs['Roughness'].default_value=.63
    noise.inputs['Distortion'].default_value=.38
    link(coords.outputs['Generated'],noise.inputs['Vector'])
    key(noise.inputs['W'],'default_value',start,seed)
    key(noise.inputs['W'],'default_value',start+life,seed+.38)
    breakup=node(tree,'ShaderNodeValToRGB','Patchy density')
    for el,pos,val in zip(breakup.color_ramp.elements,(.34,.68),(0,1)):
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
    scatter=node(tree,'ShaderNodeVolumePrincipled','Backlit sand')
    # Model diffuse sky fill inside the plume. Modulate both scattering
    # and fill by the same density to keep the container invisible.
    fill=node(tree,'ShaderNodeMath','Dust sky fill')
    fill.operation='MULTIPLY'
    fill.inputs[1].default_value=.175
    link(density.outputs[0],fill.inputs[0])
    scatter.inputs['Emission Color'].default_value=(.67,.52,.39,1.)
    link(fill.outputs[0],scatter.inputs['Emission Strength'])
    scatter.inputs['Color'].default_value=(.47,.395,.31,1)
    scatter.inputs['Anisotropy'].default_value=.23
    link(density.outputs[0],scatter.inputs['Density'])
    link(scatter.outputs[0],node(tree,'ShaderNodeOutputMaterial','').inputs['Volume'])
    return mat


def visibility(obj, f, end):
    for t,hidden in [(f-1,True),(f,False),(end,False),(end+1,True)]:
        key(obj,'hide_render',t,hidden)


def primitive(name,box):
    import bmesh
    data=bpy.data.meshes.new(name)
    bm=bmesh.new()
    if box:bmesh.ops.create_cube(bm,size=2)
    else:bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.)
    bm.to_mesh(data)
    bm.free()
    return bpy.data.objects.new(name,data)


def burst(collection, name, contact, pos, heading, size, life):
    rng=random.Random(contact)
    axis=Vector((*heading,0)).normalized()
    side=Vector((-axis.y,axis.x,0))
    centre=Vector((*pos,.01))
    bed=bpy.data.materials.get('Look5 dry basalt') or bpy.data.materials.new('Look5 dry basalt')
    bed.diffuse_color=(.15,.12,.095,1)
    for j in range(5):
        start=contact+1+(j%3)
        mat=dust_material(name+' scattering '+str(j),start,life,8.4/size,rng.uniform(-6,6))
        puff=primitive(name,True)
        puff.name=name+' puff '+str(j)
        for c in list(puff.users_collection):c.objects.unlink(puff)
        collection.objects.link(puff)
        puff.data.materials.append(mat)
        puff.hide_render=False
        spread=axis*rng.uniform(.2,.62)+side*rng.uniform(-.58,.58)
        base=centre+spread*size*.30
        width=size*rng.uniform(.32,.59)
        h=width*rng.uniform(.41,.62)
        for age,grow,dist in [(0,.22,0),(4,.70,.34),(life,1.38,1)]:
            key(puff,'location',start+age,base+spread*dist*size*1.35+Vector((0,0,h*(.18+.63*dist))))
            key(puff,'scale',start+age,(width*grow,width*grow*.92,h*grow))
        visibility(puff,start,start+life)
    for j in range(14):
        start=contact+1+rng.randrange(3)
        grit=primitive(name,False)
        grit.name=name+' grit '+str(j)
        for c in list(grit.users_collection):c.objects.unlink(grit)
        collection.objects.link(grit)
        grit.data.materials.append(bed)
        radius=rng.uniform(.005,.020)*math.sqrt(size)
        grit.scale=(radius*1.3,radius,radius*.75)
        grit.rotation_euler=(rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-3,3))
        sideways=(axis*rng.uniform(.3,1.2)+side*rng.uniform(-.78,.78))*size
        vel=rng.uniform(1.2,1.97)*math.sqrt(size)
        origin=centre+side*rng.uniform(-.125,.125)
        age=0
        while True:
            t=age/30
            h=vel*t-4.905*t*t
            key(grit,'location',start+age,origin+sideways*t+Vector((0,0,max(radius,h))))
            if h<0 and age>2:break
            age+=1
        visibility(grit,start,start+age)


def apply(scene,contacts):
    collection=bpy.data.collections.new('S4 impact')
    scene.collection.children.link(collection)
    for name,frame,centre,direction,size,life in (
          ('Right shoulder',2735,(3.24,1.11),(.5,1),2.20,24),
          ('Armour',2735,(3.21,-.07),(1,-.43),2.12,24),
          ('Pelvis',2736,(2.18,.69),(-.45,1),1.51,17),
          ('Heel',2743,(.98,.82),(-1,.5),.92,14),
          ('Forearm',2747,(2.45,-.84),(-.4,-1),.85,10)):
        burst(collection,name,frame,centre,direction,size,life)
    pressure(collection,contacts)


def spark_material(name,color,energy):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    src=node(tree,'ShaderNodeEmission','Hot chip')
    src.inputs['Color'].default_value=(*color,1.)
    src.inputs['Strength'].default_value=energy
    tree.links.new(src.outputs[0],node(tree,'ShaderNodeOutputMaterial','').inputs['Surface'])
    return mat


def pressure(c,contacts):
    rng=random.Random(1010)
    steel=spark_material('Blue arc',(.26,.62,1.),6.0)
    amber=spark_material('Bronze fleck',(1.,.42,.09),4.1)
    light=bpy.data.lights.new('Cool bounce','POINT')
    light.color=(.28,.6,1.)
    light.shadow_soft_size=.205
    light.use_shadow=False
    light.use_custom_distance=True
    light.cutoff_distance=1.05
    lamp=bpy.data.objects.new('Cool bounce',light)
    c.objects.link(lamp)
    # Follow the closest point on the animated rim using a soft source
    # just in front of the armour. The energy swells during compression.
    from mathutils import Vector as V
    knots=[(0,31),(3,73),(7,24),(12,11),(17,34),(20,43),(24,22),(30,27),(35,58),
           (38,84),(39,41),(40,149),(41,121),(46,44),(51,111),(54,44),(58,19),(78,12),(96,5),(104,0)]
    for t,e in knots:key(light,'energy',2685+t,e)
    for i,p in enumerate(contacts):
        local=contacts[max(0,i-1):i+2]
        centre=sum((V(x) for x in local),V())/len(local)
        push=V((-.20,-.19,.01)).lerp(V((.05,-.20,.25)),max(0,min(1,(i-39)/12)))
        key(lamp,'location',2685+i,centre+push)
    for t,count,force in [(1,11,.84),(5,6,.6),(16,6,.75),(19,6,.55),(25,5,.65),
                          (32,7,.72),(37,8,.81),(40,24,1.38),(43,12,1.19),(47,10,.9),
                          (50,10,.91),(53,8,.89),(65,4,.59),(82,4,.59)]:
        for j in range(count):
            birth=t+rng.randrange(3)
            life=rng.randrange(4,10)
            start=2685+birth
            spark=primitive('Scuff',False)
            c.objects.link(spark)
            spark.data.materials.append(steel if rng.random()<.67 else amber)
            spark.rotation_mode='QUATERNION'
            spark.visible_shadow=False
            position=V(contacts[birth])+V((-.018,-.035,0))
            sign=-1 if j%3==1 else 1
            velocity=V((rng.uniform(-2.5,4.2),rng.uniform(-4.5,.4),rng.uniform(1.8,5.4)*sign))
            if birth>45:
                velocity=V((rng.uniform(1.4,5)*sign,rng.uniform(-3,2),rng.uniform(.1,3.1)))
            velocity*=force
            radius=rng.uniform(.0033,.0062)*force**.5
            for age in (0,1,life//2,life):
                sec=age/30
                v=velocity*math.exp(-2.1*sec)-V((0,0,sec*7))
                loc=position+velocity*((1-math.exp(-2.1*sec))/2.1)-V((0,0,3.5*sec**2))
                k=.03 if age in (0,life) else (1 if age==1 else .74)
                size=radius*k
                key(spark,'location',start+age,loc)
                key(spark,'rotation_quaternion',start+age,v.to_track_quat('Z','Y'))
                key(spark,'scale',start+age,(size,size,.0085*v.length*k))
            visibility(spark,start,start+life)
