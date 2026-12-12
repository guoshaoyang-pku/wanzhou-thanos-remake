"""FIX1-5 (look part): richer stylised surfaces for 灭建国 (father). Derived from SEG6/round2/assets/father.blend (read-only).
Blender -b SEG6/round2/assets/father.blend --disable-autoexec --python-exit-code 1 --python fix_father_look.py -- OUT.blend
* robe  : deep navy wool, tonal damask motif (darker/lighter navy), fine weave bump + sheen, muted silver-violet piping at
          cuffs / hem / collar.  Replaces the broad pale-lilac sleeve bands ("zebra stripes").
* skin  : cel-shaded: Diffuse -> Shader to RGB -> 3-step ramp; shadow band tinted deep blue-violet, lit band = the aged skin
          colour, thin warm-lilac highlight band; a low-frequency painterly mottling breaks up flat areas.
* hair  : per-strand attributes written by the hair geometry nodes (hair_t = root->tip, hair_r = per-strand random);
          the hair shaders use them for a dark-grey root -> silver-white tip gradient with strand-to-strand variation."""
import bpy, sys
D = bpy.data
OUT = sys.argv[sys.argv.index('--') + 1:][0]
def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
# ------------------------------------------------------------------ robe
m = D.materials['FATHER robe striped wool']; m.name = 'FATHER robe navy damask'
nt = m.node_tree; L = nt.links.new
for n in list(nt.nodes):
    if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL'): nt.nodes.remove(n)
