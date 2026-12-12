"""ROUND2 (look only: shorter grey beard, darker violet skin, eye flame wisps). Derive 灭建国 (father) from TITAN_rigged.blend (read-only input).
Blender -b TITAN/round2/TITAN_rigged.blend --python father_build.py -- out.blend
Hides armour shells/helmet, removes sword+QA cams/lights, resets pose to rest, adds:
 robe (copy of body skin, weights kept, pushed out, striped dark cloth), aged skin material
 (desaturated purple + procedural wrinkle bump), grey hair/brows/beard (particle hair on
 head-skinned emitters), purple emissive eyes. Everything parented under FATHER_ROOT / collection FATHER."""
import bpy, bmesh, sys, math
from mathutils import Vector as V
out = sys.argv[sys.argv.index('--') + 1]
D = bpy.data; s = bpy.context.scene
rig = D.objects['TITAN_RIG']; root = D.objects['TITAN_ROOT']

# 1. drop non-character objects (copy lists before deleting)
drop = [o for o in list(D.objects) if o.type in ('CAMERA', 'LIGHT')]
grip = D.objects.get('TITAN_SWORD_GRIP')
if grip: drop += [grip] + list(grip.children_recursive)
drop += [o for o in list(D.objects) if o.name == 'Icosphere']
for o in drop:
    if o.name in D.objects: D.objects.remove(o, do_unlink=True)
for n in ['TITAN.helmet', 'TITAN.shell.Abdomen', 'TITAN.shell.Chest', 'TITAN.shell.L', 'TITAN.shell.R', 'TITAN.cuff.L', 'TITAN.cuff.R']:
    o = D.objects.get(n)
    if o: D.objects.remove(o, do_unlink=True)   # not needed under robe; avoids pokes
# 2. rest pose, no constraints/animation on the rig
rig.animation_data_clear()
for pb in rig.pose.bones:
    for c in list(pb.constraints): pb.constraints.remove(c)
    pb.matrix_basis.identity(); pb.rotation_mode = 'QUATERNION'
bpy.context.view_layer.update()
root.name = 'FATHER_ROOT'; rig.name = 'FATHER_RIG'
for o in list(D.objects):
    if o.name.startswith('TITAN.'): o.name = 'FATHER.' + o.name[6:]
body = D.objects['FATHER.body']; face = D.objects['FATHER.face']; larm = D.objects['FATHER.left_bare_forearm']
M = rig.matrix_world
def bw(n): return M @ rig.data.bones[n].head_local
eyeR, eyeL = bw('R_eye_89_110'), bw('L_eye_92_113'); headp = bw('head_96_90'); jaw = bw('C_jaw_86_104')
print('REST eyes', eyeR, eyeL, 'head', headp)
eyez = (eyeR.z + eyeL.z) / 2; eyey = (eyeR.y + eyeL.y) / 2

def mat(name, col, rough=.7, emit=None, strength=0):
    m = D.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = strength
    m.diffuse_color = (*col, 1); return m

# 3. aged skin: desaturate + darken purple, wrinkle bump in object-generated space
def age(m):
    nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bc = p.inputs['Base Color']
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .90; hs.inputs['Value'].default_value = .55
    if bc.links: nt.links.new(bc.links[0].from_socket, hs.inputs['Color'])
    else: hs.inputs['Color'].default_value = bc.default_value
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MIX'; tint.inputs['Factor'].default_value = .35
    nt.links.new(hs.outputs['Color'], tint.inputs['A']); tint.inputs['B'].default_value = (.13, .08, .17, 1)
    nt.links.new(tint.outputs['Result'], bc)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 26; wave.inputs['Distortion'].default_value = 6; wave.inputs['Detail'].default_value = 3
    noi = nt.nodes.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 90
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector']); nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[2].default_value = 0
    nt.links.new(wave.outputs['Fac'], mx.inputs[0]); nt.links.new(noi.outputs['Fac'], mx.inputs[1])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = .35; bump.inputs['Distance'].default_value = .004
    nt.links.new(mx.outputs[0], bump.inputs['Height'])
    nin = p.inputs['Normal']
    if nin.links: nt.links.new(nin.links[0].from_socket, bump.inputs['Normal'])
    nt.links.new(bump.outputs['Normal'], nin)
    p.inputs['Roughness'].default_value = .62
done = set()
for o in (face, body, larm):
    for i, m in enumerate(o.data.materials):
        if m is None or 'bronze' in m.name or 'underlayer' in m.name: continue
        if m.name not in done:
            nm = m.copy(); nm.name = 'FATHER aged ' + m.name; age(nm); done.add(m.name); D.materials[nm.name]
        o.data.materials[i] = D.materials['FATHER aged ' + m.name]

