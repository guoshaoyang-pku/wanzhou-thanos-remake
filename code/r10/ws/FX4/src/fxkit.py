# FX kit shared by FX4 scripts (extracted from FX3/round2/src/apply_fx.py, same node graphs).
# Executed inside apply_fx.py via exec(); expects globals: bpy, s, O, COL, F0, F1, RNG, LOG, V, M, Q, math, random, bmesh.
def link(o):
    COL.objects.link(o); return o

def keyvis(o, on_ranges):
    """hide_render keyed CONSTANT: visible only inside the given inclusive [a,b] ranges."""
    if o.animation_data and o.animation_data.action:
        for fc in list(o.animation_data.action.fcurves):
            if fc.data_path == 'hide_render': o.animation_data.action.fcurves.remove(fc)
    vis = lambda f: any(a <= f <= b for a, b in on_ranges)
    prev = None
    for f in range(F0 - 1, F1 + 2):
        if vis(f) != prev:
            o.hide_render = not vis(f); o.keyframe_insert('hide_render', frame=f); prev = vis(f)
    o.hide_render = True
    for fc in o.animation_data.action.fcurves:
        if fc.data_path == 'hide_render':
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

def keyval(sock, pts, interp='LINEAR'):
    """key a node socket default_value on (frame, value) pairs (values held outside)."""
    for f, v in pts:
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f)

def set_interp(idblock, interp='LINEAR'):
    ad = idblock.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for k in fc.keyframe_points:
                if k.interpolation != 'CONSTANT': k.interpolation = interp

def cam_frame(f, cam=None):
    s.frame_set(f); c = cam or s.camera; mw = c.matrix_world; R = mw.to_3x3().normalized()
    fwd = R @ V((0, 0, -1)); right = R @ V((1, 0, 0)); up = R @ V((0, 1, 0))
    hw_per_d = (c.data.sensor_width / 2) / c.data.lens
    return dict(cam=c, loc=mw.translation.copy(), fwd=fwd, right=right, up=up, k=hw_per_d,
                aspect=s.render.resolution_y / s.render.resolution_x)

def scr(cf, u, v, d):
    hw = d * cf['k']; hh = hw * cf['aspect']
    return cf['loc'] + cf['fwd'] * d + cf['right'] * ((u - .5) * 2 * hw) + cf['up'] * ((.5 - v) * 2 * hh)

def depth(cf, p):
    return (V(p) - cf['loc']).dot(cf['fwd'])

def new_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    try: m.use_transparency_overlap = True
    except Exception: pass
    return m, nt

def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k == 'op': n.operation = v
        elif k == 'name': n.name = n.label = v
        elif k == 'dt': n.data_type = v
        elif k == 'it': n.interpolation_type = v
        else: setattr(n, k, v)
    return n

def math_(nt, op, a, b=None, c=None, clamp=False):
    n = N(nt, 'ShaderNodeMath', op=op); n.use_clamp = clamp
    for i, x in enumerate([a, b, c]):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]

def value(nt, name, v):
    n = N(nt, 'ShaderNodeValue', name=name); n.outputs[0].default_value = v; return n.outputs[0]

def smooth_ramp(nt, x, a, b):
    """0 at x<=a, 1 at x>=b (smoothstep); a,b may be sockets or floats."""
    n = N(nt, 'ShaderNodeMapRange', it='SMOOTHSTEP'); n.clamp = True
    nt.links.new(x, n.inputs['Value'])
    for sock, val in (('From Min', a), ('From Max', b)):
        if isinstance(val, (int, float)): n.inputs[sock].default_value = val
        else: nt.links.new(val, n.inputs[sock])
    n.inputs['To Min'].default_value = 0; n.inputs['To Max'].default_value = 1
    return n.outputs[0]