p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
tc = N(nt, 'ShaderNodeTexCoord'); mp = N(nt, 'ShaderNodeMapping'); L(tc.outputs['Object'], mp.inputs['Vector']); mp.inputs['Scale'].default_value = (.11, .11, .11)  # object units ~cm
# damask: distorted wave + voronoi cells -> tonal motif
wv = N(nt, 'ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 2.2; wv.inputs['Distortion'].default_value = 9.0; wv.inputs['Detail'].default_value = 1.5
L(mp.outputs[0], wv.inputs['Vector'])
vo = N(nt, 'ShaderNodeTexVoronoi'); vo.feature = 'SMOOTH_F1'; vo.inputs['Scale'].default_value = 3.0; L(mp.outputs[0], vo.inputs['Vector'])
mot = N(nt, 'ShaderNodeMath', operation='MULTIPLY'); L(wv.outputs['Fac'], mot.inputs[0]); L(vo.outputs['Distance'], mot.inputs[1])
motr = N(nt, 'ShaderNodeValToRGB'); cr = motr.color_ramp; cr.interpolation = 'CONSTANT'
cr.elements[0].position = 0; cr.elements[0].color = (.007, .009, .028, 1)
cr.elements[1].position = .22; cr.elements[1].color = (.012, .016, .045, 1)
e = cr.elements.new(.40); e.color = (.005, .006, .020, 1)
L(mot.outputs[0], motr.inputs['Fac'])
# piping / trim: generated coords (x = sleeve axis, z = height)
gs = N(nt, 'ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], gs.inputs[0])
gx = N(nt, 'ShaderNodeMath', operation='SUBTRACT'); gx.inputs[1].default_value = .5; L(gs.outputs['X'], gx.inputs[0])
gab = N(nt, 'ShaderNodeMath', operation='ABSOLUTE'); L(gx.outputs[0], gab.inputs[0])
def band(src, lo, hi, inv=False):
    r = N(nt, 'ShaderNodeMapRange'); r.inputs['From Min'].default_value = lo; r.inputs['From Max'].default_value = hi
    if inv: r.inputs['To Min'].default_value = 1; r.inputs['To Max'].default_value = 0
    L(src, r.inputs['Value']); return r.outputs[0]
cuff = band(gab.outputs[0], .470, .474)
hem = band(gs.outputs['Z'], .028, .035, inv=True)
collar = band(gs.outputs['Z'], .955, .958)
t1 = N(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(cuff, t1.inputs[0]); L(hem, t1.inputs[1])
trim = N(nt, 'ShaderNodeMath', operation='MAXIMUM'); L(t1.outputs[0], trim.inputs[0]); L(collar, trim.inputs[1])
# trim has two fine lines of piping
br = N(nt, 'ShaderNodeTexBrick'); br.inputs['Scale'].default_value = 14; L(mp.outputs[0], br.inputs['Vector'])
br.inputs['Color1'].default_value = (.15, .13, .22, 1); br.inputs['Color2'].default_value = (.09, .08, .15, 1); br.inputs['Mortar'].default_value = (.05, .05, .09, 1)
mix = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(trim.outputs[0], mix.inputs['Factor']); L(motr.outputs['Color'], mix.inputs[6]); L(br.outputs['Color'], mix.inputs[7])
L(mix.outputs[2], p.inputs['Base Color'])
# weave bump + sheen
wvb = N(nt, 'ShaderNodeTexWave'); wvb.wave_type = 'BANDS'; wvb.bands_direction = 'DIAGONAL'; wvb.inputs['Scale'].default_value = 60; L(mp.outputs[0], wvb.inputs['Vector'])
noi = N(nt, 'ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 25; L(mp.outputs[0], noi.inputs['Vector'])
hb = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(wvb.outputs['Fac'], hb.inputs[0]); hb.inputs[1].default_value = .5; L(noi.outputs['Fac'], hb.inputs[2])
bmp = N(nt, 'ShaderNodeBump'); bmp.inputs['Strength'].default_value = .18; L(hb.outputs[0], bmp.inputs['Height']); L(bmp.outputs['Normal'], p.inputs['Normal'])
p.inputs['Roughness'].default_value = .82
p.inputs['Sheen Weight'].default_value = .12; p.inputs['Sheen Tint'].default_value = (.45, .50, .85, 1); p.inputs['Sheen Roughness'].default_value = .4
m.diffuse_color = (.02, .026, .07, 1)
# ------------------------------------------------------------------ skin (cel shaded)
for m in [mm for mm in D.materials if mm.name.startswith('FATHER aged ')]:
    nt = m.node_tree; L = nt.links.new
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
    bc = p.inputs['Base Color']; src = bc.links[0].from_socket if bc.links else None
    dif = N(nt, 'ShaderNodeBsdfDiffuse'); dif.inputs['Color'].default_value = (1, 1, 1, 1)
    if p.inputs['Normal'].links: L(p.inputs['Normal'].links[0].from_socket, dif.inputs['Normal'])
    s2r = N(nt, 'ShaderNodeShaderToRGB'); L(dif.outputs[0], s2r.inputs[0])
    bw = N(nt, 'ShaderNodeRGBToBW'); L(s2r.outputs[0], bw.inputs[0])
    # painterly mottling shifts the band edges a little
    tc = N(nt, 'ShaderNodeTexCoord'); nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .09; nz.inputs['Detail'].default_value = 1.0
    L(tc.outputs['Object'], nz.inputs['Vector'])
    jit = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(nz.outputs['Fac'], jit.inputs[0]); jit.inputs[1].default_value = .18; L(bw.outputs[0], jit.inputs[2])
    rp = N(nt, 'ShaderNodeValToRGB'); cr = rp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements[0].position = 0; cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = .75; cr.elements[1].color = (1, 1, 1, 1)      # thin highlight band
    e = cr.elements.new(.20); e.color = (.7, .7, .7, 1)                    # lit band
    L(jit.outputs[0], rp.inputs['Fac'])
    shadow = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); shadow.inputs['Factor'].default_value = 1.0
    if src: L(src, shadow.inputs[6])
    else: shadow.inputs[6].default_value = bc.default_value
    shadow.inputs[7].default_value = (.30, .26, .55, 1)                 # cool violet shadow band
    mid = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mid.inputs['Factor'].default_value = 1.0
    if src: L(src, mid.inputs[6])
    else: mid.inputs[6].default_value = bc.default_value
    mid.inputs[7].default_value = (.70, .62, .82, 1)
    lit = N(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='SCREEN'); lit.inputs['Factor'].default_value = .18
    if src: L(src, lit.inputs[6])
    else: lit.inputs[6].default_value = bc.default_value
    lit.inputs[7].default_value = (1.0, .82, .95, 1)
    sep = N(nt, 'ShaderNodeSeparateColor'); L(rp.outputs['Color'], sep.inputs[0])
    m1 = N(nt, 'ShaderNodeMapRange'); m1.inputs['From Min'].default_value = .6; m1.inputs['From Max'].default_value = .7; L(sep.outputs[0], m1.inputs['Value'])
    m2 = N(nt, 'ShaderNodeMapRange'); m2.inputs['From Min'].default_value = .9; m2.inputs['From Max'].default_value = 1.0; L(sep.outputs[0], m2.inputs['Value'])
    a = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(m1.outputs[0], a.inputs['Factor']); L(shadow.outputs[2], a.inputs[6]); L(mid.outputs[2], a.inputs[7])
    b = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(m2.outputs[0], b.inputs['Factor']); L(a.outputs[2], b.inputs[6]); L(lit.outputs[2], b.inputs[7])
    em = N(nt, 'ShaderNodeEmission'); L(b.outputs[2], em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    # keep a little real specular / rim from the principled
    ms = N(nt, 'ShaderNodeMixShader'); ms.inputs['Fac'].default_value = .22; L(em.outputs[0], ms.inputs[1]); L(p.outputs[0], ms.inputs[2])
    if p.inputs['Emission Strength'].links or p.inputs['Emission Color'].links:
        pass
    L(ms.outputs[0], out.inputs['Surface'])
    m['fix1'] = 'cel skin FIX1'
# ------------------------------------------------------------------ hair (root -> tip grey-white, per-strand variation)
for g in [gg for gg in D.node_groups if gg.name.startswith('FATHER hair ')]:
    Ns = g.nodes; L = g.links.new
    inst = next(n for n in Ns if n.bl_idname == 'GeometryNodeInstanceOnPoints')
    tr = next(n for n in Ns if n.bl_idname == 'GeometryNodeTransform')
    ln = tr.inputs['Translation'].default_value[2] * 2
    # hair_t on the strand mesh
    pos = Ns.new('GeometryNodeInputPosition'); sz = Ns.new('ShaderNodeSeparateXYZ'); L(pos.outputs[0], sz.inputs[0])
    dv = Ns.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = ln; L(sz.outputs['Z'], dv.inputs[0])
    st = Ns.new('GeometryNodeStoreNamedAttribute'); st.data_type = 'FLOAT'; st.domain = 'POINT'; st.inputs['Name'].default_value = 'hair_t'
    L(tr.outputs[0], st.inputs['Geometry']); L(dv.outputs[0], st.inputs['Value']); L(st.outputs[0], inst.inputs['Instance'])
    # hair_r on the scatter points (propagates to the realized strands)
    pts_src = inst.inputs['Points'].links[0].from_socket
    rv = Ns.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT'; rv.inputs['Seed'].default_value = 7
    st2 = Ns.new('GeometryNodeStoreNamedAttribute'); st2.data_type = 'FLOAT'; st2.domain = 'POINT'; st2.inputs['Name'].default_value = 'hair_r'
    L(pts_src, st2.inputs['Geometry']); L(rv.outputs[1], st2.inputs['Value']); L(st2.outputs[0], inst.inputs['Points'])
SH = {'FATHER grey hair': ((.10, .095, .11), (.55, .54, .57)), 'FATHER grey brows': ((.07, .065, .075), (.34, .33, .36)), 'FATHER grey beard': ((.06, .055, .065), (.40, .39, .42))}
for name, (root, tipc) in SH.items():
    m = D.materials[name]; nt = m.node_tree; L = nt.links.new
    p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = N(nt, 'ShaderNodeAttribute'); at.attribute_name = 'hair_t'
    ar = N(nt, 'ShaderNodeAttribute'); ar.attribute_name = 'hair_r'
    pw = N(nt, 'ShaderNodeMath', operation='POWER'); L(at.outputs['Fac'], pw.inputs[0]); pw.inputs[1].default_value = .8
    # strands differ: some stay darker, some are almost white
    sh = N(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); L(ar.outputs['Fac'], sh.inputs[0]); sh.inputs[1].default_value = .6; sh.inputs[2].default_value = -.25
    fac = N(nt, 'ShaderNodeMath', operation='ADD', use_clamp=True); L(pw.outputs[0], fac.inputs[0]); L(sh.outputs[0], fac.inputs[1])
    cm = N(nt, 'ShaderNodeMix', data_type='RGBA'); L(fac.outputs[0], cm.inputs['Factor']); cm.inputs[6].default_value = (*root, 1); cm.inputs[7].default_value = (*tipc, 1)
    L(cm.outputs[2], p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .8; p.inputs['Specular IOR Level'].default_value = .15
    p.inputs['Sheen Weight'].default_value = 0.0
    m.diffuse_color = (*tipc, 1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
print('FIX1_FATHER_LOOK_DONE')
