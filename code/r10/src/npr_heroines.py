"""npr_heroines.py — anime (NPR) shading upgrade for the official PMX heroines
(艾尔妲 / 林德薇恩 / 德蕾琪娜 / 知更鸟 …) in any segment .blend.

Does NOT touch mesh topology data, armatures, actions, cameras or non-character objects.
What it adds (all objects/data it creates are prefixed NPR_ and the script is idempotent):
  * per material: cel shading = Diffuse(white) -> Shader to RGB -> luminance / L_ref -> Color Ramp
    (2-3 steps, warm-purple shadow instead of grey), light hue kept, Emission output;
    view-fresnel rim gated by the key/back-light direction; hair highlight band (angel ring);
    eye catch-lights pushed above 1.0 so they bloom; official base texture + alpha kept.
  * a Geometry-Nodes modifier "NPR_geo" (after the Armature): subdivision level N on face/hair
    faces only (boundary edges creased, so seams stay closed); inverted-hull outline that uses
    the PMX per-material edge flag/colour/weight + 'mmd_edge_scale' vertex group, width in
    pixels-at-1920 scaled by camera distance and lens (driver on scene.camera), back-face culled.
  * L_ref (what "fully lit" means in this scene) is measured automatically by a small EEVEE
    calibration render (AOV of the toon irradiance over character pixels) at the given frames
    and stored (keyframed, constant) in the shared node group NPR_CTRL.

CLI (Blender 4.5, background):
  Blender -b IN.blend --python npr_heroines.py -- [--save OUT.blend] [--calib-frames 47,60]
          [--lref 0 (0=auto)] [--outline-px 2.2] [--subdiv 1] [--rim 1.0] [--hair-spec 1.0]
          [--gain 1.0] [--shadow-tint 0.80,0.66,0.90] [--include-props]
Python:  import npr_heroines; npr_heroines.apply(bpy.context.scene, calib_frames=[47], ...)
"""
import bpy, os, sys, math, tempfile, json

CHAR_NAMES = ('德蕾琪娜', '林德薇恩', '艾尔妲', '知更鸟', 'Robin', 'robin', 'ELDREDA', 'LINDVERNE', 'DRACAENE')
DEFAULTS = dict(calib_map=None, style='cel2', hair_white=0.55, skin_tint=(1.09, 0.97, 0.90), hair_white_color=(0.92, 0.93, 0.97), hair_lit=1.0, hair_shadow_soft=0.04,
                hair_shadow_thr=0.40, hair_shadow_color=(0.74, 0.78, 0.88), face_sphere=0.85,
                lineart=True, lineart_radius=0.00045, lineart_crease=140.0, lineart_color=(0.16, 0.13, 0.17),
                calib_frames=None, lref=0.0, outline_px=2.6, outline_max=0.012, subdiv=1, rim=1.4,
                hair_spec=1.0, gain=1.0, eye_glow=2.4, shadow_tint=(0.80, 0.66, 0.90), skin_shadow_tint=(0.96, 0.74, 0.76),
                rim_color=(1.0, 0.80, 0.52), key_dir=None, include_props=False, calib_res=(480, 270))


# ----------------------------------------------------------------------------- classification
def classify(name):
    n = name
    if any(k in n for k in ('目光', '高光', 'hl', 'HL', 'ハイライト')): return 'eyehl'
    if any(k in n for k in ('眉', '睫', '二重', '口线', '目影', '影', 'line')): return 'line'
    if any(k in n for k in ('目白', '瞳', '眼', '目')): return 'eye'
    if any(k in n for k in ('口', '舌', '齿', '牙')): return 'mouth'
    if '饰' in n: return 'cloth'
    if any(k in n for k in ('颜', '脸', '面', '脖', '颈')) and '饰' not in n: return 'face'
    if any(k in n for k in ('发', '髪', '呆毛', 'hair', 'Hair')): return 'hair'
    if any(k in n for k in ('肌', '手', '指甲', 'skin', 'Skin')): return 'skin'
    return 'cloth'


def is_character_mesh(o, include_props=False):
    if o.type != 'MESH' or o.library or (o.data and o.data.library): return False
    if o.name.startswith('NPR_'): return False
    chain, p = [o.name], o.parent
    while p: chain.append(p.name); p = p.parent
    mats = [m.name for m in o.data.materials if m]
    named = any(any(c in nm for c in CHAR_NAMES) for nm in chain)
    has_face = any(any(k in m for k in ('颜', '脸')) for m in mats)
    has_hair = any('发' in m and '光' not in m for m in mats)
    if named and (has_face or has_hair): return True
    if has_face and has_hair: return True
    if include_props and named and any(m.node_tree and m.node_tree.nodes.get('mmd_shader') for m in o.data.materials if m): return True
    return False


# ----------------------------------------------------------------------------- shared control group
def ctrl_group(P):
    g = bpy.data.node_groups.get('NPR_CTRL')
    if g is None:
        g = bpy.data.node_groups.new('NPR_CTRL', 'ShaderNodeTree')
        for nm, tp in (('Lref', 'NodeSocketFloat'), ('Gain', 'NodeSocketFloat'), ('Rim', 'NodeSocketFloat'),
                       ('HairSpec', 'NodeSocketFloat'), ('EyeGlow', 'NodeSocketFloat'), ('KeyDir', 'NodeSocketVector'),
                       ('RimColor', 'NodeSocketColor')):
            g.interface.new_socket(nm, in_out='OUTPUT', socket_type=tp)
        out = g.nodes.new('NodeGroupOutput'); out.location = (400, 0)
        for i, nm in enumerate(('Lref', 'Gain', 'Rim', 'HairSpec', 'EyeGlow')):
            v = g.nodes.new('ShaderNodeValue'); v.name = v.label = nm; v.location = (0, -i * 90)
            g.links.new(v.outputs[0], out.inputs[nm])
        kd = g.nodes.new('ShaderNodeCombineXYZ'); kd.name = kd.label = 'KeyDir'; kd.location = (0, -500)
        g.links.new(kd.outputs[0], out.inputs['KeyDir'])
        rc = g.nodes.new('ShaderNodeRGB'); rc.name = rc.label = 'RimColor'; rc.location = (0, -650)
        g.links.new(rc.outputs[0], out.inputs['RimColor'])
    n = g.nodes
    n['Gain'].outputs[0].default_value = P['gain']
    n['Rim'].outputs[0].default_value = P['rim']
    g['npr_rim'] = P['rim']
    n['HairSpec'].outputs[0].default_value = P['hair_spec']
    n['EyeGlow'].outputs[0].default_value = P['eye_glow']
    n['RimColor'].outputs[0].default_value = (*P['rim_color'], 1)
    for i, v in enumerate(P['key_dir']): n['KeyDir'].inputs[i].default_value = v
    return g


