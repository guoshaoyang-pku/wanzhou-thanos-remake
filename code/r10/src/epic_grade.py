"""epic_grade.py — "epic" light & post for any segment .blend (Blender 4.5 compositor).

Inserts an EPIC_ node chain between whatever currently feeds the Composite (and Viewer) node and
the Composite itself, so existing per-segment grades are kept and run first. Idempotent: old EPIC_
nodes are removed and the original link restored before rebuilding. Does not touch cameras,
animation, objects or materials (optional 3D beam cards are a separate, opt-in collection).

Chain (scene-linear, before the view transform):
  in -> Fog Glow (high threshold = P96 of frame luminance, auto) -> anamorphic Streaks (P99.7)
     -> screen-space Sun Beams from the bright source (auto: centroid of the hottest pixels,
        else projected sun light) -> teal/orange split tone (shadows blue-purple, highlights gold,
        pivots relative to median luminance) + CDL contrast + saturation
     -> Lens Distortion dispersion (chromatic aberration) -> soft elliptical vignette -> out
Thresholds/pivots/source come from a quick 480x270 calibration render of the incoming image at
`calib_frames` (keyframed constant when several frames are given). `strength` scales everything.

CLI:  Blender -b IN.blend --python epic_grade.py -- [--save OUT.blend] [--calib-frames 1052]
        [--strength 1.0] [--bloom 1.0] [--streak 1.0] [--beams 1.0] [--dispersion 0.012]
        [--vignette 0.35] [--split 1.0] [--beam-cards]
Python: import epic_grade; epic_grade.apply(bpy.context.scene, strength=1.2, calib_frames=[1052])
"""
import bpy, os, sys, json, tempfile

DEFAULTS = dict(shots=None, calib_frames=None, cool=0.0, cool_rgb=(0.93, 0.98, 1.08), warm_rgb=(1.14, 1.0, 0.80), warm_size=0.45, sunglow=0.0, strength=1.0, bloom=1.0, streak=1.0, ghosts=0.0, beams=1.0, dispersion=0.012,
                vignette=0.35, split=1.0, sat=1.08, contrast=1.10, source=None, beam_cards=False,
                lo_tint=(0.84, 0.86, 1.14), hi_tint=(1.12, 1.00, 0.80), calib_res=(480, 270))


def _final_targets(nt):
    return [n for n in nt.nodes if n.type in ('COMPOSITE', 'VIEWER') and not n.name.startswith('EPIC_')]


def _strip(nt):
    """remove old EPIC_ nodes and restore the original upstream link."""
    ups = {}
    for n in nt.nodes:
        if n.name == 'EPIC_in' and n.inputs[0].is_linked:
            ups['src'] = n.inputs[0].links[0].from_socket
    for n in [n for n in nt.nodes if n.name.startswith('EPIC_')]: nt.nodes.remove(n)
    if 'src' in ups:
        for t in _final_targets(nt): nt.links.new(ups['src'], t.inputs[0])


def _upstream(scene):
    scene.use_nodes = True; nt = scene.node_tree
    _strip(nt)
    comp = next((n for n in nt.nodes if n.type == 'COMPOSITE'), None)
    if comp is None:
        comp = nt.nodes.new('CompositorNodeComposite')
    if comp.inputs[0].is_linked:
        src = comp.inputs[0].links[0].from_socket
    else:
        rl = next((n for n in nt.nodes if n.type == 'R_LAYERS'), None) or nt.nodes.new('CompositorNodeRLayers')
        src = rl.outputs['Image']
    return nt, comp, src


