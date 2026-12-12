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