inner = mat('FATHER inner dark cloth', (.012, .011, .02), .85)
for o in (body, larm):
    for i, m in enumerate(o.data.materials):
        if m and ('bronze' in m.name or 'underlayer' in m.name or m.name == 'Material.001'): o.data.materials[i] = inner
# helper: duplicate mesh keeping weights/modifiers, filter verts by predicate on REST world pos
def dup(src, name, keep):
    o = src.copy(); o.data = src.data.copy(); o.name = name
    for c in src.users_collection: c.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    mw = o.matrix_world
    dl = [v for v in bm.verts if not keep(v, mw @ v.co)]
    bmesh.ops.delete(bm, geom=dl, context='VERTS'); bm.to_mesh(o.data); bm.free()
    if o.data.shape_keys: o.shape_key_clear()
    for m in list(o.modifiers):
        if m.type not in ('ARMATURE',): o.modifiers.remove(m)
    return o
def wsum(o, v, prefixes):
    t = 0
    for g in v.groups:
        n = o.vertex_groups[g.group].name
        if n.startswith(prefixes): t += g.weight
    return t

HAND = ('hand_', 'index', 'middle', 'pinky', 'ring', 'thumb', 'weapon')
HEADG = ('head', 'neck_02', 'faceAttach', 'C_', 'L_', 'R_')
# 4. robe: body + left forearm minus hands/head/feet, pushed out along normals
parts = []
for src in (body, larm):
    me = src.data
    ok = set()
    for v in me.vertices:
        p = src.matrix_world @ v.co
        if wsum(src, v, HAND) < .25 and wsum(src, v, HEADG) < .3 and p.z > .55: ok.add(v.index)
    o = dup(src, 'FATHER.robe.' + src.name.split('.')[-1], lambda v, p, ok=ok: v.index in ok)
    parts.append(o)
robe = parts[0]
with bpy.context.temp_override(active_object=robe, selected_editable_objects=parts, selected_objects=parts):
    bpy.ops.object.join()