# ----------------------------------------------------------------------------- material builder
RAMPS = {  # (x position, (r,g,b) multiplier) ; x = irradiance / L_ref ; tint t applied to shadow
    'cel':  lambda t: [(0.00, t, 0.50), (0.26, t, 0.50), (0.30, None, 0.80), (0.58, None, 0.80), (0.62, (1, 1, 1), 1.0), (1.6, (1, 1, 1), 1.0), (1.7, (1, 1, 1), 1.12)],
    'hair': lambda t: [(0.00, t, 0.52), (0.40, t, 0.52), (0.45, None, 0.78), (0.78, None, 0.78), (0.83, (1, 1, 1), 1.0), (1.6, (1, 1, 1), 1.0), (1.7, (1, 1, 1), 1.1)],
    # round-2 "cel2" style: hard two-tone, almost no geometry-driven mid tones
    'cel2': lambda t: [(0.00, t, 0.58), (0.43, t, 0.58), (0.45, (1, 1, 1), 1.0), (1.8, (1, 1, 1), 1.0), (1.85, (1, 1, 1), 1.06)],
    'face2': lambda t: [(0.00, t, 0.80), (0.09, t, 0.80), (0.11, (1, 1, 1), 1.0), (2.0, (1, 1, 1), 1.0)],
    'face': lambda t: [(0.00, t, 0.70), (0.10, t, 0.70), (0.14, None, 0.93), (0.38, None, 0.93), (0.42, (1, 1, 1), 1.0), (1.8, (1, 1, 1), 1.0), (1.9, (1, 1, 1), 1.08)],
}


def _ramp_stops(kind, tint, mid_mix=0.5):
    out = []
    for x, col, lvl in RAMPS[kind](tint):
        if col is None:  # mid band: half way between shadow tint and white
            col = tuple(mid_mix * a + (1 - mid_mix) for a in tint)
        out.append((x, tuple(c * lvl for c in col)))
    return out