def add_emit_out(nt, color, strength):
    em = N(nt, 'ShaderNodeEmission')
    if isinstance(color, tuple): em.inputs['Color'].default_value = (*color, 1)
    else: nt.links.new(color, em.inputs['Color'])
    nt.links.new(strength, em.inputs['Strength'])
    tr = N(nt, 'ShaderNodeBsdfTransparent'); ad = N(nt, 'ShaderNodeAddShader'); out = N(nt, 'ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])

def mix_col(nt, fac, c0, c1):
    n = N(nt, 'ShaderNodeMix', dt='RGBA'); n.clamp_factor = True
    nt.links.new(fac, n.inputs['Factor'])
    n.inputs[6].default_value = (*c0, 1); n.inputs[7].default_value = (*c1, 1)
    return n.outputs[2]

def uv_xy(nt):
    tc = N(nt, 'ShaderNodeTexCoord'); sp = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'], sp.inputs[0])
    return sp.outputs[0], sp.outputs[1]

def noise1(nt, x, y, scale, seed, detail=3, w=None):
    cx = N(nt, 'ShaderNodeCombineXYZ'); nt.links.new(x, cx.inputs[0]); nt.links.new(y, cx.inputs[1]); cx.inputs[2].default_value = seed
    nz = N(nt, 'ShaderNodeTexNoise'); nz.noise_dimensions = '4D' if w is not None else '3D'
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    if w is not None: nt.links.new(w, nz.inputs['W'])
    nt.links.new(cx.outputs[0], nz.inputs['Vector']); return nz.outputs['Fac']

def mat_beam(name, core=(1, 1, 1), edge=(.12, .42, 1.0), kcore=7.0, khalo=1.3, pcore=10.0, endfade=.12, grain=.5, seed=0.0):
    """Light streak on a UV ribbon (u along, v across). Animated by I (intensity), S (head sweep), T (tail erase)."""
    m, nt = new_mat(name); u, v = uv_xy(nt)
    I = value(nt, 'I', 1.0); S = value(nt, 'S', 2.0); T = value(nt, 'T', -1.0)
    across = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'ABSOLUTE', math_(nt, 'MULTIPLY_ADD', v, 2.0, -1.0)))
    corem = math_(nt, 'POWER', across, pcore); halo = math_(nt, 'POWER', across, 2.2)
    ends = math_(nt, 'MULTIPLY', smooth_ramp(nt, u, 0.0, endfade), smooth_ramp(nt, math_(nt, 'SUBTRACT', 1.0, u), 0.0, endfade * .6))
    head = math_(nt, 'SUBTRACT', 1.0, smooth_ramp(nt, u, math_(nt, 'SUBTRACT', S, .12), S))
    tail = smooth_ramp(nt, u, T, math_(nt, 'ADD', T, .25))
    nz = noise1(nt, math_(nt, 'MULTIPLY', u, 9.0), math_(nt, 'MULTIPLY', v, .5), 2.5, seed)
    var = math_(nt, 'MULTIPLY_ADD', nz, grain * 2, 1 - grain)
    prof = math_(nt, 'ADD', math_(nt, 'MULTIPLY', corem, kcore), math_(nt, 'MULTIPLY', halo, khalo))
    st = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', prof, ends), math_(nt, 'MULTIPLY', head, tail)), math_(nt, 'MULTIPLY', var, I))
    add_emit_out(nt, mix_col(nt, math_(nt, 'POWER', across, 4.0), edge, core), st)
    return m

def mat_ring(name, col=(.78, .9, 1.0), edge=(.35, .62, 1.0), seed=0.0):
    """Expanding shock ring: annulus UV (u around, v 0=inner .. 1=outer). Bright inner rim, transparent outward falloff, wispy noise."""
    m, nt = new_mat(name); u, v = uv_xy(nt); I = value(nt, 'I', 1.0)
    rim = math_(nt, 'MULTIPLY', smooth_ramp(nt, v, 0.0, .06), math_(nt, 'POWER', math_(nt, 'SUBTRACT', 1.0, v, clamp=True), 6.0))
    nz = noise1(nt, math_(nt, 'MULTIPLY', u, 14.0), math_(nt, 'MULTIPLY', v, 1.5), 1.6, seed, detail=4)
    wisp = math_(nt, 'MULTIPLY_ADD', nz, 1.6, -.25, clamp=True)
    st = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', rim, wisp), I)
    add_emit_out(nt, mix_col(nt, smooth_ramp(nt, v, .05, .5), col, edge), st)
    return m