robe.data.materials.clear()
# displace BEFORE armature: loose fabric volume; solidify after
mods = list(robe.modifiers)
for m in mods: robe.modifiers.remove(m)
dsp = robe.modifiers.new('robe volume', 'DISPLACE'); dsp.strength = .06 / body.matrix_world.to_scale()[0]; dsp.mid_level = 0; dsp.direction = 'NORMAL'
sm = robe.modifiers.new('robe smooth', 'SMOOTH'); sm.factor = .8; sm.iterations = 6
arm = robe.modifiers.new('Armature', 'ARMATURE'); arm.object = rig
cs = robe.modifiers.new('robe settle', 'CORRECTIVE_SMOOTH'); cs.factor = .5; cs.iterations = 5
sol = robe.modifiers.new('robe thickness', 'SOLIDIFY'); sol.thickness = .012 / body.matrix_world.to_scale()[0]; sol.offset = 1
# robe material: deep navy wool with broad lilac bands along the arm axis (sleeves), collar trim
rm = D.materials.new('FATHER robe striped wool'); rm.use_nodes = True; nt = rm.node_tree; p = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(sep.outputs['X'], ab.inputs[0])
# bands every ~0.55 m along |x| (object units are cm-ish under root scale; use generated instead)
gsep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], gsep.inputs[0])
gx = nt.nodes.new('ShaderNodeMath'); gx.operation = 'SUBTRACT'; gx.inputs[1].default_value = .5; nt.links.new(gsep.outputs['X'], gx.inputs[0])
gab = nt.nodes.new('ShaderNodeMath'); gab.operation = 'ABSOLUTE'; nt.links.new(gx.outputs[0], gab.inputs[0])
sc = nt.nodes.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 9.0; nt.links.new(gab.outputs[0], sc.inputs[0])
fr = nt.nodes.new('ShaderNodeMath'); fr.operation = 'FRACT'; nt.links.new(sc.outputs[0], fr.inputs[0])
band = nt.nodes.new('ShaderNodeMapRange'); band.inputs['From Min'].default_value = .52; band.inputs['From Max'].default_value = .56; nt.links.new(fr.outputs[0], band.inputs['Value'])
arm_mask = nt.nodes.new('ShaderNodeMapRange'); arm_mask.inputs['From Min'].default_value = .22; arm_mask.inputs['From Max'].default_value = .24; nt.links.new(gab.outputs[0], arm_mask.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(band.outputs[0], mul.inputs[0]); nt.links.new(arm_mask.outputs[0], mul.inputs[1])
noi = nt.nodes.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 140; nt.links.new(tc.outputs['Object'], noi.inputs['Vector'])
c1 = nt.nodes.new('ShaderNodeMix'); c1.data_type = 'RGBA'; c1.inputs['A'].default_value = (.006, .006, .016, 1); c1.inputs['B'].default_value = (.22, .18, .34, 1)
nt.links.new(mul.outputs[0], c1.inputs['Factor']); nt.links.new(c1.outputs['Result'], p.inputs['Base Color'])
p.inputs['Roughness'].default_value = .9
p.inputs['Sheen Weight'].default_value = 0.0; p.inputs['Sheen Tint'].default_value = (.6, .55, .8, 1)
bmp = nt.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = .25; nt.links.new(noi.outputs['Fac'], bmp.inputs['Height']); nt.links.new(bmp.outputs['Normal'], p.inputs['Normal'])
robe.data.materials.append(rm)
for pl in robe.data.polygons: pl.material_index = 0; pl.use_smooth = True

# 5. hair emitters from the face mesh (rest pose), keep head weights so they follow head/jaw
fm_rest = face.matrix_world
def scalp(v, p): return p.z > eyez + .085 or (p.y > eyey + .16 and p.z > eyez - .05)
def brows(v, p): return eyez + .025 < p.z < eyez + .075 and p.y < eyey + .05 and abs(p.x - (eyeR.x+eyeL.x)/2) > .015
def beard(v, p):
    cx = (eyeR.x + eyeL.x) / 2
    lips = abs(p.x - cx) < .05 and eyez - .20 < p.z < eyez - .135 and p.y < eyey + .02
    return p.z < eyez - .10 and p.y < eyey + .15 and not lips
HM = {'scalp': mat('FATHER grey hair', (.30, .29, .31), .6), 'brows': mat('FATHER grey brows', (.16, .15, .17), .65),
      'beard': mat('FATHER grey beard', (.13, .12, .14), .7)}
hairmat = HM['scalp']
SC = face.matrix_world.to_scale()[0]   # object-local units per metre = 1/SC
def hair_group(name, length, density, radius, direc, mixf, jitter, keep_base=True, hm=None):
    g = D.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = g.nodes; L = g.links.new
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dist = N.new('GeometryNodeDistributePointsOnFaces'); dist.inputs['Density'].default_value = density * SC * SC
    L(gi.outputs[0], dist.inputs['Mesh'])
    cone = N.new('GeometryNodeMeshCone'); cone.inputs['Vertices'].default_value = 3
    cone.inputs['Radius Top'].default_value = radius * .15 / SC; cone.inputs['Radius Bottom'].default_value = radius / SC
    cone.inputs['Depth'].default_value = length / SC
    tr = N.new('GeometryNodeTransform'); tr.inputs['Translation'].default_value = (0, 0, length / SC / 2)
    L(cone.outputs['Mesh'], tr.inputs['Geometry'])
    rnd = N.new('FunctionNodeRandomValue'); rnd.data_type = 'FLOAT_VECTOR'
    rnd.inputs['Min'].default_value = (-jitter, -jitter, -jitter); rnd.inputs['Max'].default_value = (jitter, jitter, jitter)
    mix = N.new('ShaderNodeVectorMath'); mix.operation = 'SCALE'; mix.inputs['Scale'].default_value = mixf
    L(dist.outputs['Normal'], mix.inputs[0])
    add = N.new('ShaderNodeVectorMath'); add.operation = 'ADD'; add.inputs[1].default_value = face.matrix_world.to_3x3().normalized().inverted() @ V(direc)  # world dir -> object local
    L(mix.outputs[0], add.inputs[0])
    add2 = N.new('ShaderNodeVectorMath'); add2.operation = 'ADD'; L(add.outputs[0], add2.inputs[0]); L(rnd.outputs[0], add2.inputs[1])
    al = N.new('FunctionNodeAlignRotationToVector'); al.axis = 'Z'; L(add2.outputs[0], al.inputs['Vector'])
    sc = N.new('FunctionNodeRandomValue'); sc.data_type = 'FLOAT'; sc.inputs[2].default_value = .55; sc.inputs[3].default_value = 1.1
    inst = N.new('GeometryNodeInstanceOnPoints'); L(dist.outputs['Points'], inst.inputs['Points']); L(tr.outputs[0], inst.inputs['Instance'])
    L(al.outputs[0], inst.inputs['Rotation']); L(sc.outputs[1], inst.inputs['Scale'])
    real = N.new('GeometryNodeRealizeInstances'); L(inst.outputs[0], real.inputs[0])
    j = N.new('GeometryNodeJoinGeometry'); L(real.outputs[0], j.inputs[0])
    if keep_base: L(gi.outputs[0], j.inputs[0])
    sm = N.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = hm or hairmat
    L(j.outputs[0], sm.inputs['Geometry']); L(sm.outputs[0], go.inputs[0])
    return g
emitters = {}
# (name, region, length m, density /m^2, root radius m, comb direction (object-local axes), normal mix, jitter)
for nm, fn, length, dens, rad, direc, mixf, jit in [
        ('scalp', scalp, .03, 150000, .0011, (0, 1.0, .35), .3, .12),
        ('brows', brows, .02, 70000, .0011, (.0, -.3, .5), .5, .3),
        ('beard', beard, .02, 200000, .0009, (0, -.1, -1.0), .22, .15)]:
    o = dup(face, 'FATHER.hair.' + nm, fn)
    o.data.materials.clear(); o.data.materials.append(HM[nm])
    d2 = o.modifiers.new('hair base lift', 'DISPLACE'); d2.strength = (.0015 if nm == 'beard' else .003) / SC; d2.mid_level = 0
    o.modifiers.move(len(o.modifiers) - 1, 0)
    gm = o.modifiers.new('hair strands', 'NODES'); gm.node_group = hair_group('FATHER hair ' + nm, length, dens, rad, direc, mixf, jit, False, HM[nm])
    emitters[nm] = o
# 6. glowing eyes: emissive lens shells bone-parented to eye bones
eyem = mat('FATHER eye glow', (.6, .3, 1), .3, (.62, .25, 1), 14)
for side, bn in (('R', 'R_eye_89_110'), ('L', 'L_eye_92_113')):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1)
    e = bpy.context.object; e.name = 'FATHER.eyeglow.' + side; e.data.materials.append(eyem)
    for c in list(e.users_collection): c.objects.unlink(e)
    for c in face.users_collection: c.objects.link(e)
    p = bw(bn)
    e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = bn
    e.matrix_world = __import__('mathutils').Matrix.Translation(p + V((0, -.004, 0))) @ __import__('mathutils').Matrix.Diagonal((.027, .012, .013, 1))
    e.visible_shadow = False