def build_material(m, cls, P, ctrl):
    nt = m.node_tree; N = nt.nodes; L = nt.links
    sh = N.get('mmd_shader'); tex = N.get('mmd_base_tex')
    out = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None) or N.get('Material Output')
    if sh is None or out is None: return False
    for n in [n for n in N if n.name.startswith('NPR_')]: N.remove(n)
    x0, y0 = out.location.x + 300, out.location.y

    def node(t, nm, dx, dy, **kw):
        n = N.new(t); n.name = n.label = 'NPR_' + nm; n.location = (x0 + dx, y0 + dy)
        for k, v in kw.items(): setattr(n, k, v)
        return n

    def math(op, a, b=None, nm='', dx=0, dy=0, clamp=False):
        n = node('ShaderNodeMath', nm or op, dx, dy, operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]

    def mix(a, b, fac, op='MIX', nm='', dx=0, dy=0):
        n = node('ShaderNodeMix', nm or op, dx, dy, data_type='RGBA', blend_type=op)
        for sock, v in ((n.inputs[0], fac), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, (int, float)): sock.default_value = v
            elif isinstance(v, tuple): sock.default_value = (*v[:3], 1) if len(v) >= 3 else v
            else: L.new(v, sock)
        return n.outputs[2]

    def maprange(v, a, b, c=0.0, d=1.0, nm='', dx=0, dy=0):
        n = node('ShaderNodeMapRange', nm or 'map', dx, dy, clamp=True)
        L.new(v, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b
        n.inputs[3].default_value = c; n.inputs[4].default_value = d
        return n.outputs[0]

    C = node('ShaderNodeGroup', 'ctrl', -900, 300); C.node_tree = ctrl
    lref = C.outputs['Lref']
    # base colour (official texture x PMX diffuse) and the original mmd alpha (keeps double-sided logic)
    dif = sh.inputs['Diffuse Color'].default_value
    if tex is not None and tex.image is not None:
        base = mix(tex.outputs['Color'], tuple(dif), 1.0, 'MULTIPLY', 'base', -700, 200)
    else:
        base = mix(tuple(dif), tuple(dif), 0.0, 'MIX', 'base', -700, 200)
    alpha = sh.outputs['Alpha']
    lit_scale = math('MULTIPLY', lref, C.outputs['Gain'], 'lit_scale', -700, 400)
    if cls in ('face', 'skin', 'mouth') and P['style'] == 'cel2':  # warm the skin a touch (grade chains often desaturate it)
        base = mix(base, tuple(P['skin_tint']), 1.0, 'MULTIPLY', 'skin_tint', -550, 250)
    if cls == 'hair' and P['style'] == 'cel2':
        base = mix(base, tuple(P['hair_white_color']), P['hair_white'], 'MIX', 'hair_white', -550, 200)
        lit_scale = math('MULTIPLY', lit_scale, P['hair_lit'], 'hair_lit', -550, 400)

    col = None
    if cls in ('eyehl',):
        k = math('MULTIPLY', lit_scale, C.outputs['EyeGlow'], 'eyeglow', -500, 400)
        sc = node('ShaderNodeVectorMath', 'eyehl_scale', -300, 300, operation='SCALE')
        L.new(base, sc.inputs[0]); L.new(k, sc.inputs['Scale']); col = sc.outputs[0]
    elif cls in ('eye', 'line'):
        sc = node('ShaderNodeVectorMath', 'flat_scale', -300, 300, operation='SCALE')
        L.new(base, sc.inputs[0]); L.new(lit_scale, sc.inputs['Scale']); col = sc.outputs[0]
        if cls == 'eye':  # a touch of self-glow so irises read in shadow
            g = node('ShaderNodeVectorMath', 'eye_lift', -100, 300, operation='SCALE'); g.inputs['Scale'].default_value = 1.12
            L.new(col, g.inputs[0]); col = g.outputs[0]
    else:
        # --- toon irradiance
        d = node('ShaderNodeBsdfDiffuse', 'irr_diffuse', -1300, -100); d.inputs['Color'].default_value = (1, 1, 1, 1)
        if cls == 'face' and P['face_sphere'] > 0 and any(k in m.name for k in ('颜', '脸', '面')):
            at = node('ShaderNodeAttribute', 'sphere_attr', -1900, -100, attribute_type='GEOMETRY', attribute_name='npr_sphere_n')
            vt = node('ShaderNodeVectorTransform', 'sphere_w', -1750, -100, vector_type='NORMAL', convert_from='OBJECT', convert_to='WORLD')
            L.new(at.outputs['Vector'], vt.inputs[0])
            g0 = node('ShaderNodeNewGeometry', 'geo_n', -1750, -300)
            mx = node('ShaderNodeMix', 'sphere_mix', -1600, -150, data_type='VECTOR')
            mx.inputs[0].default_value = P['face_sphere']
            L.new(g0.outputs['Normal'], mx.inputs[4]); L.new(vt.outputs[0], mx.inputs[5])
            nn_ = node('ShaderNodeVectorMath', 'sphere_norm', -1450, -150, operation='NORMALIZE'); L.new(mx.outputs[1], nn_.inputs[0])
            L.new(nn_.outputs[0], d.inputs['Normal'])
        s2r = node('ShaderNodeShaderToRGB', 'irr_s2rgb', -1100, -100); L.new(d.outputs[0], s2r.inputs[0])
        bw = node('ShaderNodeRGBToBW', 'irr_lum', -900, -100); L.new(s2r.outputs[0], bw.inputs[0])
        lum = bw.outputs[0]
        x = math('DIVIDE', lum, math('MAXIMUM', lref, 1e-4, 'lref_safe', -900, -250), 'x', -700, -100)
        ramp = node('ShaderNodeValToRGB', 'cel_ramp', -500, -100)
        if P['style'] == 'cel2':
            if cls == 'hair':  # near-white cool hair: one narrow, hard-edged light cool grey-blue shadow band
                t0 = P['hair_shadow_thr']; hs = tuple(P['hair_shadow_color'])
                sf = P['hair_shadow_soft']; stops = [(0.0, hs), (t0 - sf, hs), (t0 + sf, (1, 1, 1)), (2.0, (1, 1, 1))]
            elif cls in ('face', 'mouth'):
                stops = _ramp_stops('face2', P['skin_shadow_tint'])
            elif cls == 'skin':
                stops = _ramp_stops('cel2', P['skin_shadow_tint'])
            else:
                stops = _ramp_stops('cel2', P['shadow_tint'])
        elif cls in ('face', 'mouth', 'skin'):  # skin: warm peach-rose shadow, light mid band (no grey/lilac patches)
            stops = _ramp_stops('face' if cls != 'skin' else 'cel', P['skin_shadow_tint'], 0.35)
        else:
            stops = _ramp_stops('hair' if cls == 'hair' else 'cel', P['shadow_tint'])
        cr = ramp.color_ramp; cr.interpolation = 'LINEAR'
        while len(cr.elements) > 1: cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = 0.0; cr.elements[0].color = (*stops[0][1], 1)
        # ColorRamp domain is 0..1: compress x with x/(x+1) so levels above L_ref still map
        xc = math('DIVIDE', x, math('ADD', x, 1.0, 'x1', -600, -250), 'xc', -600, -100)
        for pos, c in stops[1:]:
            e = cr.elements.new(pos / (pos + 1.0)); e.color = (*c, 1)
        L.new(xc, ramp.inputs[0])
        # --- light hue (chroma of irradiance, softened & clamped)
        lsafe = math('MAXIMUM', lum, 1e-4, 'lum_safe', -900, -400)
        chroma = node('ShaderNodeVectorMath', 'chroma', -700, -400, operation='DIVIDE')
        L.new(s2r.outputs[0], chroma.inputs[0]); cx = node('ShaderNodeCombineXYZ', 'lumvec', -800, -500)
        for i in range(3): L.new(lsafe, cx.inputs[i])
        L.new(cx.outputs[0], chroma.inputs[1])
        cmin = node('ShaderNodeVectorMath', 'chroma_clamp', -550, -400, operation='MINIMUM'); cmin.inputs[1].default_value = (2.0, 2.0, 2.0)
        L.new(chroma.outputs[0], cmin.inputs[0])
        hue = mix((1, 1, 1), cmin.outputs[0], 0.3 if cls in ('face', 'skin', 'mouth') else 0.55, 'MIX', 'hue_soft', -400, -400)
        light = mix(ramp.outputs['Color'], hue, 1.0, 'MULTIPLY', 'light', -200, -200)
        lsc = node('ShaderNodeVectorMath', 'light_scale', -50, -200, operation='SCALE')
        L.new(light, lsc.inputs[0]); L.new(lit_scale, lsc.inputs['Scale'])
        col = mix(base, lsc.outputs[0], 1.0, 'MULTIPLY', 'diffuse', 100, -100)
        # --- rim: view fresnel x key-light side
        geo = node('ShaderNodeNewGeometry', 'geo', -1300, -700)
        lw = node('ShaderNodeLayerWeight', 'fresnel', -1100, -700); lw.inputs['Blend'].default_value = 0.5
        rim_w = ((0.70, 0.76) if cls != 'face' else (0.80, 0.86)) if P['style'] != 'cel2' else ((0.66, 0.68) if cls != 'face' else (0.80, 0.82))
        rmask = maprange(lw.outputs['Facing'], rim_w[0], rim_w[1], 0, 1, 'rim_mask', -900, -700)
        dp = node('ShaderNodeVectorMath', 'key_dot', -1100, -900, operation='DOT_PRODUCT')
        L.new(geo.outputs['Normal'], dp.inputs[0]); L.new(C.outputs['KeyDir'], dp.inputs[1])
        kside = maprange(dp.outputs['Value'], -0.35, 0.45, 0.15, 1.0, 'key_side', -900, -900) if P['style'] != 'cel2' else \
            maprange(dp.outputs['Value'], -0.6, 0.25, 0.35, 1.0, 'key_side', -900, -900)
        r = math('MULTIPLY', rmask, kside, 'rim_a', -700, -800)
        r = math('MULTIPLY', r, C.outputs['Rim'], 'rim_b', -550, -800)
        r = math('MULTIPLY', r, lit_scale, 'rim_c', -400, -800)
        if cls == 'face': r = math('MULTIPLY', r, 0.45, 'rim_face', -300, -850)
        rc = mix(base, C.outputs['RimColor'], 0.65, 'MIX', 'rim_tint', -250, -700)
        rs = node('ShaderNodeVectorMath', 'rim_col', -100, -700, operation='SCALE')
        L.new(rc, rs.inputs[0]); L.new(r, rs.inputs['Scale'])
        add = node('ShaderNodeVectorMath', 'add_rim', 250, -300, operation='ADD')
        L.new(col, add.inputs[0]); L.new(rs.outputs[0], add.inputs[1]); col = add.outputs[0]
        # --- hair highlight band (camera-space normal "angel ring") broken into strands
        if cls == 'hair':
            vt = node('ShaderNodeVectorTransform', 'n_cam', -1100, -1150, vector_type='NORMAL', convert_from='WORLD', convert_to='CAMERA')
            L.new(geo.outputs['Normal'], vt.inputs[0])
            sp = node('ShaderNodeSeparateXYZ', 'n_cam_xyz', -900, -1150); L.new(vt.outputs[0], sp.inputs[0])
            lo_, hi_ = ((0.22, 0.34), (0.50, 0.62)) if P['style'] != 'cel2' else ((0.30, 0.32), (0.47, 0.49))
            b1 = maprange(sp.outputs['Y'], lo_[0], lo_[1], 0, 1, 'band_lo', -700, -1100)
            b2 = maprange(sp.outputs['Y'], hi_[0], hi_[1], 1, 0, 'band_hi', -700, -1250)
            fz = maprange(sp.outputs['Z'], 0.25, 0.6, 0, 1, 'band_face', -700, -1400)  # camera-space +Z = towards camera
            band = math('MULTIPLY', math('MULTIPLY', b1, b2, 'band', -500, -1150), fz, 'band2', -350, -1150)
            tc = node('ShaderNodeTexCoord', 'tc', -1100, -1500)
            mp = node('ShaderNodeMapping', 'strand_map', -900, -1500); mp.inputs['Scale'].default_value = (6.0, 6.0, 90.0)
            L.new(tc.outputs['Object'], mp.inputs[0])
            nz = node('ShaderNodeTexNoise', 'strand_noise', -700, -1500); nz.inputs['Scale'].default_value = 1.0
            nz.inputs['Detail'].default_value = 1.0
            L.new(mp.outputs[0], nz.inputs['Vector'])
            st = maprange(nz.outputs['Fac'], 0.38, 0.62, 0.15, 1.0, 'strand', -500, -1500) if P['style'] != 'cel2' else \
                maprange(nz.outputs['Fac'], 0.42, 0.46, 0.0, 1.0, 'strand', -500, -1500)
            band = math('MULTIPLY', band, st, 'band3', -200, -1150)
            litm = maprange(x, 0.25, 0.55, 0.15, 1.0, 'band_lit', -200, -1300)
            band = math('MULTIPLY', band, litm, 'band4', -50, -1150)
            band = math('MULTIPLY', band, C.outputs['HairSpec'], 'band5', 50, -1150)
            band = math('MULTIPLY', band, math('MULTIPLY', lit_scale, 0.55 if P['style'] != 'cel2' else 0.9, 'spec_k', 0, -1350), 'band6', 150, -1150)
            hc = mix(base, (1.0, 0.95, 0.86) if P['style'] != 'cel2' else (1.0, 1.0, 1.0), 0.55 if P['style'] != 'cel2' else 0.9, 'MIX', 'spec_tint', 150, -1000)
            hs = node('ShaderNodeVectorMath', 'spec_col', 300, -1050, operation='SCALE')
            L.new(hc, hs.inputs[0]); L.new(band, hs.inputs['Scale'])
            add2 = node('ShaderNodeVectorMath', 'add_spec', 450, -300, operation='ADD')
            L.new(col, add2.inputs[0]); L.new(hs.outputs[0], add2.inputs[1]); col = add2.outputs[0]
        # AOVs for calibration
        a1 = node('ShaderNodeOutputAOV', 'aov_lum', -700, 50, aov_name='npr_lum'); L.new(lum, a1.inputs['Value'])
        a2 = node('ShaderNodeOutputAOV', 'aov_mask', -700, 150, aov_name='npr_mask'); a2.inputs['Value'].default_value = 1.0
    em = node('ShaderNodeEmission', 'emit', 600, 0); L.new(col, em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    tr = node('ShaderNodeBsdfTransparent', 'transp', 600, 150)
    ms = node('ShaderNodeMixShader', 'alpha_mix', 800, 0)
    L.new(alpha, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs['Surface'])
    m['npr_class'] = cls
    return True


def outline_material(m, cls, P, ctrl, edge_rgb, edge_a):
    nm = 'NPR_OL_' + m.name
    ol = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    ol.use_nodes = True; nt = ol.node_tree; N = nt.nodes; L = nt.links
    N.clear()
    out = N.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    C = N.new('ShaderNodeGroup'); C.node_tree = ctrl; C.location = (-600, 300)
    src_tex = m.node_tree.nodes.get('mmd_base_tex')
    tex = None
    if src_tex is not None and src_tex.image is not None:
        tex = N.new('ShaderNodeTexImage'); tex.image = src_tex.image; tex.interpolation = src_tex.interpolation
        uv = N.new('ShaderNodeUVMap'); uv.location = (-900, 0)
        src_uv = m.node_tree.nodes.get('mmd_tex_uv')
        L.new(uv.outputs[0], tex.inputs[0]); tex.location = (-600, 0)
    # line colour = darkened, saturated base mixed with the official PMX edge colour
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MIX'; mx.location = (-300, 0)
    mx.inputs[0].default_value = max(0.25, min(0.75, edge_a))
    if tex: L.new(tex.outputs['Color'], mx.inputs[6])
    else: mx.inputs[6].default_value = (0.5, 0.5, 0.5, 1)
    mx.inputs[7].default_value = (*edge_rgb, 1)
    dark = N.new('ShaderNodeHueSaturation'); dark.location = (-100, 0)
    dark.inputs['Saturation'].default_value = 1.35; dark.inputs['Value'].default_value = 0.30 if cls != 'face' and cls != 'skin' else 0.42
    L.new(mx.outputs[2], dark.inputs['Color'])
    sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.location = (100, 0)
    L.new(dark.outputs[0], sc.inputs[0]); L.new(C.outputs['Lref'], sc.inputs['Scale'])
    em = N.new('ShaderNodeEmission'); em.location = (300, 0); L.new(sc.outputs[0], em.inputs['Color'])
    tr = N.new('ShaderNodeBsdfTransparent'); tr.location = (300, 150)
    lp = N.new('ShaderNodeLightPath'); lp.location = (100, 300)
    a = N.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[0].default_value = 1.0; a.location = (300, 300)
    L.new(lp.outputs['Is Shadow Ray'], a.inputs[1])
    if tex:
        a2 = N.new('ShaderNodeMath'); a2.operation = 'MULTIPLY'; a2.location = (500, 300)
        L.new(a.outputs[0], a2.inputs[0]); L.new(tex.outputs['Alpha'], a2.inputs[1]); fac = a2.outputs[0]
    else: fac = a.outputs[0]
    ms = N.new('ShaderNodeMixShader'); ms.location = (700, 0)
    L.new(fac, ms.inputs[0]); L.new(tr.outputs[0], ms.inputs[1]); L.new(em.outputs[0], ms.inputs[2])
    L.new(ms.outputs[0], out.inputs['Surface'])
    ol.use_backface_culling = True
    try: ol.use_backface_culling_shadow = True
    except Exception: pass
    ol.surface_render_method = 'DITHERED'
    try: ol.blend_method = 'HASHED'
    except Exception: pass
    return ol


# ----------------------------------------------------------------------------- geometry nodes
def geo_group():
    g = bpy.data.node_groups.get('NPR_geo2')
    if g: return g
    g = bpy.data.node_groups.new('NPR_geo2', 'GeometryNodeTree')
    I = g.interface
    I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    for nm, tp, dv in (('Subdiv Level', 'NodeSocketInt', 1), ('Outline Px', 'NodeSocketFloat', 2.2),
                       ('Px2m', 'NodeSocketFloat', 0.0005), ('Max Width', 'NodeSocketFloat', 0.012),
                       ('Mat Offset', 'NodeSocketInt', 0), ('Outline', 'NodeSocketBool', True)):
        s = I.new_socket(nm, in_out='INPUT', socket_type=tp); s.default_value = dv
    I.new_socket('Head Center', in_out='INPUT', socket_type='NodeSocketObject')
    I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = g.nodes; L = g.links
    gi = N.new('NodeGroupInput'); gi.location = (-1600, 0)
    go = N.new('NodeGroupOutput'); go.location = (1400, 0)

    def nn(t, x, y, **kw):
        n = N.new(t); n.location = (x, y)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    # --- subdivision on face/hair faces only
    sel = nn('GeometryNodeInputNamedAttribute', -1400, -200, data_type='BOOLEAN'); sel.inputs['Name'].default_value = 'npr_subdiv'
    sep = nn('GeometryNodeSeparateGeometry', -1200, 0, domain='FACE')
    # spherical "head" normals for face shading: normalize(P - head_centre), stored as point attribute
    hci = nn('GeometryNodeObjectInfo', -1800, 300, transform_space='RELATIVE'); L.new(gi.outputs['Head Center'], hci.inputs['Object'])
    hp = nn('GeometryNodeInputPosition', -1800, 450)
    hsub = nn('ShaderNodeVectorMath', -1650, 400, operation='SUBTRACT'); L.new(hp.outputs[0], hsub.inputs[0]); L.new(hci.outputs['Location'], hsub.inputs[1])
    hnrm = nn('ShaderNodeVectorMath', -1500, 400, operation='NORMALIZE'); L.new(hsub.outputs[0], hnrm.inputs[0])
    sna = nn('GeometryNodeStoreNamedAttribute', -1400, 150, data_type='FLOAT_VECTOR', domain='POINT'); sna.inputs['Name'].default_value = 'npr_sphere_n'
    L.new(gi.outputs['Geometry'], sna.inputs['Geometry']); L.new(hnrm.outputs[0], sna.inputs['Value'])
    L.new(sna.outputs[0], sep.inputs['Geometry']); L.new(sel.outputs['Attribute'], sep.inputs['Selection'])
    en = nn('GeometryNodeInputMeshEdgeNeighbors', -1200, -300)
    cmp = nn('FunctionNodeCompare', -1000, -300, data_type='INT', operation='LESS_EQUAL')
    L.new(en.outputs['Face Count'], cmp.inputs[2]); cmp.inputs[3].default_value = 1
    crease = nn('GeometryNodeSwitch', -850, -300, input_type='FLOAT')
    L.new(cmp.outputs[0], crease.inputs['Switch']); crease.inputs['False'].default_value = 0.0; crease.inputs['True'].default_value = 1.0
    sub = nn('GeometryNodeSubdivisionSurface', -650, 0, boundary_smooth='ALL', uv_smooth='NONE')
    L.new(sep.outputs['Selection'], sub.inputs['Mesh']); L.new(gi.outputs['Subdiv Level'], sub.inputs['Level'])
    L.new(crease.outputs[0], sub.inputs['Edge Crease'])
    smn = nn('GeometryNodeSetMeshNormal', -450, 0, mode='SHARPNESS'); L.new(sub.outputs[0], smn.inputs['Mesh'])
    try: smn.inputs['Remove Custom'].default_value = True
    except Exception: pass
    j1 = nn('GeometryNodeJoinGeometry', -250, 0)
    L.new(sep.outputs['Inverted'], j1.inputs[0]); L.new(smn.outputs[0], j1.inputs[0])
    # --- inverted hull outline
    ew = nn('GeometryNodeInputNamedAttribute', -250, -300, data_type='FLOAT'); ew.inputs['Name'].default_value = 'npr_edge_w'
    gtz = nn('FunctionNodeCompare', -50, -300, data_type='FLOAT', operation='GREATER_THAN'); L.new(ew.outputs['Attribute'], gtz.inputs[0]); gtz.inputs[1].default_value = 0.0
    sep2 = nn('GeometryNodeSeparateGeometry', 150, -200, domain='FACE')
    L.new(j1.outputs[0], sep2.inputs['Geometry']); L.new(gtz.outputs[0], sep2.inputs['Selection'])
    es = nn('GeometryNodeInputNamedAttribute', -250, -500, data_type='FLOAT'); es.inputs['Name'].default_value = 'mmd_edge_scale'
    esw = nn('GeometryNodeSwitch', -50, -500, input_type='FLOAT'); esw.inputs['False'].default_value = 1.0
    L.new(es.outputs['Exists'], esw.inputs['Switch']); L.new(es.outputs['Attribute'], esw.inputs['True'])
    cam = nn('GeometryNodeInputActiveCamera', -450, -700)
    oi = nn('GeometryNodeObjectInfo', -250, -700, transform_space='RELATIVE'); L.new(cam.outputs[0], oi.inputs['Object'])
    pos = nn('GeometryNodeInputPosition', -250, -900)
    dist = nn('ShaderNodeVectorMath', -50, -800, operation='DISTANCE'); L.new(pos.outputs[0], dist.inputs[0]); L.new(oi.outputs['Location'], dist.inputs[1])

    def m2(op, a, b, x, y):
        n = nn('ShaderNodeMath', x, y, operation=op)
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    w = m2('MULTIPLY', gi.outputs['Outline Px'], gi.outputs['Px2m'], 150, -700)
    w = m2('MULTIPLY', w, dist.outputs['Value'], 300, -700)
    w = m2('MULTIPLY', w, ew.outputs['Attribute'], 450, -700)
    w = m2('MULTIPLY', w, esw.outputs[0], 600, -700)
    w = m2('MINIMUM', w, gi.outputs['Max Width'], 750, -700)
    nrm = nn('GeometryNodeInputNormal', 600, -900)
    off = nn('ShaderNodeVectorMath', 900, -800, operation='SCALE'); L.new(nrm.outputs[0], off.inputs[0]); L.new(w, off.inputs['Scale'])
    sp = nn('GeometryNodeSetPosition', 400, -200); L.new(sep2.outputs['Selection'], sp.inputs['Geometry']); L.new(off.outputs[0], sp.inputs['Offset'])
    ff = nn('GeometryNodeFlipFaces', 600, -200); L.new(sp.outputs[0], ff.inputs['Mesh'])
    mi = nn('GeometryNodeInputMaterialIndex', 600, -400)
    mia = nn('FunctionNodeIntegerMath', 800, -400, operation='ADD'); L.new(mi.outputs[0], mia.inputs[0]); L.new(gi.outputs['Mat Offset'], mia.inputs[1])
    smi = nn('GeometryNodeSetMaterialIndex', 800, -200); L.new(ff.outputs[0], smi.inputs['Geometry']); L.new(mia.outputs[0], smi.inputs['Material Index'])
    sw = nn('GeometryNodeSwitch', 1000, -200, input_type='GEOMETRY'); L.new(gi.outputs['Outline'], sw.inputs['Switch']); L.new(smi.outputs[0], sw.inputs['True'])
    j2 = nn('GeometryNodeJoinGeometry', 1200, 0)
    L.new(j1.outputs[0], j2.inputs[0]); L.new(sw.outputs[0], j2.inputs[0])
    L.new(j2.outputs[0], go.inputs['Geometry'])
    return g


def _sock_id(g, name):
    for it in g.interface.items_tree:
        if getattr(it, 'in_out', None) == 'INPUT' and it.name == name: return it.identifier
    raise KeyError(name)


HEAD_BONES = ('頭', '头', 'head', 'Head', 'J_Bip_C_Head')


def head_center_empty(o, P):
    """Empty at the approximate skull centre, bone-parented to the head so it follows animation."""
    import numpy as np
    from mathutils import Vector, Matrix
    arm = o.find_armature() or (o.parent if o.parent and o.parent.type == 'ARMATURE' else None)
    bone = next((b for b in HEAD_BONES if arm and b in arm.pose.bones), None)
    nm = 'NPR_headc_' + o.name
    e = bpy.data.objects.get(nm)
    if e is None:
        e = bpy.data.objects.new(nm, None); e.empty_display_size = 0.05
        (o.users_collection[0] if o.users_collection else bpy.context.scene.collection).objects.link(e)
    e.hide_render = True
    me = o.data
    face_idx = {i for i, m in enumerate(me.materials) if m and classify(m.name) == 'face' and any(k in m.name for k in ('颜', '脸', '面'))}
    if not face_idx: return e
    mod = o.modifiers.get('NPR_geo'); was = mod.show_viewport if mod else None
    if mod: mod.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); em = ev.to_mesh()
    mi = np.zeros(len(em.polygons), np.int32); em.polygons.foreach_get('material_index', mi)
    vs = set()
    for p in em.polygons:
        if mi[p.index] in face_idx: vs.update(p.vertices)
    vs = np.array(sorted(vs))
    co = np.zeros(len(em.vertices) * 3); em.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vs]
    nr = np.zeros(len(em.vertices) * 3); em.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3)[vs]
    ev.to_mesh_clear()
    if mod: mod.show_viewport = was
    c = co.mean(0); fwd = nr.mean(0); fwd /= (np.linalg.norm(fwd) + 1e-9)
    R = 0.5 * float((co.max(0) - co.min(0)).max())
    centre_local = c - fwd * 0.6 * R
    centre = o.matrix_world @ Vector(centre_local.tolist())
    if bone:
        e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    else:
        e.parent = o; e.parent_type = 'OBJECT'
    bpy.context.view_layer.update()
    e.matrix_world = Matrix.Translation(centre)
    return e