def mat_flame(name, core=(.85, 1.0, 1.0), edge=(.05, .55, 1.0), seed=0.0, freq=5.0):
    """Energy wing / flame tongue on a ribbon: ragged animated edge (4D noise, W keyed = time)."""
    m, nt = new_mat(name); u, v = uv_xy(nt); I = value(nt, 'I', 1.0); TM = value(nt, 'TIME', 0.0)
    across = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'ABSOLUTE', math_(nt, 'MULTIPLY_ADD', v, 2.0, -1.0)))
    nz = noise1(nt, math_(nt, 'MULTIPLY', u, freq), math_(nt, 'MULTIPLY', v, 1.2), 1.8, seed, detail=5, w=TM)
    thr = math_(nt, 'MULTIPLY_ADD', nz, -.9, .75)            # noisy threshold: tongues
    shape = smooth_ramp(nt, across, thr, math_(nt, 'ADD', thr, .22))
    ends = math_(nt, 'MULTIPLY', smooth_ramp(nt, u, 0.0, .18), smooth_ramp(nt, math_(nt, 'SUBTRACT', 1.0, u), 0.0, .35))
    st = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', shape, ends), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY_ADD', across, 2.0, .4), I))
    add_emit_out(nt, mix_col(nt, math_(nt, 'POWER', across, 2.0), edge, core), st)
    return m