# 7. eye flame wisps: soft emissive cards drifting sideways from each eye (UV fade x radial fade x noise)
def flame_mat():
    m = D.materials.new('FATHER eye flame'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    out_ = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (.45, .12, 1, 1); em.inputs['Strength'].default_value = 4
    tc = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], sp.inputs[0])
    # along u: 1 at the eye -> 0 at the tip
    a1 = N.new('ShaderNodeMath'); a1.operation = 'SUBTRACT'; a1.inputs[0].default_value = 1; L(sp.outputs['X'], a1.inputs[1])
    a2 = N.new('ShaderNodeMath'); a2.operation = 'POWER'; a2.inputs[1].default_value = 1.6; L(a1.outputs[0], a2.inputs[0])
    # across v: 1 at centre line -> 0 at edges, narrowing toward the tip
    c1 = N.new('ShaderNodeMath'); c1.operation = 'SUBTRACT'; c1.inputs[1].default_value = .5; L(sp.outputs['Y'], c1.inputs[0])
    c2 = N.new('ShaderNodeMath'); c2.operation = 'ABSOLUTE'; L(c1.outputs[0], c2.inputs[0])
    c3 = N.new('ShaderNodeMath'); c3.operation = 'MULTIPLY'; c3.inputs[1].default_value = 2; L(c2.outputs[0], c3.inputs[0])
    c4 = N.new('ShaderNodeMath'); c4.operation = 'SUBTRACT'; c4.inputs[0].default_value = 1; L(c3.outputs[0], c4.inputs[1])
    c5 = N.new('ShaderNodeMath'); c5.operation = 'POWER'; c5.inputs[1].default_value = 2.5; c5.use_clamp = True; L(c4.outputs[0], c5.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 4; nz.inputs['Detail'].default_value = 4; nz.inputs['Distortion'].default_value = 2
    mp = N.new('ShaderNodeMapping'); mp.name = 'flame drift'; L(tc.outputs['UV'], mp.inputs['Vector']); L(mp.outputs[0], nz.inputs['Vector'])
    mp.inputs['Scale'].default_value = (1, 3, 1)
    nr = N.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = .35; nr.inputs['From Max'].default_value = .75; L(nz.outputs['Fac'], nr.inputs['Value'])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'; L(a2.outputs[0], m1.inputs[0]); L(c5.outputs[0], m1.inputs[1])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L(m1.outputs[0], m2.inputs[0]); L(nr.outputs[0], m2.inputs[1])
    m3 = N.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.inputs[1].default_value = .85; m3.use_clamp = True; L(m2.outputs[0], m3.inputs[0])
    L(m3.outputs[0], mix.inputs['Fac']); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], out_.inputs['Surface'])
    m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = True
    # slow drift of the noise (driver on frame -> no keyframes needed)
    fc = mp.inputs['Location'].driver_add('default_value', 0); fc.driver.expression = '-frame*0.03'
    return m