def lineart_setup(scene, objs, P):
    """Grease Pencil v3 Line Art on hair/face materials (material-mask bit 0), one modifier per heroine."""
    gpo = bpy.data.objects.get('NPR_lineart')
    if gpo is None:
        gp = bpy.data.grease_pencils_v3.new('NPR_lineart')
        gpo = bpy.data.objects.new('NPR_lineart', gp); scene.collection.objects.link(gpo)
    gp = gpo.data
    if not gp.layers: gp.layers.new('Lines')
    mat = bpy.data.materials.get('NPR_lineart_ink')
    if mat is None:
        mat = bpy.data.materials.new('NPR_lineart_ink'); bpy.data.materials.create_gpencil_data(mat)
    mat.grease_pencil.color = (*P['lineart_color'], 1.0)
    if not gp.materials: gp.materials.append(mat)
    for m in list(gpo.modifiers): gpo.modifiers.remove(m)
    for o in objs:
        md = gpo.modifiers.new('LA_' + o.name, 'LINEART')
        md.source_type = 'OBJECT'; md.source_object = o
        md.target_layer = gp.layers[0].name; md.target_material = mat
        md.use_contour = True; md.use_crease = True; md.use_material = True; md.use_intersection = False
        md.use_loose = False; md.use_edge_mark = False
        md.crease_threshold = __import__('math').radians(P['lineart_crease'])
        md.use_material_mask = True; md.use_material_mask_bits[0] = True
        md.use_back_face_culling = True
        md.radius = P['lineart_radius']
        md.opacity = 0.85
        md.stroke_depth_offset = 0.002
        md.show_viewport = False   # render-only: keeps frame_set()/viewport depsgraph cheap (Line Art is CPU-heavy)
    return gpo