def mat_rim_shell(name, col=(.15, .65, 1.0)):
    """Additive Fresnel halo shell: transparent where facing camera, glowing at silhouette."""
    m, nt = new_mat(name); I = value(nt, 'I', 1.0)
    lw = N(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
    st = math_(nt, 'MULTIPLY', math_(nt, 'POWER', lw.outputs['Facing'], 2.5), I)
    add_emit_out(nt, col, st); m.use_backface_culling = True
    return m

def mat_emit(name, col, strength):
    m, nt = new_mat(name); I = value(nt, 'I', strength); add_emit_out(nt, col, I); return m

def matval(m, name):
    return m.node_tree.nodes[name].outputs[0]

def mesh_obj(name, verts, faces, uvs=None, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uvs is not None:
        ul = me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:
                ul.data[li].uv = uvs[me.loops[li].vertex_index]
    if mat: me.materials.append(mat)
    o = bpy.data.objects.new(name, me); o.rotation_mode = 'QUATERNION'; link(o); return o

def unit_ribbon(name, mat, nu=24, nv=4):
    """Ribbon along local X in [-.5,.5], across local Y in [-.5,.5], facing local +Z; UV u along, v across."""
    vs, uvs, fs = [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu, j / nv; vs.append((u - .5, v - .5, 0)); uvs.append((u, v))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j; fs.append((a, a + nv + 1, a + nv + 2, a + 1))
    return mesh_obj(name, vs, fs, uvs, mat)

def path_ribbon(name, mat, pts, widths, sides):
    """Ribbon through 3D points; sides[i] = unit across-vector; UV u along path, v across."""
    vs, uvs, fs = [], [], []
    n = len(pts)
    for i, (p, w, sd) in enumerate(zip(pts, widths, sides)):
        vs += [tuple(V(p) - V(sd) * w / 2), tuple(V(p) + V(sd) * w / 2)]; uvs += [(i / (n - 1), 0), (i / (n - 1), 1)]
    for i in range(n - 1):
        fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    return mesh_obj(name, vs, fs, uvs, mat)

def annulus(name, mat, r0=.55, r1=1.0, nu=96, nv=6):
    vs, uvs, fs = [], [], []
    for i in range(nu + 1):
        a = i / nu * math.tau
        for j in range(nv + 1):
            r = r0 + (r1 - r0) * j / nv; vs.append((r * math.cos(a), r * math.sin(a), 0)); uvs.append((i / nu, j / nv))
    for i in range(nu):
        for j in range(nv):
            a = i * (nv + 1) + j; fs.append((a, a + nv + 1, a + nv + 2, a + 1))
    return mesh_obj(name, vs, fs, uvs, mat)

def star_flare(name, mat_core, mat_streak, cam, n_streaks=2, angle0=0.0, streak_len=6.0):
    """Billboard flare (soft disc + thin cross streaks) that always faces `cam` (Damped Track)."""
    root = bpy.data.objects.new(name, None); root.empty_display_size = .3; root.rotation_mode = 'QUATERNION'; link(root)
    disc = annulus(name + ' core', mat_core, r0=0.0, r1=1.0, nu=48, nv=8); disc.parent = root
    parts = [disc]
    for k in range(n_streaks):
        st = unit_ribbon(name + ' streak %d' % k, mat_streak); st.parent = root
        st.rotation_quaternion = Q((0, 0, 1), angle0 + k * math.pi / n_streaks); st.scale = (streak_len, .10, 1)
        parts.append(st)
    c = root.constraints.new('DAMPED_TRACK'); c.target = cam; c.track_axis = 'TRACK_Z'
    return root, parts

def mat_disc(name, col=(.55, .78, 1.0), core=(1, 1, 1)):
    """Soft radial glow disc for an annulus with r0=0 (v=radius)."""
    m, nt = new_mat(name); u, v = uv_xy(nt); I = value(nt, 'I', 1.0)
    inv = math_(nt, 'SUBTRACT', 1.0, v, clamp=True)
    st = math_(nt, 'MULTIPLY', math_(nt, 'ADD', math_(nt, 'MULTIPLY', math_(nt, 'POWER', inv, 12.0), 6.0), math_(nt, 'POWER', inv, 3.0)), I)
    add_emit_out(nt, mix_col(nt, math_(nt, 'POWER', inv, 6.0), col, core), st)
    return m

def place_ribbon(o, A, B, width, cf, f):
    """Key ribbon object o so its local X spans A->B, width across, plane facing the camera."""
    A, B = V(A), V(B); x = (B - A); L = x.length; x.normalize()
    z = (cf['loc'] - (A + B) / 2); z = (z - x * z.dot(x)).normalized(); y = z.cross(x)
    R = M((x, y, z)).transposed()
    o.location = (A + B) / 2; o.rotation_quaternion = R.to_quaternion(); o.scale = (L, width, 1)
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); o.keyframe_insert('scale', frame=f)

def key_obj(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_quaternion = rot; o.keyframe_insert('rotation_quaternion', frame=f)
    if scale is not None: o.scale = scale if hasattr(scale, '__len__') else (scale,) * 3; o.keyframe_insert('scale', frame=f)

def point_light(name, col, pts_energy, loc_fn=None, radius=.3):
    d = bpy.data.lights.new(name, 'POINT'); d.color = col; d.shadow_soft_size = radius
    try: d.use_shadow = False
    except Exception: pass
    o = bpy.data.objects.new(name, d); link(o)
    for f, e in pts_energy:
        d.energy = e; d.keyframe_insert('energy', frame=f)
        if loc_fn: o.location = loc_fn(f); o.keyframe_insert('location', frame=f)
    return o

def blade_profile(t):
    """half-width of the leaf blade at t (0 tip .. 1 base), local units of the 10x spear."""
    if t < .55: w = .17 * math.sin(t / .55 * math.pi / 2) ** .8
    else: w = .17 - (.17 - .045) * ((t - .55) / .45) ** 1.3
    return w

def build_blade(name, parent, z_tip=-1.60, z_base=-.46, mat=None):
    n = 40; vs, fs = [], []
    for i in range(n + 1):
        t = i / n; z = z_tip + (z_base - z_tip) * t; w = max(blade_profile(t), .002); h = .006 + .022 * w / .17
        vs += [(w, 0, z), (0, h, z), (-w, 0, z), (0, -h, z)]
    for i in range(n):
        a = 4 * i
        for k in range(4):
            fs.append((a + k, a + (k + 1) % 4, a + 4 + (k + 1) % 4, a + 4 + k))
    vs.append((0, 0, z_tip - .015)); tip = len(vs) - 1
    for k in range(4): fs.append((tip, (k + 1) % 4, k))
    o = mesh_obj(name, vs, fs, None, mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = False
    return o

def build_shell(name, src, parent, mat, offset):
    o = bpy.data.objects.new(name, src.data); link(o); o.parent = parent
    o.material_slots and None
    mod = o.modifiers.new('FX4 push', 'DISPLACE'); mod.mid_level = 0.0; mod.strength = offset
    # object-linked material so the shared mesh keeps its own materials
    for i in range(len(o.material_slots)):
        o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mat
    return o

def animate_time(mats, f0, f1, rate):
    for m in mats:
        sock = matval(m, 'TIME'); keyval(sock, [(f0, 0.0), (f1, (f1 - f0) * rate)])
        set_interp(m.node_tree, 'LINEAR')

def make_ring(tag, cam_unused, center, normal, f_from, f_to, r0, r1, I0, drift=V((0, 0, 0)), squash=1.0):
    m = mat_ring('FX4 %s' % tag, seed=sum(map(ord, tag)) % 50 * 1.0); o = annulus('FX4 %s' % tag, m, r0=.62)
    q = V(normal).normalized().to_track_quat('Z', 'Y')
    n = f_to - f_from
    for f in range(f_from, f_to + 1):
        t = (f - f_from) / max(1, n); e = 1 - (1 - t) ** 2.4
        r = r0 + (r1 - r0) * e
        key_obj(o, f, loc=V(center) + V(drift) * t, rot=q, scale=(r, r * squash, r))
        keyval(matval(m, 'I'), [(f, I0 * (1 - t) ** 1.3 * min(1, (f - f_from + 1) / 2))])
    keyvis(o, [(f_from, f_to)])
    return o

def mat_flat(name, col, strength):
    m, nt = new_mat(name); m.surface_render_method = 'DITHERED'; m.use_backface_culling = False
    I = value(nt, 'I', strength); em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
    nt.links.new(I, em.inputs['Strength']); out = N(nt, 'ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m

def srgb(r, g, b):
    f = lambda c: (c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))

def build_edge_band(name, parent, side, mat, inner, outer, y=0.0, n=60):
    """Flat hard-edged band in the blade plane (local XZ) between x=inner(t) and x=outer(t), t 0 tip..1 base."""
    vs, fs = [], []
    for i in range(n + 1):
        t = i / n; z = -1.60 + (-.46 + 1.60) * t
        vs += [(side * inner(t), y, z), (side * outer(t), y, z)]
    for i in range(n):
        fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh_obj(name, vs, fs, None, mat); o.parent = parent
    for p in o.data.polygons: p.use_smooth = False
    return o

def teeth(t, K=5, A=.075):
    # acute back-swept shards: sawtooth that rises sharply toward the base of each tooth
    if t < .06 or t > .96: return 0.0
    ph = (t * K) % 1.0
    return A * (ph ** 2.2) * math.sin(math.pi * min(1, t * 1.3)) ** .5

def mat_band(name):
    m, nt = new_mat(name); u, v = uv_xy(nt); I = value(nt, 'I', 1.0); TM = value(nt, 'TIME', 0.0)
    across = math_(nt, 'SUBTRACT', 1.0, math_(nt, 'ABSOLUTE', math_(nt, 'MULTIPLY_ADD', v, 2.0, -1.0)))
    flowx = math_(nt, 'MULTIPLY_ADD', u, 7.0, math_(nt, 'MULTIPLY', TM, -6.0))
    nz = noise1(nt, flowx, math_(nt, 'MULTIPLY', v, 1.5), 1.4, 5.0, detail=4, w=TM)
    prof = math_(nt, 'POWER', across, 1.3)
    ends = math_(nt, 'MULTIPLY', smooth_ramp(nt, u, 0.0, .12), smooth_ramp(nt, math_(nt, 'SUBTRACT', 1.0, u), 0.0, .2))
    st = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', prof, ends), math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY_ADD', nz, 1.4, -.1, clamp=True), I))
    add_emit_out(nt, mix_col(nt, math_(nt, 'POWER', across, 3.0), (.03, .16, 1.0), (.30, .80, 1.0)), st)
    return m

def mat_cloud(name, col=(.80, .80, .82), em=.9, seed=0.0):
    m, nt = new_mat(name); u, v = uv_xy(nt); OP = value(nt, 'OPACITY', 1.0)
    tc = N(nt, 'ShaderNodeTexCoord'); nz = N(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6
    nz.noise_dimensions = '4D'; nz.inputs['W'].default_value = seed; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    rad = math_(nt, 'POWER', math_(nt, 'SUBTRACT', 1.0, v, clamp=True), .8)
    a = smooth_ramp(nt, math_(nt, 'MULTIPLY_ADD', nz.outputs['Fac'], .9, math_(nt, 'MULTIPLY', rad, .75)), .55, .95)
    a = math_(nt, 'MULTIPLY', a, OP)
    e = N(nt, 'ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = em
    tr = N(nt, 'ShaderNodeBsdfTransparent'); mx = N(nt, 'ShaderNodeMixShader'); out = N(nt, 'ShaderNodeOutputMaterial')
    nt.links.new(a, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    return m
