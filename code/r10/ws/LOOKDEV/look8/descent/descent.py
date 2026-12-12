"""SEG3 C5. Bank through the descending dust and match the existing overhead at f1800."""
from math import atan2, sin, pi
from mathutils import Quaternion, Vector

def ease(x):
    u=max(0.,min(1.,x))
    return u*u*(3.-2.*u)

def veil(scene):
    # Fade out the billboard at the ground intersection. Preserve the cloud's
    # irregular alpha and the source hit timing. A dimmer centre reveals dust detail.
    mats={ob.active_material for ob in scene.objects if ob.name.startswith(
        ('FX3 landing cloud card ','FX3 landing dust bank '))}
    assert len(mats)==3
    for m in mats:
        nt=m.node_tree
        link=nt.links.new
        node=nt.nodes.new
        mix=next(n for n in nt.nodes if n.type=='MIX_SHADER')
        emission=next(n for n in nt.nodes if n.type=='EMISSION')
        opacity=mix.inputs[0].links[0].from_socket
        xyz=node('ShaderNodeSeparateXYZ')
        link(node('ShaderNodeNewGeometry').outputs['Position'],xyz.inputs[0])
        fade=node('ShaderNodeMapRange')
        fade.interpolation_type='SMOOTHERSTEP'
        fade.inputs[1].default_value=.05
        fade.inputs[2].default_value=2.3
        link(xyz.outputs['Z'],fade.inputs[0])
        product=node('ShaderNodeMath');product.operation='MULTIPLY'
        link(opacity,product.inputs[0]);link(fade.outputs[0],product.inputs[1])
        weight=node('ShaderNodeMath');weight.operation='MULTIPLY'
        link(product.outputs[0],weight.inputs[0]);link(weight.outputs[0],mix.inputs[0])
        power=emission.inputs['Strength'].default_value
        for f,a,k in ((1768,1,1),(1771,.65,.93),(1775,.39,.79),(1783,.26,.68),(1794,.18,.66)):
            for pin,v in [(weight.inputs[1],a),(emission.inputs['Strength'],power*k)]:
                pin.default_value=v
                pin.keyframe_insert('default_value',frame=f)

def occlude(scene):
    # Let the falling light disappear into airborne dust before it reaches the floor.
    root=scene.objects['SEG3 giant star spear']
    shaders={slot.material for part in [root,*root.children_recursive]
             if part.type=='MESH' for slot in part.material_slots if slot.material}
    for shader in shaders:
        if not shader.use_nodes:continue
        nt=shader.node_tree
        link=nt.links.new
        node=nt.nodes.new
        out=next((n.inputs['Surface'] for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not out or not out.is_linked:continue
        original=out.links[0].from_socket
        xyz=node('ShaderNodeSeparateXYZ')
        link(node('ShaderNodeNewGeometry').outputs['Position'],xyz.inputs[0])
        fade=node('ShaderNodeMapRange')
        fade.interpolation_type='SMOOTHERSTEP'
        fade.inputs[1].default_value=.55
        fade.inputs[2].default_value=4.15
        link(xyz.outputs['Z'],fade.inputs[0])
        mix=node('ShaderNodeMixShader')
        lift=node('ShaderNodeMath')
        lift.operation='MULTIPLY'
        link(fade.outputs[0],lift.inputs[0])
        for f,w in ((1773,1.),(1778,.61),(1782,0.)):
            lift.inputs[1].default_value=w
            lift.inputs[1].keyframe_insert('default_value',frame=f)
        link(lift.outputs[0],mix.inputs[0])
        link(node('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[1])
        link(original,mix.inputs[2])
        link(mix.outputs[0],out)


def apply(scene):
    if scene.get('look8_descent'):return
    c=scene.objects['SEG3 C5']
    frames=[]
    for f in range(1768,1801):
        scene.frame_set(f)
        frames.append((f,c.location.copy(),c.rotation_quaternion.normalized(),c.data.lens))
    start=frames[4][2]
    a0=2*atan2(start.z,start.w)
    end=frames[-1][2]
    a1=2*atan2(end.z,end.w)
    assert 2.5<a1-a0<3.1
    for f,loc,q,lens in frames:
        if f>=1772:
            u=(f-1772)/28.
            # Preserve optical direction, replace the old 3-frame roll with one
            # continuous bank. The shot continues rotating after the seam.
            a=a0+(a1-a0)*(u*u*(3-2*u)+.50*u*u*(u-1))
            q=q@Quaternion((0,0,1),a-2*atan2(q.z,q.w))
            shoulder=sin(pi*u)**2
            loc+=Vector((3.3,5.8,0))*shoulder
            # Hold the group beyond the left edge throughout the bank. Let it
            # enter from the top only once when the helicopter move settles.
            tangent=q@Vector((1,0,0))
            loc+=tangent*(6.6*ease((f-1772)/7)*(1-ease((f-1788)/10)))
            lens+=6*shoulder
        c.rotation_quaternion=q
        c.location=loc
        c.data.lens=lens
        for obj,k in ((c,'rotation_quaternion'),(c,'location'),(c.data,'lens')):
            obj.keyframe_insert(k,frame=f)
    for owner in (c,c.data):
        for fc in owner.animation_data.action.fcurves:
            if fc.data_path in ('rotation_quaternion','location','lens'):
                for key in fc.keyframe_points:
                    if 1768<=key.co.x<1800:key.interpolation='LINEAR'
                fc.update()
    # The old focus target briefly crosses the optical centre as the camera
    # overtakes it. Keep focus in the airborne dust until the ground is visible.
    dof=c.data.dof
    if dof.focus_object:
        target=dof.focus_object
        import bpy
        marks=[]
        for f in range(1768,1801):
            scene.frame_set(f)
            amount=ease((f-1768)/4)*(1-ease((f-1788)/12))
            old=target.matrix_world.translation.copy()
            pos=c.matrix_world.translation
            ray=c.matrix_world.to_quaternion()@Vector((0,0,-1))
            distance=max(4.,(pos.z-2)/max(.1,-ray.z))
            marks.append((f,old.lerp(pos+ray*distance,amount)))
        target=bpy.data.objects.new('C5 dust focus',None)
        scene.collection.objects.link(target)
        dof.focus_object=target
        for f,value in marks:
            target.location=value
            target.keyframe_insert('location',frame=f)
    veil(scene)
    occlude(scene)
    scene['look8_descent']=True
    scene.frame_set(1768)
