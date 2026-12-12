"""Groom the FATHER beard around the rigged lips, including the front of the chin."""
import math

import bmesh


def _smooth(lo, hi, x):
    t = max(0.0, min(1.0, (x - lo) / (hi - lo)))
    return t * t * (3.0 - 2.0 * t)


def _position(co):
    return tuple(round(n, 4) for n in co)


def apply(scene):
    beard = scene.objects.get('FATHER.hair.beard')
    if beard is None or beard.get('look8_lip_groom'):
        return
    face = scene.objects['FATHER.face']
    rig = scene.objects['FATHER_RIG']
    lip = rig.data.bones['C_lip_upper_mid_73_96'].head_local
    corner = rig.data.bones['L_lip_corner_75_98'].head_local
    assert beard.matrix_world == face.matrix_world == rig.matrix_world
    assert abs(lip.z - 194.447) < 0.02
    old_moustache = beard.data.attributes['moustache']
    old = {_position(v.co): old_moustache.data[v.index].value for v in beard.data.vertices}
    emitter = face.data.copy()
    emitter.name = 'Look8 FATHER beard emitter'
    bm = bmesh.new()
    bm.from_mesh(emitter)
    groom = bm.verts.layers.float.new('look8_strand_scale')
    skin_slot = next(i for i, mat in enumerate(face.data.materials) if 'Skin' in mat.name)
    for poly in list(bm.faces):
        if all(_position(v.co) in old for v in poly.verts):
            continue
        x, y, z = poly.calc_center_median()
        # Fill the former rectangular hole on the chin using the original weighted skin.
        if poly.material_index == skin_slot and abs(x - lip.x) < 6.6 and y < -3.2 and lip.z - 5.8 < z < lip.z + .2:
            continue
        bm.faces.remove(poly)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    half_width = abs(corner.x - lip.x)
    for vert in bm.verts:
        x, _, z = vert.co
        lateral = abs(x - lip.x)
        center = 1.0 - _smooth(half_width * .42, half_width * 1.22, lateral)
        line = lip.z + .14 * math.sin(min(1.0, lateral / half_width) * math.pi)
        taper = 1.0 - min(.85, (lateral / half_width) ** 2)
        if z >= line:
            # A strand grows down from its root. Taper its length to the upper lip.
            scale = min(1., max(0., (z - line - .40 * taper) / 1.85))
        else:
            # The lower lip is exposed; the groom resumes directly underneath.
            scale = _smooth(.45 * taper, 1.12 * taper, line - z)
        former = 1.0 + 1.3 * old.get(_position(vert.co), 0.0)
        vert[groom] = (1.0 - center) * former + center * scale
    bm.to_mesh(emitter)
    bm.free()
    emitter.update()
    beard.data = emitter
    mod = next(m for m in beard.modifiers if m.type == 'NODES')
    group = mod.node_group.copy()
    group.name = 'Look8 FATHER beard groom'
    mod.node_group = group
    inst = next(n for n in group.nodes if n.bl_idname == 'GeometryNodeInstanceOnPoints')
    random_scale = next(n for n in group.nodes if n.name == 'Random Value.001')
    weight = group.nodes.new('GeometryNodeInputNamedAttribute')
    weight.data_type = 'FLOAT'
    weight.inputs['Name'].default_value = 'look8_strand_scale'
    assert emitter.attributes.get('look8_strand_scale')
    mult = group.nodes.new('ShaderNodeMath')
    mult.operation = 'MULTIPLY'
    group.links.new(random_scale.outputs[1],mult.inputs[0])
    group.links.new(weight.outputs['Attribute'],mult.inputs[1])
    group.links.new(mult.outputs[0],inst.inputs['Scale'])
    beard['look8_lip_groom'] = True