def setup_object(o, P, ctrl):
    me = o.data
    # drop slots added by a previous run
    while len(me.materials) and me.materials[-1] and me.materials[-1].name.startswith('NPR_OL_'): me.materials.pop()
    while len(me.materials) and me.materials[-1] is None and o.get('npr_nslots') and len(me.materials) > o['npr_nslots']: me.materials.pop()
    nslots = len(me.materials); o['npr_nslots'] = nslots
    sub_flags, edge_w, ol_mats, report = [], [], [], {}
    for i, m in enumerate(list(me.materials)):
        if m is None or not m.use_nodes:
            sub_flags.append(False); edge_w.append(0.0); ol_mats.append(None); continue
        cls = classify(m.name)
        done = m.get('npr_class') == cls and m.node_tree.nodes.get('NPR_emit') is not None
        ok = build_material(m, cls, P, ctrl)
        report[m.name] = cls if ok else 'skipped'
        mm = m.get('mmd_material'); mmd = mm.to_dict() if mm is not None else {}
        enabled = bool(mmd.get('enabled_toon_edge', cls in ('face', 'skin', 'hair', 'cloth')))
        if cls in ('eye', 'eyehl', 'line', 'mouth') or '+' in m.name: enabled = False
        ew = float(mmd.get('edge_weight', 1.0)) if enabled else 0.0
        ec = mmd.get('edge_color', [0.1, 0.07, 0.08, 0.6])
        sub_flags.append(ok and cls in ('face', 'hair') and '+' not in m.name)
        edge_w.append(ew)
        ol_mats.append(outline_material(m, cls, P, ctrl, tuple(ec[:3]), ec[3] if len(ec) > 3 else 0.5) if enabled else None)
        if ol_mats[-1] is not None: ol_mats[-1].lineart.mat_occlusion = 0   # hull never occludes line art
        m.lineart.use_material_mask = ok and cls in ('face', 'hair') and '+' not in m.name
        m.lineart.use_material_mask_bits[0] = m.lineart.use_material_mask
    blank = bpy.data.materials.get('NPR_OL__none') or bpy.data.materials.new('NPR_OL__none')
    for olm in ol_mats: me.materials.append(olm or blank)
    # per-face attributes (data only, no topology change)
    mi = [0] * len(me.polygons); me.polygons.foreach_get('material_index', mi)
    for nm, vals, tp in (('npr_subdiv', [sub_flags[k] if k < len(sub_flags) else False for k in mi], 'BOOLEAN'),
                         ('npr_edge_w', [edge_w[k] if k < len(edge_w) else 0.0 for k in mi], 'FLOAT')):
        a = me.attributes.get(nm)
        if a is not None: me.attributes.remove(a)
        a = me.attributes.new(nm, tp, 'FACE'); a.data.foreach_set('value', vals)
    g = geo_group()
    mod = o.modifiers.get('NPR_geo') or o.modifiers.new('NPR_geo', 'NODES')
    mod.node_group = g
    hc = head_center_empty(o, P)
    if hc is not None: mod[_sock_id(g, 'Head Center')] = hc
    mod[_sock_id(g, 'Subdiv Level')] = int(P['subdiv'])
    mod[_sock_id(g, 'Outline Px')] = float(P['outline_px'])
    mod[_sock_id(g, 'Max Width')] = float(P['outline_max'])
    mod[_sock_id(g, 'Mat Offset')] = nslots
    mod[_sock_id(g, 'Outline')] = P['outline_px'] > 0
    # px -> metres at 1 m, follows scene camera lens; width is "pixels at 1920 wide"
    path = f'modifiers["NPR_geo"]["{_sock_id(g, "Px2m")}"]'
    try: o.driver_remove(path)
    except Exception: pass
    fc = o.driver_add(path); d = fc.driver; d.type = 'SCRIPTED'
    for vn, dp in (('lens', 'camera.data.lens'), ('sw', 'camera.data.sensor_width')):
        v = d.variables.new(); v.name = vn; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'SCENE'; v.targets[0].id = bpy.context.scene; v.targets[0].data_path = dp
    d.expression = 'sw/(lens*1920)'
    mod.show_viewport = False   # render-only (subdivision + hull); keeps frame_set()/viewport evaluation cheap
    # keep NPR_geo last
    while o.modifiers[-1] != mod:
        bpy.context.view_layer.objects.active = o
        o.modifiers.move(list(o.modifiers).index(mod), len(o.modifiers) - 1)
    return report