def _measure(scene, src, frames, res):
    import numpy as np
    nt = scene.node_tree; r = scene.render; ee = scene.eevee
    saved = (r.resolution_x, r.resolution_y, r.resolution_percentage, ee.taa_render_samples, r.use_compositing, scene.frame_current)
    tmp = tempfile.mkdtemp(prefix='epic_cal_')
    fo = nt.nodes.new('CompositorNodeOutputFile'); fo.base_path = tmp
    fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'
    fo.file_slots.clear(); fo.file_slots.new('img'); nt.links.new(src, fo.inputs['img'])
    r.resolution_x, r.resolution_y, r.resolution_percentage = res[0], res[1], 100
    ee.taa_render_samples = 4; r.use_compositing = True
    out = {}
    for f in frames:
        scene.frame_set(f); bpy.ops.render.render(write_still=False)
        img = bpy.data.images.load(os.path.join(tmp, f'img{f:04d}.exr'))
        a = np.empty(len(img.pixels), np.float32); img.pixels.foreach_get(a)
        a = a.reshape(img.size[1], img.size[0], -1)[..., :3]; bpy.data.images.remove(img)
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        p = {q: float(np.percentile(lum, q)) for q in (10, 50, 96, 99.7)}
        hot = lum >= np.percentile(lum, 99.5)
        ys, xs = np.nonzero(hot)  # image rows are bottom-up in Blender pixels
        w = lum[hot]
        cx = float((xs * w).sum() / w.sum() / lum.shape[1]); cy = float((ys * w).sum() / w.sum() / lum.shape[0])
        out[f] = dict(p10=p[10], p50=p[50], p96=p[96], p997=p[99.7], hot_xy=(round(cx, 3), round(cy, 3)),
                      hot_ratio=p[99.7] / max(p[50], 1e-5))
    nt.nodes.remove(fo)
    r.resolution_x, r.resolution_y, r.resolution_percentage, ee.taa_render_samples, r.use_compositing, fc = saved
    scene.frame_set(fc)
    return out


