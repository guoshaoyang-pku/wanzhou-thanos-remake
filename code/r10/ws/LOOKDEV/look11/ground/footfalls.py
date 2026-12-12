"""Loose shale and ground-hugging mineral dust from five evaluated sole contacts."""
import math
import random
from mathutils import Vector
import ground_support as fx
from ground import EVENTS, stones, key, linear


def shale_palette():
    mats=[]
    for suffix,c in [('outside',(.043,.035,.029)),('broken face',(.26,.181,.115)),
                     ('fresh edge',(.37,.29,.20))]:
        mat=fx.bpy.data.materials.new('Ground shale '+suffix)
        mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*c,1)
        p.inputs['Roughness'].default_value=.85
        mats.append(mat)
    return mats


def impact(col,event,mats):
    frame,end,xy,direction,power=event
    rng=random.Random(frame*211)
    axis=Vector((*direction,0)).normalized()
    scale=1.12 if frame==743 else (1.38 if frame in (1396,1403) else 1.65)
    count_power=1.32 if frame==1385 else 1.
    for idx,(r,angle,points) in enumerate(stones((frame,end,xy,direction,count_power))):
        ob=fx.primitive('Tumbling shale',False)
        col.objects.link(ob)
        for m in mats:ob.data.materials.append(m)
        for p in ob.data.polygons:p.material_index=rng.choices((0,1,2),(5,3,1))[0]
        size=r*scale
        ob.scale=(size*1.28,size*.68,size*.90)
        lag=points[0][0]-frame if idx==0 else 0.
        fx.visibility(ob,points[0][0]-lag,end)
        for t,p,spin in points:
            # Flakes leave the edge of the sole, and clear the inherited core plume.
            z=max(size*.93,(p[2]-r)*1.12+size*.93)
            key(ob,'location',t-lag,(p[0],p[1],z))
            key(ob,'rotation_euler',t-lag,(.27,spin,angle))
        if end-frame>=35:
            last=tuple(ob.location)
            key(ob,'location',max(end-5,points[-1][0]-lag),last)
            key(ob,'location',end,(last[0],last[1],-size*1.9))
        linear(ob)
    # Two small, overlapping lobes. The first hugs the sole, the second trails the skid.
    side=Vector((-axis.y,axis.x,0))
    for i,(delay,reach,width,height,strength) in enumerate([(0,.80,.44,.22,7.6),(1.5,1.30,.41,.15,5.3)]):
        if frame==743:
            reach*=.70;width*=.75;height*=.72;strength*=.48
        start=frame+delay;life=min(end-start,21+(4 if frame==1385 else 0))
        mist=fx.primitive('Settling silt',True)
        col.objects.link(mist)
        mat=fx.dust_material('Loose mineral dust',start,life,strength,frame*.017+i*.37)
        scatter=next(n for n in mat.node_tree.nodes if n.label=='Backlit sand')
        scatter.inputs['Emission Color'].default_value=(.52,.415,.32,1)
        fill=next(n for n in mat.node_tree.nodes if n.label=='Dust sky fill')
        fill.inputs[1].default_value=.18
        mist.data.materials.append(mat)
        fx.visibility(mist,start,start+life)
        mist.rotation_euler[2]=math.atan2(axis.y,axis.x)
        for t,s,d,z in [(0,.22,.08,.035),(.18,.80,.28,.082),(.48,1.,.55,.13),(1,1.48,1.,.16)]:
            p=Vector((*xy,z))+axis*(d*reach)+side*((-.13 if i else .10)*d)
            key(mist,'location',start+t*life,p)
            key(mist,'scale',start+t*life,(s*reach,s*width,s*height))

    if frame in (1385,1479):
        airy_dust(col,frame,xy,axis,side)


def airy_dust(col,frame,xy,axis,side):
    # At long view distances a ground-hugging plume is thinner than an EEVEE
    # froxel. Two soft scattering shells preserve its silhouette at the heel.
    import bmesh
    for i in range(2):
        start=frame+i*1.5
        life=16+i*3
        mat=fx.bpy.data.materials.new('Shale dust fringe')
        mat.use_nodes=True;mat.surface_render_method='BLENDED'
        if hasattr(mat,'use_transparency_overlap'):mat.use_transparency_overlap=False
        tree=mat.node_tree;tree.nodes.clear();n=tree.nodes.new;link=tree.links.new
        facing=n('ShaderNodeLayerWeight')
        soft=n('ShaderNodeValToRGB')
        for el,k,a in zip(soft.color_ramp.elements,(.15,.91),(1.,0.)):
            el.position=k;el.color=(a,a,a,1.)
        link(facing.outputs['Facing'],soft.inputs[0])
        noise=n('ShaderNodeTexNoise');noise.noise_dimensions='4D'
        noise.inputs['Scale'].default_value=3.3
        noise.inputs['Detail'].default_value=3.5
        noise.inputs['Distortion'].default_value=.42
        key(noise.inputs['W'],'default_value',start,frame*.013+i*.61)
        key(noise.inputs['W'],'default_value',start+life,frame*.013+i*.61+.42)
        breakup=n('ShaderNodeValToRGB')
        for el,k,a in zip(breakup.color_ramp.elements,(.29,.70),(0.,1.)):
            el.position=k;el.color=(a,a,a,1.)
        link(noise.outputs['Fac'],breakup.inputs[0])
        patch=n('ShaderNodeMath');patch.operation='MULTIPLY'
        link(soft.outputs[0],patch.inputs[0]);link(breakup.outputs[0],patch.inputs[1])
        fade=n('ShaderNodeMath');fade.operation='MULTIPLY';link(patch.outputs[0],fade.inputs[0])
        for d,w in [(0,0),(1.5,.36),(4,.58),(8,.41),(life,0)]:key(fade.inputs[1],'default_value',start+d,w)
        trans=n('ShaderNodeBsdfTransparent')
        sky=n('ShaderNodeEmission');sky.inputs[0].default_value=(.31,.245,.177,1.);sky.inputs[1].default_value=1.0
        mix=n('ShaderNodeMixShader');link(fade.outputs[0],mix.inputs[0]);link(trans.outputs[0],mix.inputs[1]);link(sky.outputs[0],mix.inputs[2])
        link(mix.outputs[0],n('ShaderNodeOutputMaterial').inputs['Surface'])
        mesh=fx.bpy.data.meshes.new('Dust scattering shell')
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1.);bm.to_mesh(mesh);bm.free()
        ob=fx.bpy.data.objects.new('Heel dust fringe',mesh)
        for poly in mesh.polygons:poly.use_smooth=True
        col.objects.link(ob);ob.visible_shadow=False;ob.data.materials.append(mat)
        fx.visibility(ob,start,start+life)
        ob.rotation_euler[2]=math.atan2(axis.y,axis.x)+(.28 if i else -.20)
        for u,extent,d in [(0,.1,.09),(.20,.56,.29),(.50,.82,.57),(1,1.08,.99)]:
            p=Vector((*xy,.055+u*.13))+axis*(d*(1.26 if i else .87))+side*d*(.22 if i else -.24)
            key(ob,'location',start+u*life,p)
            key(ob,'scale',start+u*life,(extent*(.97 if i else .79),extent*.43,extent*(.25 if i else .32)))


def apply(scene):
    if scene.get('look11_shale_steps'):return
    tag={730:'SEG2',1384:'SEG3'}[scene.frame_start]
    col=fx.bpy.data.collections.new('Look11 foot impacts')
    scene.collection.children.link(col)
    mats=shale_palette()
    for event in EVENTS[tag]:impact(col,event,mats)
    scene['look11_shale_steps']=tag
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