# ----------------------------------------------------------------------------- calibration
def _render_sockets(scene, frame, res, spp, want):
    """Render one small frame and return {name: numpy HxW (first channel)} for the named RL outputs."""
    import numpy as np
    r = scene.render; ee = scene.eevee
    saved = (r.resolution_x, r.resolution_y, r.resolution_percentage, ee.taa_render_samples, scene.use_nodes,
             r.use_compositing, scene.frame_current, r.filepath)
    had_tree = scene.node_tree is not None
    scene.use_nodes = True; nt = scene.node_tree
    pre = set(n.name for n in nt.nodes)
    rl = next((n for n in nt.nodes if n.type == 'R_LAYERS'), None) or nt.nodes.new('CompositorNodeRLayers')
    tmp = tempfile.mkdtemp(prefix='npr_cal_')
    fo = nt.nodes.new('CompositorNodeOutputFile'); fo.base_path = tmp
    fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'
    fo.file_slots.clear()
    for nm, sock in want.items():
        fo.file_slots.new(nm)
        src = rl.outputs.get(sock) if isinstance(sock, str) else sock
        nt.links.new(src, fo.inputs[nm])
    r.resolution_x, r.resolution_y, r.resolution_percentage = res[0], res[1], 100
    ee.taa_render_samples = spp; r.use_compositing = True
    scene.frame_set(frame)
    bpy.ops.render.render(write_still=False)
    out = {}
    for nm in want:
        fp = os.path.join(tmp, f'{nm}{frame:04d}.exr')
        img = bpy.data.images.load(fp)
        a = np.empty(len(img.pixels), np.float32); img.pixels.foreach_get(a)
        out[nm] = a.reshape(img.size[1], img.size[0], -1)
        bpy.data.images.remove(img)
    nt.nodes.remove(fo)
    for n in [n for n in nt.nodes if n.name not in pre]: nt.nodes.remove(n)
    (r.resolution_x, r.resolution_y, r.resolution_percentage, ee.taa_render_samples, scene.use_nodes,
     r.use_compositing, fc, r.filepath) = saved
    scene.frame_set(fc)
    return out