def _sun_source(scene, frame):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render]
    if not suns or scene.camera is None: return None
    sun = max(suns, key=lambda o: o.data.energy)
    scene.frame_set(frame)
    d = (sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()
    cam = scene.camera
    p = world_to_camera_view(scene, cam, cam.matrix_world.translation + d * 1000.0)
    if p.z <= 0: return None
    return (p.x, p.y)


def build(scene, P, cal):
    nt, comp, src = _upstream(scene)
    N, L = nt.nodes, nt.links
    k = P['strength']
    x0 = comp.location.x; y0 = comp.location.y - 600
    comp.location.x += 2600
    for t in _final_targets(nt):
        if t is not comp: t.location.x += 2600
    col = [0]

    def node(t, nm, **kw):
        n = N.new(t); n.name = n.label = 'EPIC_' + nm; n.location = (x0 + col[0] * 180, y0 - (len(nm) % 3) * 40)
        col[0] += 1
        for a, v in kw.items(): setattr(n, a, v)
        return n

    def addmix(a, b, fac, op='ADD', nm='add'):
        m = node('CompositorNodeMixRGB', nm, blend_type=op)
        m.inputs[0].default_value = fac; L.new(a, m.inputs[1]); L.new(b, m.inputs[2])
        return m.outputs[0]

    inp = node('CompositorNodeMixRGB', 'in', blend_type='MIX'); inp.inputs[0].default_value = 0.0
    L.new(src, inp.inputs[1]); L.new(src, inp.inputs[2])
    img = inp.outputs[0]
    first = cal[min(cal)]
    # --- bloom (fog glow), threshold from luminance percentile
    fg = node('CompositorNodeGlare', 'fog_glow', glare_type='FOG_GLOW', quality='HIGH')
    L.new(img, fg.inputs['Image'])
    fg.inputs['Threshold'].default_value = max(first['p96'], 2.5 * first['p50'])
    fg.inputs['Smoothness'].default_value = 0.6
    fg.inputs['Size'].default_value = 0.85
    fg.inputs['Strength'].default_value = 1.0
    fg.inputs['Saturation'].default_value = 1.1
    fg.inputs['Tint'].default_value = (1.0, 0.86, 0.68, 1)
    img = addmix(img, fg.outputs['Glare'], 0.45 * k * P['bloom'], 'ADD', 'bloom_add')
    # --- anamorphic streaks on the hottest points only
    st = node('CompositorNodeGlare', 'streaks', glare_type='STREAKS', quality='MEDIUM')
    L.new(img, st.inputs['Image'])
    st.inputs['Threshold'].default_value = max(first['p997'], 3.0 * first['p50'])
    st.inputs['Streaks'].default_value = 2; st.inputs['Streaks Angle'].default_value = 0.0
    st.inputs['Fade'].default_value = 0.93; st.inputs['Iterations'].default_value = 4
    st.inputs['Tint'].default_value = (1.0, 0.82, 0.62, 1)
    img = addmix(img, st.outputs['Glare'], 0.15 * k * P['streak'], 'ADD', 'streak_add')
    # --- lens ghosts / flare spots from the hottest source
    if P['ghosts'] > 0:
        gh = node('CompositorNodeGlare', 'ghosts', glare_type='GHOSTS', quality='HIGH')
        L.new(img, gh.inputs['Image'])
        gh.inputs['Threshold'].default_value = max(first['p997'], 4.0 * first['p50'])
        gh.inputs['Iterations'].default_value = 4; gh.inputs['Color Modulation'].default_value = 0.35
        gh.inputs['Tint'].default_value = (1.0, 0.85, 0.7, 1)
        img = addmix(img, gh.outputs['Glare'], 0.30 * k * P['ghosts'], 'ADD', 'ghost_add')
    # --- screen-space sun beams from the bright source
    if P['beams'] > 0:
        sb = node('CompositorNodeSunBeams', 'sunbeams')
        L.new(fg.outputs['Highlights'], sb.inputs['Image'])
        srcxy = P['source']
        if srcxy is None:
            srcxy = first['hot_xy'] if first['hot_ratio'] > 6.0 else (_sun_source(scene, min(cal)) or (0.5, 1.1))
        try:
            sb.inputs['Source'].default_value = (srcxy[0], srcxy[1], 0)
            sb.inputs['Length'].default_value = 0.16
        except Exception:
            sb.source = srcxy; sb.ray_length = 0.16
        bt = node('CompositorNodeMixRGB', 'beam_tint', blend_type='MULTIPLY'); bt.inputs[0].default_value = 1.0
        L.new(sb.outputs[0], bt.inputs[1]); bt.inputs[2].default_value = (1.0, 0.80, 0.55, 1)
        img = addmix(img, bt.outputs[0], 0.6 * k * P['beams'], 'ADD', 'beam_add')
        P['_beam_source'] = srcxy
    # --- split tone: shadows blue-purple, highlights gold (pivots relative to median luminance)
    lum = node('CompositorNodeRGBToBW', 'lum'); L.new(img, lum.inputs[0])
    med = max(first['p50'], 1e-4)
    hi = node('CompositorNodeMapRange', 'hi_mask', use_clamp=True); L.new(lum.outputs[0], hi.inputs[0])
    hi.inputs[1].default_value = med * 0.9; hi.inputs[2].default_value = med * 5.0
    lo = node('CompositorNodeMapRange', 'lo_mask', use_clamp=True); L.new(lum.outputs[0], lo.inputs[0])
    lo.inputs[1].default_value = med * 0.12; lo.inputs[2].default_value = med * 1.0
    lo.inputs[3].default_value = 1.0; lo.inputs[4].default_value = 0.0
    sk = min(1.0, 0.85 * k * P['split'])
    for nm, mask, tint in (('hi', hi, P['hi_tint']), ('lo', lo, P['lo_tint'])):
        f = node('CompositorNodeMath', nm + '_fac', operation='MULTIPLY'); L.new(mask.outputs[0], f.inputs[0]); f.inputs[1].default_value = sk
        m = node('CompositorNodeMixRGB', nm + '_tint', blend_type='MULTIPLY'); L.new(f.outputs[0], m.inputs[0])
        L.new(img, m.inputs[1]); m.inputs[2].default_value = (*tint, 1); img = m.outputs[0]
    # --- stormy cool base + warm gold only around the (projected) back-sun
    cl = node('CompositorNodeMixRGB', 'cool', blend_type='MULTIPLY'); cl.inputs[0].default_value = 1.0
    L.new(img, cl.inputs[1]); cc = P['cool_rgb']; ck = P['cool']
    cl.inputs[2].default_value = tuple(1 + (c - 1) * ck for c in cc) + (1,); img = cl.outputs[0]
    em = node('CompositorNodeEllipseMask', 'sunwarm_mask')
    em.inputs['Mask'].default_value = 0.0; em.inputs['Value'].default_value = 1.0
    pv = em.inputs['Position'].default_value; em.inputs['Position'].default_value = (0.5, 1.2, 0)[:len(pv)]
    sv = em.inputs['Size'].default_value; em.inputs['Size'].default_value = (P['warm_size'], P['warm_size'] * 1.2, 0)[:len(sv)]
    eb = node('CompositorNodeBlur', 'sunwarm_blur', filter_type='FAST_GAUSS'); L.new(em.outputs[0], eb.inputs['Image'])
    rx = scene.render.resolution_x * scene.render.resolution_percentage / 100
    bv = eb.inputs['Size'].default_value; eb.inputs['Size'].default_value = tuple([rx * 0.12] * len(bv))
    ef = node('CompositorNodeMath', 'sunwarm_fac', operation='MULTIPLY'); L.new(eb.outputs[0], ef.inputs[0]); ef.inputs[1].default_value = 0.0
    sw = node('CompositorNodeMixRGB', 'sunwarm', blend_type='MULTIPLY'); L.new(ef.outputs[0], sw.inputs[0])
    L.new(img, sw.inputs[1]); sw.inputs[2].default_value = (*P['warm_rgb'], 1); img = sw.outputs[0]
    # 'sun hidden in cloud': a soft additive bright patch at the projected sun (replaces the old sun-disk object)
    sg = node('CompositorNodeMixRGB', 'sunglow', blend_type='ADD'); L.new(ef.outputs[0], sg.inputs[0])
    L.new(img, sg.inputs[1]); sg.inputs[2].default_value = (0, 0, 0, 1); img = sg.outputs[0]
    # --- contrast (CDL power around the median) + saturation
    cb = node('CompositorNodeColorBalance', 'cdl', correction_method='OFFSET_POWER_SLOPE')
    L.new(img, cb.inputs['Image'])
    pw = 1.0 + (P['contrast'] - 1.0) * k
    # power>1 darkens: pre-scale with slope so the median stays put: (med*s)^pw = med -> s = med^(1/pw-1)
    s = med ** (1.0 / pw - 1.0)
    cb.inputs['Color Power'].default_value = (pw, pw, pw, 1)
    cb.inputs['Color Slope'].default_value = (s, s, s, 1)
    img = cb.outputs[0]
    hs = node('CompositorNodeHueSat', 'sat'); L.new(img, hs.inputs['Image'])
    hs.inputs['Saturation'].default_value = 1.0 + (P['sat'] - 1.0) * k; img = hs.outputs[0]
    # --- chromatic aberration
    if P['dispersion'] > 0:
        ld = node('CompositorNodeLensdist', 'dispersion'); L.new(img, ld.inputs['Image'])
        ld.inputs['Distortion'].default_value = 0.0
        ld.inputs['Dispersion'].default_value = min(0.06, P['dispersion'] * k)
        ld.inputs['Jitter'].default_value = False; ld.inputs['Fit'].default_value = False
        img = ld.outputs[0]
    # --- vignette: blurred ellipse, multiply
    if P['vignette'] > 0:
        el = node('CompositorNodeEllipseMask', 'vig_ellipse')
        el.inputs['Mask'].default_value = 0.0; el.inputs['Value'].default_value = 1.0
        el.inputs['Position'].default_value = (0.5, 0.5, 0) if len(el.inputs['Position'].default_value) == 3 else (0.5, 0.5)
        sz = el.inputs['Size'].default_value
        el.inputs['Size'].default_value = (1.05, 0.95, 0)[:len(sz)]
        bl = node('CompositorNodeBlur', 'vig_blur', filter_type='FAST_GAUSS')
        L.new(el.outputs[0], bl.inputs['Image'])
        rx = scene.render.resolution_x * scene.render.resolution_percentage / 100
        bv = bl.inputs['Size'].default_value; bl.inputs['Size'].default_value = tuple([rx * 0.22] * len(bv))
        mr = node('CompositorNodeMapRange', 'vig_level', use_clamp=True); L.new(bl.outputs[0], mr.inputs[0])
        mr.inputs[3].default_value = 1.0 - min(0.8, P['vignette'] * k); mr.inputs[4].default_value = 1.0
        vm = node('CompositorNodeMixRGB', 'vig_mul', blend_type='MULTIPLY'); vm.inputs[0].default_value = 1.0
        L.new(img, vm.inputs[1]); L.new(mr.outputs[0], vm.inputs[2]); img = vm.outputs[0]
    outn = node('CompositorNodeMixRGB', 'out', blend_type='MIX'); outn.inputs[0].default_value = 0.0
    L.new(img, outn.inputs[1]); L.new(img, outn.inputs[2])
    for t in _final_targets(nt): L.new(outn.outputs[0], t.inputs[0])
    scene.render.use_compositing = True
    # keyframe the auto thresholds per calibration frame (constant) when several frames are given
    if len(cal) > 1 and not P.get('_shots'):
        for f, c in sorted(cal.items()):
            fg.inputs['Threshold'].default_value = max(c['p96'], 2.5 * c['p50'])
            fg.inputs['Threshold'].keyframe_insert('default_value', frame=f)
            st.inputs['Threshold'].default_value = max(c['p997'], 3.0 * c['p50'])
            st.inputs['Threshold'].keyframe_insert('default_value', frame=f)
    return nt


def shot_values(scene, P, c, calib_frame):
    """All per-shot values of the chain, as [(node, input index, value)]; same formulas as build()."""
    k = P['strength']; med = max(c['p50'], 1e-4)
    pw = 1.0 + (P['contrast'] - 1.0) * k; sl = med ** (1.0 / pw - 1.0)
    srcxy = P['source'] or (c['hot_xy'] if c['hot_ratio'] > 6.0 else (_sun_source(scene, calib_frame) or (0.5, 1.1)))
    v = [('EPIC_fog_glow', 'Threshold', max(c['p96'], 2.5 * c['p50'])), ('EPIC_bloom_add', 0, 0.45 * k * P['bloom']),
         ('EPIC_streaks', 'Threshold', max(c['p997'], 3.0 * c['p50'])), ('EPIC_streak_add', 0, 0.15 * k * P['streak']),
         ('EPIC_ghosts', 'Threshold', max(c['p997'], 4.0 * c['p50'])), ('EPIC_ghost_add', 0, 0.30 * k * P['ghosts']),
         ('EPIC_sunbeams', 'Source', (srcxy[0], srcxy[1], 0)), ('EPIC_beam_add', 0, 0.6 * k * P['beams']),
         ('EPIC_hi_mask', 1, med * 0.9), ('EPIC_hi_mask', 2, med * 5.0), ('EPIC_lo_mask', 1, med * 0.12), ('EPIC_lo_mask', 2, med),
         ('EPIC_hi_fac', 1, min(1.0, 0.85 * k * P['split'])), ('EPIC_lo_fac', 1, min(1.0, 0.85 * k * P['split'])),
         ('EPIC_cdl', 'Color Power', (pw, pw, pw, 1)), ('EPIC_cdl', 'Color Slope', (sl, sl, sl, 1)),
         ('EPIC_sat', 'Saturation', 1.0 + (P['sat'] - 1.0) * k),
         ('EPIC_dispersion', 'Dispersion', min(0.06, P['dispersion'] * k)),
         ('EPIC_vig_level', 3, 1.0 - min(0.8, P['vignette'] * k)),
         ('EPIC_cool', 2, tuple(1 + (c - 1) * P['cool'] for c in P['cool_rgb']) + (1,)),
         ('EPIC_sunglow', 2, tuple(c * med * P['sunglow'] for c in P['warm_rgb']) + (1,))]
    return v


def key_frames(scene, nt, per_frame):
    """per-frame keys: {f: dict(xy=(x,y), vis=bool, beam=fac, ghost=fac, warm=fac)} -> sun-beam source and strength,
    ghost strength and the warm-gold patch follow the projected back-sun; off when the sun is out of frame."""
    sb = nt.nodes.get('EPIC_sunbeams'); ba = nt.nodes.get('EPIC_beam_add'); ga = nt.nodes.get('EPIC_ghost_add')
    em = nt.nodes.get('EPIC_sunwarm_mask'); ef = nt.nodes.get('EPIC_sunwarm_fac')
    for f, d in sorted(per_frame.items()):
        x, y = d['xy']
        if sb is not None:
            i = sb.inputs['Source']; i.default_value = (x, y, 0)[:len(i.default_value)]; i.keyframe_insert('default_value', frame=f)
        if ba is not None: ba.inputs[0].default_value = d['beam']; ba.inputs[0].keyframe_insert('default_value', frame=f)
        if ga is not None: ga.inputs[0].default_value = d['ghost']; ga.inputs[0].keyframe_insert('default_value', frame=f)
        if em is not None:
            i = em.inputs['Position']; i.default_value = (x, y, 0)[:len(i.default_value)]; i.keyframe_insert('default_value', frame=f)
        if ef is not None: ef.inputs[1].default_value = d['warm']; ef.inputs[1].keyframe_insert('default_value', frame=f)
    ad = nt.animation_data
    if ad and ad.action:
        try: fcs = [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        except Exception: fcs = list(ad.action.fcurves)
        for fc in fcs:
            if 'EPIC_' in fc.data_path:
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'


def key_shots(scene, nt, shots, P0, cal):
    """shots: [{'start': f, 'calib': fc, 'P': {...overrides}}] -> constant keys at each shot start."""
    rep = []
    for sh in sorted(shots, key=lambda x: x['start']):
        P = dict(P0); P.update(sh.get('P') or {})
        for nm, sock, val in shot_values(scene, P, cal[sh['calib']], sh['calib']):
            n = nt.nodes.get(nm)
            if n is None: continue
            i = n.inputs[sock]
            if isinstance(val, tuple): val = tuple(val[:len(i.default_value)])
            i.default_value = val
            i.keyframe_insert('default_value', frame=sh['start'])
        rep.append(dict(start=sh['start'], calib=sh['calib'], strength=P['strength'], contrast=P['contrast']))
    ad = nt.animation_data
    if ad and ad.action:
        try: fcs = [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        except Exception: fcs = list(ad.action.fcurves)
        for fc in fcs:
            if 'EPIC_' in fc.data_path:
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return rep


def beam_cards(scene, P, cal):
    """opt-in 3D beam cards: 5 long additive planes along the key sun direction, in collection EPIC_beams."""
    from mathutils import Vector, Matrix
    import random
    col = bpy.data.collections.get('EPIC_beams') or bpy.data.collections.new('EPIC_beams')
    if col.name not in scene.collection.children: scene.collection.children.link(col)
    for o in list(col.objects): bpy.data.objects.remove(o)
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if not suns or not scene.camera: return
    sun = max(suns, key=lambda o: o.data.energy)
    d = (sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()
    m = bpy.data.materials.get('EPIC_beam') or bpy.data.materials.new('EPIC_beam')
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sep.inputs[0])
    g = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(sep.outputs['Y'], g.inputs[0])
    g.inputs[3].default_value = 0.0; g.inputs[4].default_value = 1.0
    xw = nt.nodes.new('ShaderNodeMath'); xw.operation = 'PINGPONG'; xw.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs['X'], xw.inputs[0])
    f = nt.nodes.new('ShaderNodeMath'); f.operation = 'MULTIPLY'; nt.links.new(g.outputs[0], f.inputs[0]); nt.links.new(xw.outputs[0], f.inputs[1])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.78, 0.5, 1)
    nt.links.new(f.outputs[0], em.inputs['Strength'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ad = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], o_.inputs[0])
    m.surface_render_method = 'BLENDED'
    cam = scene.camera.matrix_world
    fwd = (cam.to_quaternion() @ Vector((0, 0, -1))).normalized()
    random.seed(7)
    for i in range(5):
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        o = bpy.context.active_object; o.name = f'EPIC_beam_{i}'
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
        o.data.materials.append(m)
        c = cam.translation + fwd * (6 + 3 * i) + Vector((random.uniform(-3, 3), random.uniform(-3, 3), 0))
        z = d; x = z.cross(fwd).normalized(); y = z.cross(x)
        o.matrix_world = Matrix.Translation(c) @ Matrix((x, -y, z)).transposed().to_4x4() @ Matrix.Diagonal((0.4 + 0.3 * random.random(), 30, 1, 1))
        o.visible_shadow = False
        em.inputs['Strength'].default_value = 0.4 * P['strength']


def apply(scene=None, **kw):
    scene = scene or bpy.context.scene
    P = dict(DEFAULTS); P.update({k: v for k, v in kw.items() if v is not None})
    nt, comp, src = _upstream(scene)
    shots = P.get('shots')
    if nt.animation_data and nt.animation_data.action:   # drop keys of a previous EPIC run
        try: fcs = [(cb, fc) for l in nt.animation_data.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        except Exception: fcs = [(nt.animation_data.action, fc) for fc in nt.animation_data.action.fcurves]
        for cb, fc in fcs:
            if 'EPIC_' in fc.data_path: cb.fcurves.remove(fc)
    frames = sorted({sh['calib'] for sh in shots}) if shots else (P['calib_frames'] or [scene.frame_current])
    cal = _measure(scene, src, frames, P['calib_res'])
    P['_shots'] = bool(shots)
    build(scene, P, cal)
    if shots: P['_keyed'] = key_shots(scene, scene.node_tree, shots, P, cal)
    if P['beam_cards']: beam_cards(scene, P, cal)
    rep = dict(calibration=cal, beam_source=P.get('_beam_source'), keyed=P.get('_keyed'), params={k: v for k, v in P.items() if not k.startswith('_') and k != 'shots'})
    print('EPIC_REPORT ' + json.dumps(rep))
    return rep


def _cli():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--save'); ap.add_argument('--calib-frames')
    for a in ('strength', 'bloom', 'streak', 'ghosts', 'beams', 'dispersion', 'vignette', 'split', 'sat', 'contrast'):
        ap.add_argument('--' + a, type=float)
    ap.add_argument('--source'); ap.add_argument('--beam-cards', action='store_true')
    a = ap.parse_args(argv)
    kw = {k: getattr(a, k) for k in ('strength', 'bloom', 'streak', 'ghosts', 'beams', 'dispersion', 'vignette', 'split', 'sat', 'contrast')}
    kw['beam_cards'] = a.beam_cards
    if a.calib_frames: kw['calib_frames'] = [int(x) for x in a.calib_frames.split(',')]
    if a.source: kw['source'] = tuple(float(x) for x in a.source.split(','))
    apply(bpy.context.scene, **kw)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, copy=True, relative_remap=True)


if __name__ == '__main__':
    _cli()