fm_ = flame_mat()
import mathutils
for side, bn, sx in (('R', 'R_eye_89_110', -1), ('L', 'L_eye_92_113', 1)):
    for j, (ln, wd, rise, tilt) in enumerate([(.30, .16, .03, 10), (.22, .12, .07, 24)]):
        me = D.meshes.new('FATHER.eyeflame.%s%d' % (side, j))
        # quad from the eye outward along +-X, UV u along length
        vs = [(0, -wd / 2, 0), (sx * ln, -wd / 2, 0), (sx * ln, wd / 2, 0), (0, wd / 2, 0)]
        me.from_pydata(vs, [], [(0, 1, 2, 3)] if sx > 0 else [(3, 2, 1, 0)]); uv = me.uv_layers.new()
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)] if sx > 0 else [(0, 1), (1, 1), (1, 0), (0, 0)]
        for li, l in enumerate(me.loops): uv.data[li].uv = uvs[l.vertex_index]
        me.materials.append(fm_)
        o = D.objects.new(me.name, me); s.collection.objects.link(o); o.visible_shadow = False
        p = bw(bn) + V((sx * .015, -.012, rise * .4))
        # card plane is XY; stand it up facing the viewer (-Y), tilt the tail upward
        rot = mathutils.Matrix.Rotation(math.radians(90), 4, 'X') @ mathutils.Matrix.Identity(4)
        rot = mathutils.Matrix.Rotation(math.radians(sx * tilt), 4, 'Y').inverted() @ rot
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'head_96_90'
        o.matrix_world = mathutils.Matrix.Translation(p) @ rot
# outer eye halo: larger transparent glow shell
halo = D.materials.new('FATHER eye halo'); halo.use_nodes = True; hn = halo.node_tree; hN = hn.nodes
for n in list(hN): hN.remove(n)
ho = hN.new('ShaderNodeOutputMaterial'); hmx = hN.new('ShaderNodeMixShader'); htr = hN.new('ShaderNodeBsdfTransparent'); hem = hN.new('ShaderNodeEmission')
hem.inputs['Color'].default_value = (.6, .28, 1, 1); hem.inputs['Strength'].default_value = 6
lw = hN.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
inv = hN.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; hn.links.new(lw.outputs['Facing'], inv.inputs[1])
pw = hN.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2; hn.links.new(inv.outputs[0], pw.inputs[0])
sc_ = hN.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = .6; hn.links.new(pw.outputs[0], sc_.inputs[0])
hn.links.new(sc_.outputs[0], hmx.inputs['Fac']); hn.links.new(htr.outputs[0], hmx.inputs[1]); hn.links.new(hem.outputs[0], hmx.inputs[2]); hn.links.new(hmx.outputs[0], ho.inputs['Surface'])
halo.surface_render_method = 'BLENDED'
for side, bn in (('R', 'R_eye_89_110'), ('L', 'L_eye_92_113')):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1)
    e = bpy.context.object; e.name = 'FATHER.eyehalo.' + side; e.data.materials.append(halo); e.visible_shadow = False
    p = bw(bn); e.parent = rig; e.parent_type = 'BONE'; e.parent_bone = bn
    e.matrix_world = mathutils.Matrix.Translation(p + V((0, -.01, 0))) @ mathutils.Matrix.Diagonal((.06, .03, .035, 1))
# collection
col = D.collections.get('FATHER') or D.collections.new('FATHER')
if col.name not in s.collection.children: s.collection.children.link(col)
for o in list(D.objects):
    if o.name in s.objects and o.type in ('MESH', 'ARMATURE', 'EMPTY'):
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
for c in list(D.collections):
    if c != col and not c.all_objects: D.collections.remove(c)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('FATHER_OK', {o.name: len(o.data.vertices) for o in col.objects if o.type == 'MESH'})