def calibrate_lref(scene, frames, res=(480, 270)):
    import numpy as np
    vl = bpy.context.view_layer
    added = []
    for nm in ('npr_lum', 'npr_mask'):
        if nm not in [a.name for a in vl.aovs]:
            a = vl.aovs.add(); a.name = nm; a.type = 'VALUE'; added.append(nm)
    ctrl = bpy.data.node_groups['NPR_CTRL']; vnode = ctrl.nodes['Lref']
    vnode.outputs[0].default_value = 1.0
    res_out = {}
    for f in frames:
        d = _render_sockets(scene, f, res, 4, {'lum': 'npr_lum', 'mask': 'npr_mask'})
        lum, mask = d['lum'][..., 0], d['mask'][..., 0] > 0.5
        n = int(mask.sum())
        lref = float(np.percentile(lum[mask], 85)) if n > 50 else 1.0
        res_out[f] = dict(lref=lref, pixels=n, p50=float(np.percentile(lum[mask], 50)) if n > 50 else None)
    for a in list(vl.aovs):
        if a.name in added: vl.aovs.remove(a)
    return res_out


def set_lref(values):
    ctrl = bpy.data.node_groups['NPR_CTRL']; sock = ctrl.nodes['Lref'].outputs[0]
    if ctrl.animation_data and ctrl.animation_data.action:
        ctrl.animation_data_clear()
    if len(values) == 1:
        sock.default_value = list(values.values())[0]; return
    for f, v in sorted(values.items()):
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
    constant_keys(ctrl)


def all_fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    try:
        out = [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        if out: return out
    except Exception: pass
    return list(getattr(ad.action, 'fcurves', []))


def constant_keys(idb, prefix=''):
    for fc in all_fcurves(idb):
        if fc.data_path.startswith(prefix):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def dominant_key_dir(scene):
    from mathutils import Vector
    best, bd = None, None
    for o in scene.objects:
        if o.type != 'LIGHT' or o.hide_render: continue
        if o.data.type == 'SUN':
            sc = o.data.energy * 50.0
        elif o.data.type == 'AREA' or o.data.type == 'SPOT':
            sc = o.data.energy
        else: continue
        if best is None or sc > best:
            best = sc; bd = (o.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()  # direction TO the light
    return tuple(bd) if bd else (0.3, 0.6, 0.75)


# ----------------------------------------------------------------------------- main entry
def apply(scene=None, **kw):
    scene = scene or bpy.context.scene
    P = dict(DEFAULTS); P.update({k: v for k, v in kw.items() if v is not None})
    if P['key_dir'] is None: P['key_dir'] = dominant_key_dir(scene)
    ctrl = ctrl_group(P)
    objs = [o for o in list(scene.objects) if is_character_mesh(o, P['include_props'])]
    report = {'objects': {}, 'params': {k: v for k, v in P.items() if k != 'calib_frames'}}
    for o in objs:
        report['objects'][o.name] = setup_object(o, P, ctrl)
    gpo = bpy.data.objects.get('NPR_lineart')
    if P['lineart'] and objs:
        lineart_setup(scene, objs, P)
    elif gpo is not None:
        gpo.hide_render = True
    if P['lref'] and P['lref'] > 0:
        set_lref({scene.frame_current: P['lref']}); report['lref'] = {'manual': P['lref']}
    else:
        # calib_map {key_frame: calib_frame}: e.g. key at each shot start, measured a few frames into the shot
        cmap = P.get('calib_map') or {f: f for f in (P['calib_frames'] or [scene.frame_current])}
        cal = calibrate_lref(scene, sorted(set(cmap.values())), P['calib_res'])
        set_lref({k: cal[c]['lref'] for k, c in cmap.items()}); report['lref'] = {k: cal[c] for k, c in cmap.items()}
    print('NPR_REPORT ' + json.dumps(report, ensure_ascii=False))
    return report


def _cli():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--save'); ap.add_argument('--calib-frames'); ap.add_argument('--lref', type=float, default=0.0)
    ap.add_argument('--outline-px', type=float); ap.add_argument('--subdiv', type=int); ap.add_argument('--rim', type=float)
    ap.add_argument('--hair-spec', type=float); ap.add_argument('--gain', type=float); ap.add_argument('--eye-glow', type=float)
    ap.add_argument('--style'); ap.add_argument('--no-lineart', action='store_true'); ap.add_argument('--face-sphere', type=float)
    ap.add_argument('--hair-lit', type=float); ap.add_argument('--hair-white', type=float); ap.add_argument('--lineart-radius', type=float)
    ap.add_argument('--shadow-tint'); ap.add_argument('--skin-shadow-tint'); ap.add_argument('--include-props', action='store_true')
    a = ap.parse_args(argv)
    kw = dict(lref=a.lref, outline_px=a.outline_px, subdiv=a.subdiv, rim=a.rim, hair_spec=a.hair_spec, gain=a.gain,
              eye_glow=a.eye_glow, include_props=a.include_props, style=a.style, face_sphere=a.face_sphere,
              hair_lit=a.hair_lit, hair_white=a.hair_white, lineart_radius=a.lineart_radius)
    if a.no_lineart: kw['lineart'] = False
    if a.calib_frames: kw['calib_frames'] = [int(x) for x in a.calib_frames.split(',')]
    if a.shadow_tint: kw['shadow_tint'] = tuple(float(x) for x in a.shadow_tint.split(','))
    if a.skin_shadow_tint: kw['skin_shadow_tint'] = tuple(float(x) for x in a.skin_shadow_tint.split(','))
    apply(bpy.context.scene, **kw)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, copy=True, relative_remap=True)


if __name__ == '__main__':
    _cli()
