# FX3 · SEG3 (4K f1384–f1882) native 3D VFX pass.  ROUND 2: giant spear (E08–E10) restyled; other events identical to R1.
# Usage:  Blender -b <any SEG3 blend> --disable-autoexec -P apply_fx.py -- <out.blend>
# Only adds objects/materials/compositor nodes in collection "FX3", swaps materials on the existing
# "SEG3 giant star spear" FX mesh and parks the old blocking FX placeholders in a hidden collection.
# Cameras, characters, weapons and their animation are never written.  Idempotent: re-running on its own
# output first deletes the previous FX3 collection / nodes.
import bpy, bmesh, math, random, sys, json
from mathutils import Vector as V, Matrix as M, Quaternion as Q

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else None
s = bpy.context.scene
O = bpy.data.objects
F0, F1 = 1384, 1882
RNG = random.Random(1384)
LOG = {}

# ---------------------------------------------------------------- housekeeping
def purge_previous():
    c = bpy.data.collections.get('FX3')
    if c:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    if s.node_tree:
        nt0 = s.node_tree; up = None
        d0 = nt0.nodes.get('FX3 dispersion')
        if d0 and d0.inputs['Image'].links: up = d0.inputs['Image'].links[0].from_socket
        for n in list(nt0.nodes):
            if n.name.startswith('FX3'):
                nt0.nodes.remove(n)
        if up is not None:   # restore the pre-FX3 compositor chain
            for n in [n for n in nt0.nodes if n.bl_idname in ('CompositorNodeComposite', 'CompositorNodeViewer')]:
                nt0.links.new(up, n.inputs[0])
purge_previous()
COL = bpy.data.collections.new('FX3'); s.collection.children.link(COL)

def park_old_placeholders():
    dis = bpy.data.collections.get('FX3_parked_blocking_fx') or bpy.data.collections.new('FX3_parked_blocking_fx')
    if dis.name not in [c.name for c in s.collection.children]:
        s.collection.children.link(dis)
    dis.hide_render = True; dis.hide_viewport = True
    names = []
    for o in list(O):
        if o.name.startswith(('SEG3 slash beam', 'SEG3 spatial shock ring', 'SEG3 spear spell orbit', 'SEG3 star spear energy fins')):
            for c in list(o.users_collection):
                if c != dis: c.objects.unlink(o)
            if o.name not in dis.objects: dis.objects.link(o)
            names.append(o.name)
    LOG['parked'] = names
park_old_placeholders()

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

# ---------------------------------------------------------------- camera helpers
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

def camera_of(f):
    s.frame_set(f); return s.camera

# ---------------------------------------------------------------- materials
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

def mat_spear_body(name, base=(.55, .72, 1.0), face=(.80, .93, 1.0), rim=(.05, .30, 1.0)):
    """Opaque luminous spear: diffuse pale-blue body (keeps form) + emission that is white-blue facing,
    saturated blue at grazing angles (Fresnel/LayerWeight). I keyed."""
    m, nt = new_mat(name); m.surface_render_method = 'DITHERED'
    I = value(nt, 'I', 1.0)
    lw = N(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .45
    fr = lw.outputs['Facing']
    col = mix_col(nt, math_(nt, 'POWER', fr, 1.5), face, rim)
    st = math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY_ADD', math_(nt, 'POWER', fr, 2.0), 3.5, .55), I)
    em = N(nt, 'ShaderNodeEmission'); nt.links.new(col, em.inputs['Color']); nt.links.new(st, em.inputs['Strength'])
    df = N(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (*base, 1)
    ad = N(nt, 'ShaderNodeAddShader'); out = N(nt, 'ShaderNodeOutputMaterial')
    nt.links.new(df.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs[0])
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

def mat_volume(name, col=(.2, .6, 1.0), density=.02, emission=1.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    pv = nt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = density
    pv.inputs['Color'].default_value = (*col, 1); pv.inputs['Emission Color'].default_value = (*col, 1)
    I = value(nt, 'I', emission); nt.links.new(I, pv.inputs['Emission Strength'])
    # soft radial falloff so the haze has no box edges
    tc = nt.nodes.new('ShaderNodeTexCoord'); gr = nt.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'
    nt.links.new(tc.outputs['Object'], gr.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = density
    nt.links.new(gr.outputs['Fac'], mul.inputs[0]); nt.links.new(mul.outputs[0], pv.inputs['Density'])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(pv.outputs[0], out.inputs['Volume'])
    return m

def matval(m, name):
    return m.node_tree.nodes[name].outputs[0]

# ---------------------------------------------------------------- geometry builders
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

def body_center(f):
    s.frame_set(f); b = O.get('TITAN.body')
    if not b:
        return O['TITAN_ROOT'].matrix_world.translation + V((0, 0, 1.5))
    dg = bpy.context.evaluated_depsgraph_get(); e = b.evaluated_get(dg); me = e.to_mesh()
    mw = b.matrix_world; vs = [mw @ v.co for v in list(me.vertices)[::7]]; e.to_mesh_clear()
    c = sum(vs, V()) / len(vs); zs = sorted(v.z for v in vs)
    return c, zs[0], zs[-1]

# ================================================================= E1/E2 · C0 blue slashes (f1392–1398, f1405–1411)
cam0 = O['SEG3 C0']
bc = {f: body_center(f) for f in range(1391, 1413)}

def slash_line(tag, frames, path_fn, width_fn, I_fn, seed):
    """One straight energy streak, keyed per frame in screen-anchored 3D at the Titan's depth."""
    core = mat_beam('FX3 %s core' % tag, kcore=9.0, khalo=1.6, pcore=14.0, seed=seed)
    o = unit_ribbon('FX3 %s' % tag, core)
    hal = mat_beam('FX3 %s halo' % tag, core=(.35, .62, 1.0), edge=(.03, .16, 1.0), kcore=1.2, khalo=.9, pcore=3.0, grain=.6, seed=seed + 3)
    h = unit_ribbon('FX3 %s halo' % tag, hal)
    for f in frames:
        cf = cam_frame(f, cam0); d = depth(cf, bc[f][0])
        (ua, va), (ub, vb) = path_fn(f)
        A, B = scr(cf, ua, va, d), scr(cf, ub, vb, d)
        place_ribbon(o, A, B, width_fn(f), cf, f); place_ribbon(h, A, B, width_fn(f) * 5, cf, f)
        i, sw = I_fn(f)
        for m, k in ((core, 1.0), (hal, .55)):
            keyval(matval(m, 'I'), [(f, i * k)]); keyval(matval(m, 'S'), [(f, sw)])
    keyvis(o, [(frames[0], frames[-1])]); keyvis(h, [(frames[0], frames[-1])])
    return o, h

# 1392: wide fan of streaks from the left edge toward the hit point (screen u .55, v .45)
def fan(tag, frames, src, dst, n, spread, Ikeys, seed, wscale=1.0):
    objs = []
    for k in range(n):
        off = (k - (n - 1) / 2) / max(1, n - 1) * spread
        o, h = slash_line('%s %d' % (tag, k), frames,
                          lambda f, off=off: ((src[0], src[1] + off), (dst[0] + RNG.uniform(-.02, .02), dst[1] + off * .15)),
                          lambda f, k=k: (.035 + .03 * (k % 2)) * wscale,
                          lambda f, k=k: (Ikeys.get(f, 0) * (1 - .25 * abs(k - (n - 1) / 2)), 1.25), seed + k)
        objs += [o, h]
    return objs

LOG['slashA_fan'] = len(fan('slashA fan', [1391, 1392, 1393], (-.05, .42), (.70, .47), 5, .16, {1391: 0.0, 1392: 9.0, 1393: 0.0}, 10))
# 1393–1398: the thin full-width line through the flare; slight clockwise tilt from 1395 as in source
def pathA(f):
    tilt = {1393: 0.0, 1394: 0.0, 1395: .05, 1396: .06, 1397: .065, 1398: .07}[f]
    vc = {1393: .44, 1394: .43, 1395: .43, 1396: .43, 1397: .43, 1398: .44}[f]
    return (-.08, vc - tilt), (1.08, vc + tilt * 1.1)
lineA = slash_line('slashA line', list(range(1393, 1399)), pathA, lambda f: .05 if f < 1396 else .04,
                   lambda f: ({1393: 10, 1394: 12, 1395: 9, 1396: 8, 1397: 6, 1398: 1.6}[f], 1.25), 20)

# 1405–1407: streaks entering from the lower-right corner; 1407–1411 long diagonal line upper-left -> lower-right
LOG['slashB_fan'] = len(fan('slashB fan', [1405, 1406, 1407], (1.08, .80), (.42, .47), 4, .12, {1405: 3.0, 1406: 9.0, 1407: 0.0}, 30))
def pathB(f):
    sh = (f - 1407) * .018
    return (-.08, .26 + sh * .5), (1.08, .88 + sh * .5)
lineB = slash_line('slashB line', list(range(1407, 1412)), pathB, lambda f: .05,
                   lambda f: ({1407: 11, 1408: 12, 1409: 9, 1410: 6, 1411: 3}[f], 1.25), 40)

# flare at the crossing point (billboard, Fog-glow + Streaks in compositor do the rest)
flm = mat_disc('FX3 slash flare disc'); fls = mat_beam('FX3 slash flare streak', kcore=6, khalo=1.0, pcore=16, endfade=.45, grain=.2, seed=50)
flare, flparts = star_flare('FX3 slash flare', flm, fls, cam0, n_streaks=0)
flare_uv = {1392: (.62, .47), 1393: (.62, .44), 1394: (.60, .43), 1395: (.56, .45), 1396: (.56, .45), 1397: (.56, .45), 1398: (.56, .46),
            1406: (.52, .53), 1407: (.50, .55), 1408: (.52, .57), 1409: (.55, .60), 1410: (.58, .62), 1411: (.60, .64)}
flare_I = {1392: 4, 1393: 10, 1394: 12, 1395: 8, 1396: 8, 1397: 6, 1398: 2, 1406: 5, 1407: 9, 1408: 12, 1409: 9, 1410: 6, 1411: 3}
for f, (u, v) in flare_uv.items():
    cf = cam_frame(f, cam0); d = depth(cf, bc[f][0]) - 1.5
    key_obj(flare, f, loc=scr(cf, u, v, d), scale=.35 + .03 * flare_I[f])
    keyval(matval(flm, 'I'), [(f, flare_I[f])]); keyval(matval(fls, 'I'), [(f, flare_I[f] * .8)])
for f in (1399, 1405, 1412):
    keyval(matval(flm, 'I'), [(f, 0)]); keyval(matval(fls, 'I'), [(f, 0)])
for p in flparts: keyvis(p, [(1392, 1398), (1406, 1411)])

# E2b · electric crackle on the Titan after the hit (source f1395–1405): jagged 3D curves, new random set per frame
arc_mat = mat_emit('FX3 lightning', (.18, .42, 1.0), 70.0)
def lightning(name, f, count, center, zlo, zhi, rad):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .022; cu.bevel_resolution = 1
    for k in range(count):
        a0 = RNG.uniform(0, math.tau); z0 = RNG.uniform(zlo + .3, zhi - .2)
        p = V((center.x + rad * math.cos(a0), center.y + rad * math.sin(a0), z0))
        sp = cu.splines.new('POLY'); segs = RNG.randint(7, 12); sp.points.add(segs - 1)
        heading = V((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-1.2, 1.2))).normalized()
        for i in range(segs):
            sp.points[i].co = (*p, 1)
            heading = (heading + V((RNG.uniform(-.9, .9), RNG.uniform(-.9, .9), RNG.uniform(-.9, .9)))).normalized()
            p = p + heading * RNG.uniform(.07, .16)
            # keep hugging the body surface
            r = V((p.x - center.x, p.y - center.y, 0))
            if r.length > rad * 1.25: p -= r.normalized() * (r.length - rad * 1.25)
    cu.materials.append(arc_mat); o = bpy.data.objects.new(name, cu); link(o); return o
arc_frames = {1394: 3, 1395: 4, 1396: 5, 1397: 5, 1398: 7, 1399: 8, 1400: 8, 1401: 7, 1402: 7, 1403: 6, 1404: 5, 1405: 4, 1407: 4, 1408: 5, 1409: 4}
for f, n in arc_frames.items():
    c, zlo, zhi = bc[f]
    keyvis(lightning('FX3 lightning f%d' % f, f, int(n * 1.7), c, max(zlo, .2), zhi, .50), [(f, f)])

# lights for the slashes (blue key from the hit point)
point_light('FX3 slash light', (.25, .5, 1.0),
            [(1391, 0), (1392, 900), (1394, 1400), (1397, 700), (1399, 300), (1404, 150), (1405, 0), (1406, 900), (1408, 1400), (1411, 500), (1413, 0)],
            loc_fn=lambda f: bc.get(f, bc[1412])[0] + V((0, -1.2, .4)), radius=.6)

# ================================================================= E3 · C2 clash flash (f1464–1466)
cam2 = O['SEG3 C2']
s.frame_set(1464); imp = O['SEG3 actual impact point'].matrix_world.translation.copy()
cm = mat_disc('FX3 clash disc', col=(.75, .88, 1.0)); cs = mat_beam('FX3 clash streak', kcore=7, khalo=1.2, pcore=16, endfade=.45, grain=.15, seed=60)
clash, clparts = star_flare('FX3 clash flare', cm, cs, cam2, n_streaks=0)
for f, sc, i in [(1463, .02, 0), (1464, .09, 5), (1465, .06, 2.5), (1466, .04, 1), (1467, .02, 0)]:
    key_obj(clash, f, loc=imp, scale=sc); keyval(matval(cm, 'I'), [(f, i)]); keyval(matval(cs, 'I'), [(f, i * .8)])
for p in clparts: keyvis(p, [(1464, 1466)])
# sparks: short streak ribbons shot out of the contact point, decelerating + falling, fading
spk_m = mat_beam('FX3 clash sparks', core=(1, .95, .85), edge=(1.0, .55, .2), kcore=6, khalo=.8, pcore=8, endfade=.3, grain=.2, seed=61)
spk = []
for k in range(14):
    o = unit_ribbon('FX3 clash spark %d' % k, spk_m); d = V((RNG.uniform(-1, 1), RNG.uniform(-1, 1), RNG.uniform(-.3, 1))).normalized()
    sp = RNG.uniform(1.0, 2.2)
    for f in range(1464, 1469):
        t = (f - 1463) / 30; cf = cam_frame(f, cam2)
        p = imp + d * sp * t * (1 - .5 * t * 10 / 3) + V((0, 0, -4.9 * t * t)); tail = p - d * (.10 + .05 * sp)
        place_ribbon(o, tail, p, .012, cf, f)
    keyvis(o, [(1464, 1467)]); spk.append(o)
keyval(matval(spk_m, 'I'), [(1464, 4), (1466, 2), (1468, 0)])
# white trail of the incoming blade (source 1464: white streak from the left edge to the contact)
cf = cam_frame(1464, cam2); dimp = depth(cf, imp)
trail = unit_ribbon('FX3 clash blade trail', mat_beam('FX3 clash trail', core=(1, 1, 1), edge=(.6, .7, 1.0), kcore=3, khalo=1.2, pcore=5, endfade=.3, seed=62))
place_ribbon(trail, scr(cf, -.02, .56, dimp), imp, .10, cf, 1464)
keyval(matval(trail.data.materials[0], 'I'), [(1464, .8), (1465, 0)]); keyvis(trail, [(1464, 1464)])
point_light('FX3 clash light', (.7, .82, 1.0), [(1463, 0), (1464, 500), (1465, 200), (1467, 0)], loc_fn=lambda f: imp, radius=.2)

# ================================================================= spear FX kit (used for the thrown bolt and for the giant spear)
body_m = mat_spear_body('FX3 spear body'); guard_m = mat_spear_body('FX3 spear guard', base=(.42, .55, .95), face=(.60, .80, 1.0), rim=(.02, .18, .9))
shell_m = mat_rim_shell('FX3 spear rim shell')
wing_ms = [mat_flame('FX3 spear wing %d' % k, core=(.30, .90, 1.0), edge=(.0, .30, 1.0), seed=k * 7.3, freq=4 + k) for k in range(3)]
stream_m = mat_flame('FX3 spear stream', core=(.30, .85, 1.0), edge=(.0, .35, 1.0), seed=31.0, freq=7.0)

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

def build_wings(name, parent, side, mats, z_tip=-1.50, z_base=-.25, layers=3):
    out = []
    for L in range(layers):
        pts, ws, sds = [], [], []
        n = 28; flare = .02 + .015 * L
        for i in range(n + 1):
            t = i / n; z = z_tip + .08 * L + (z_base + .08 * L - z_tip - .08 * L) * t
            tb = min(1, max(0, (z - (-1.60)) / (1.14)))
            w = blade_profile(tb) if z < -.46 else .045
            x = side * (w * (.65 + .1 * L) + flare * t ** 1.6 + .02 * math.sin(t * 9 + L))
            pts.append((x, (.006 + .004 * L) * (1 if L % 2 else -1), z)); ws.append(.025 + .035 * math.sin(math.pi * min(1, t * 1.2)) * (1 + .3 * L)); sds.append((side, 0, 0))
        o = path_ribbon('%s %d' % (name, L), mats[L % len(mats)], pts, ws, sds); o.parent = parent; out.append(o)
    return out

def build_streams(name, parent, mat, z0=-.55, z1=.55):
    out = []
    for k, side in enumerate((1, -1)):
        pts, ws, sds = [], [], []
        n = 40
        for i in range(n + 1):
            t = i / n; z = z0 + (z1 - z0) * t
            pts.append((side * (.05 + .07 * t + .025 * math.sin(t * 11 + k * 2)), .03 * math.sin(t * 7 + k), z))
            ws.append(.012 + .025 * math.sin(math.pi * t)); sds.append((side, 0, 0))
        o = path_ribbon('%s %d' % (name, k), mat, pts, ws, sds); o.parent = parent; out.append(o)
    return out

def build_shell(name, src, parent, mat, offset):
    o = bpy.data.objects.new(name, src.data); link(o); o.parent = parent
    o.material_slots and None
    mod = o.modifiers.new('FX3 push', 'DISPLACE'); mod.mid_level = 0.0; mod.strength = offset
    # object-linked material so the shared mesh keeps its own materials
    for i in range(len(o.material_slots)):
        o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mat
    return o

def animate_time(mats, f0, f1, rate):
    for m in mats:
        sock = matval(m, 'TIME'); keyval(sock, [(f0, 0.0), (f1, (f1 - f0) * rate)])
        set_interp(m.node_tree, 'LINEAR')

# ================================================================= E4 · C2 Eldreda: charge (1571–1574), throw (1575–1577), shock ring (1576–1583)
EP = O['SEG3_Eprop_SB_ELDREDA_PROP']
def e_tip(f):
    s.frame_set(f); return EP.matrix_world @ V((.8239856, 0, 0))
def e_hand(f):
    s.frame_set(f); a = O['SEG3_E_艾尔妲_arm']; return a.matrix_world @ a.pose.bones['右手首'].head

chg_m = mat_disc('FX3 charge glow', col=(.3, .65, 1.0))
chg, chparts = star_flare('FX3 charge flare', chg_m, mat_beam('FX3 charge streak', kcore=5, khalo=.8, pcore=14, endfade=.45, seed=70), cam2, n_streaks=0)
for f, i, sc in [(1569, 0, .05), (1571, 2, .12), (1573, 5, .22), (1574, 7, .30), (1575, 3, .2), (1576, 0, .1)]:
    key_obj(chg, f, loc=e_tip(f), scale=sc); keyval(matval(chg_m, 'I'), [(f, i)]); 
for p in chparts: keyvis(p, [(1570, 1575)])
point_light('FX3 charge light', (.3, .6, 1.0), [(1569, 0), (1573, 800), (1574, 1400), (1576, 300), (1578, 0)], loc_fn=e_tip, radius=.3)

bolt_m = mat_spear_body('FX3 bolt body', base=(.3, .5, 1.0), face=(.45, .75, 1.0), rim=(.05, .2, 1.0))
keyval(matval(bolt_m, 'I'), [(1384, 3.0)])
def make_bolt(tag, cam, f_from, f_to, start_fn, dir_world, speed, length=3.2, trail=9.0, scale=1.6):
    """Thrown light spear: blade+wings at small scale, plus a beam trail. Rigid flight along dir."""
    root = bpy.data.objects.new('FX3 %s' % tag, None); root.rotation_mode = 'QUATERNION'; link(root)
    b = build_blade('FX3 %s blade' % tag, root, mat=bolt_m)
    w = build_wings('FX3 %s wing L' % tag, root, 1, wing_ms, layers=2) + build_wings('FX3 %s wing R' % tag, root, -1, wing_ms, layers=2)
    tr_m = mat_beam('FX3 %s trail' % tag, core=(.55, .80, 1.0), edge=(.04, .22, 1.0), kcore=3.5, khalo=1.0, pcore=10, endfade=.05, grain=.4, seed=sum(map(ord, tag)) % 97)
    trl = unit_ribbon('FX3 %s trail' % tag, tr_m)
    d = V(dir_world).normalized(); q = d.to_track_quat('-Z', 'Y')
    p0 = V(start_fn(f_from))
    for f in range(f_from, f_to + 1):
        p = p0 + d * speed * (f - f_from); key_obj(root, f, loc=p, rot=q, scale=scale)
        cf = cam_frame(f, cam)
        tail = p - d * min(trail, speed * (f - f_from) + 1.0)
        place_ribbon(trl, tail, p + d * .2, .16 * scale, cf, f)
    for o in [b] + w + [trl]: keyvis(o, [(f_from, f_to)])
    keyval(matval(tr_m, 'I'), [(f_from, 4), (f_to, 2)])
    return root, d

def make_ring(tag, cam_unused, center, normal, f_from, f_to, r0, r1, I0, drift=V((0, 0, 0)), squash=1.0):
    m = mat_ring('FX3 %s' % tag, seed=sum(map(ord, tag)) % 50 * 1.0); o = annulus('FX3 %s' % tag, m, r0=.62)
    q = V(normal).normalized().to_track_quat('Z', 'Y')
    n = f_to - f_from
    for f in range(f_from, f_to + 1):
        t = (f - f_from) / max(1, n); e = 1 - (1 - t) ** 2.4
        r = r0 + (r1 - r0) * e
        key_obj(o, f, loc=V(center) + V(drift) * t, rot=q, scale=(r, r * squash, r))
        keyval(matval(m, 'I'), [(f, I0 * (1 - t) ** 1.3 * min(1, (f - f_from + 1) / 2))])
    keyvis(o, [(f_from, f_to)])
    return o

# throw direction: from the spear tip toward screen lower-right, away from Eldreda (source 1575–1577)
cf = cam_frame(1575, cam2); tip0 = e_tip(1575)
target = scr(cf, 1.20, 1.00, depth(cf, tip0) * 1.7)
bolt2, dir2 = make_bolt('bolt C2', cam2, 1575, 1578, lambda f: e_tip(1575), target - tip0, speed=(target - tip0).length / 2.6, scale=1.1, trail=2.5)
make_ring('ring C2 a', cam2, tip0 + dir2 * 1.2, dir2, 1576, 1583, .6, 3.6, 2.4, squash=1.0)
make_ring('ring C2 b', cam2, tip0 + dir2 * 2.4, dir2, 1577, 1583, .4, 2.4, 1.6)


# ================================================================= E5 · C3 overhead (1584–1595): streak to lower-right through a ring
cam3 = O['SEG3 C3']
cf = cam_frame(1585, cam3); ep = e_hand(1585)
dE = depth(cf, ep)
a3 = scr(cf, .30, .33, dE); b3 = scr(cf, .62, .70, dE * 1.03)
bolt3, dir3 = make_bolt('bolt C3', cam3, 1585, 1589, lambda f: a3, b3 - a3, speed=(b3 - a3).length / 4.0, scale=1.0, trail=2.5)
make_ring('ring C3 a', cam3, scr(cf, .32, .36, dE * 1.0), dir3, 1585, 1595, 3.0, 8.0, 2.2, drift=cf['right'] * .8)
make_ring('ring C3 b', cam3, scr(cf, .40, .45, dE * 1.01), dir3, 1588, 1595, 2.0, 5.5, 1.6, drift=cf['right'] * .5)

# ================================================================= E6 · C4 low angle (1596–1616): diagonal blue streak + drifting rings
cam4 = O['SEG3 C4']
cf = cam_frame(1599, cam4); ep = e_hand(1599); dE = depth(cf, ep)
a4 = scr(cf, .42, .46, dE); b4 = scr(cf, .66, .70, dE * .95)
bolt4, dir4 = make_bolt('bolt C4', cam4, 1599, 1603, lambda f: a4, b4 - a4, speed=(b4 - a4).length / 4.0, scale=1.2, trail=2.5)
make_ring('ring C4 a', cam4, scr(cf, .30, .30, dE * .95), (cf['right'] + cf['fwd'] * .45), 1599, 1616, 3.0, 11.0, 2.0, drift=cf['right'] * 9 - cf['up'] * 1.5)
make_ring('ring C4 b', cam4, scr(cf, .45, .40, dE * .9), (cf['right'] + cf['fwd'] * .35), 1603, 1616, 2.0, 8.0, 1.6, drift=cf['right'] * 6 - cf['up'] * 1.0)

# ================================================================= E7 · C5 giant spear (1617–1782)
MG = O['SEG3 giant star spear']
# R2: opaque, near-overexposed cream blade (flat cel look, emission only -> no shading / no self-shadow)
def mat_flat(name, col, strength):
    m, nt = new_mat(name); m.surface_render_method = 'DITHERED'; m.use_backface_culling = False
    I = value(nt, 'I', strength); em = N(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
    nt.links.new(I, em.inputs['Strength']); out = N(nt, 'ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m
def srgb(r, g, b):
    f = lambda c: (c / 255) / 12.92 if c / 255 <= .04045 else ((c / 255 + .055) / 1.055) ** 2.4
    return (f(r), f(g), f(b))
cream_m = mat_flat('FX3 giant blade cream', srgb(250, 248, 235), 2.2)
cyan_m = mat_flat('FX3 giant edge cyan', srgb(40, 200, 230), 2.0)
lcyan_m = mat_flat('FX3 giant edge light cyan', srgb(150, 235, 245), 1.4)
dblue_m = mat_flat('FX3 giant edge deep blue', srgb(20, 60, 200), 1.0)
gb = build_blade('FX3 giant blade', MG, mat=cream_m)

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
band = lambda t: .015 + .085 * math.sin(math.pi * min(1, t * 1.15)) ** .6
w0 = lambda t: max(blade_profile(t), .001)
gw = []
for sd in (1, -1):
    gw.append(build_edge_band('FX3 giant edge lightcyan %+d' % sd, MG, sd, lcyan_m, lambda t: w0(t) * .90, lambda t: w0(t) + .010))
    gw.append(build_edge_band('FX3 giant edge cyan %+d' % sd, MG, sd, cyan_m, lambda t: w0(t) + .009, lambda t: w0(t) + band(t) + teeth(t)))
    gw.append(build_edge_band('FX3 giant edge deepblue %+d' % sd, MG, sd, dblue_m, lambda t: w0(t) + band(t) + teeth(t) - .001,
                              lambda t: w0(t) + band(t) + teeth(t) + .006 + .004 * math.sin(t * 40) ** 2))
# R2: wide flowing blue energy band along the shaft (two crossed transparent emissive ribbons)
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
band_m = mat_band('FX3 giant shaft energy band')
eband = []
for k, sd in enumerate(((1, 0, 0), (0, 1, 0))):
    pts = [(0, 0, -.40 + 1.50 * i / 30) for i in range(31)]
    eband.append(path_ribbon('FX3 giant shaft band %d' % k, band_m, pts, [.22] * 31, [sd] * 31)); eband[-1].parent = MG
keyval(matval(band_m, 'I'), [(1684, 0.0), (1694, 4.0), (1728, 4.0), (1740, 0.0)])
keyval(matval(band_m, 'TIME'), [(1384, 0.0), (1882, 29.88)]); set_interp(band_m.node_tree, 'LINEAR')
gs = build_streams('FX3 giant stream', MG, stream_m)
# replace the flat emission slots of the derived PMX spear (shaft / guard / ornaments) with the luminous body shader
for i, slot in enumerate(MG.material_slots):
    slot.link = 'OBJECT'; slot.material = guard_m if i == 2 else body_m
sh1 = build_shell('FX3 giant shaft rim', MG, MG, shell_m, .010)
sh2 = build_shell('FX3 giant blade rim', gb, MG, shell_m, .012)
# (an EEVEE volume haze around the blade was tried and dropped: froxel box edges were visible in the close-up)
# speed lines (periodic along the spear axis so the cyclic offset is seamless) – child of the spear
sl_m = mat_beam('FX3 speed lines', core=(1, 1, 1), edge=(.4, .7, 1.0), kcore=5, khalo=.6, pcore=6, endfade=.35, grain=.3, seed=80)
vs, fs, uvs = [], [], []
for k in range(26):
    a = RNG.uniform(.25 * math.pi, 2.25 * math.pi) if k % 2 else RNG.uniform(math.pi * 1.1, math.pi * 1.9); r = RNG.uniform(.16, .45); z = RNG.uniform(-2.0, 2.0); Ln = RNG.uniform(.25, .9); w = RNG.uniform(.0006, .0016)
    tang = V((-math.sin(a), math.cos(a), 0)); c0 = V((r * math.cos(a), r * math.sin(a), 0))
    for rep in (0, -4.0):
        b = len(vs)
        for (zz, ww, uu) in ((z + rep, -w, 0), (z + rep, w, 0), (z + rep + Ln, w, 1), (z + rep + Ln, -w, 1)):
            p = c0 + tang * ww + V((0, 0, zz)); vs.append(tuple(p)); uvs.append((uu, 0 if ww < 0 else 1))
        fs.append((b, b + 1, b + 2, b + 3))
spd = mesh_obj('FX3 giant speed lines', vs, fs, uvs, sl_m); spd.parent = MG
spd.location = (0, 0, 0); spd.keyframe_insert('location', index=2, frame=1617)
spd.location = (0, 0, 4.0); spd.keyframe_insert('location', index=2, frame=1617 + 14)
fc = [c for c in spd.animation_data.action.fcurves if c.data_path == 'location'][0]
for k in fc.keyframe_points: k.interpolation = 'LINEAR'
fc.modifiers.new('CYCLES')
giant_parts = [gb] + gw + gs + eband + [sh1, sh2, spd]
for o in giant_parts: keyvis(o, [(1617, 1782)])
animate_time(wing_ms + [stream_m], 1384, 1882, .06)
# brightness beats: far star 1617–1644 (bright point for ghosts), body readable when frame-filling 1647–1762
for m, pts in ((body_m, [(1384, 1.0), (1574, 1.0), (1575, 2.4), (1604, 2.4), (1617, 5.0), (1643, 5.0), (1648, .45), (1700, .4), (1760, .6), (1782, 1.6)]),
               (guard_m, [(1617, 4.0), (1643, 4.0), (1648, .7), (1782, .9)]),
               (shell_m, [(1617, 6.0), (1643, 6.0), (1648, 2.5), (1690, 2.0), (1782, 3.0)]),
               (stream_m, [(1617, 4.0), (1648, .25), (1782, .5)]),
               (sl_m, [(1617, 0.0), (1646, 0.0), (1649, 3.0), (1760, 3.0), (1770, 0.0)])):
    keyval(matval(m, 'I'), pts)
keyval(matval(cream_m, 'I'), [(1617, 6.0), (1643, 6.0), (1648, 2.2), (1782, 2.2)])
keyval(matval(cyan_m, 'I'), [(1617, 5.0), (1643, 5.0), (1648, 1.4), (1782, 1.4)])  # low enough that AgX keeps the cyan saturated
for k, m in enumerate(wing_ms):
    keyval(matval(m, 'I'), [(1384, 3.0), (1617, 6.0), (1643, 6.0), (1648, 1.0 - .2 * k), (1782, 1.6)])
# trailing shock rings shed by the spear (world space, perpendicular to flight)
for k, f in enumerate([1650, 1663, 1688, 1716, 1744]):
    s.frame_set(f); tipw = MG.matrix_world @ V((0, 0, -1.3)); ax = (MG.matrix_world.to_3x3() @ V((0, 0, -1))).normalized()
    make_ring('giant ring %d' % k, None, tipw - ax * 3.0, ax, f, f + 14, 1.5, 7.5, 1.6)
# sky motes: small emissive particles scattered around the flight path (parallax "bokeh" dots of the source)
mm = mat_emit('FX3 motes', (.75, .9, 1.0), 9.0)
bm = bmesh.new()
s.frame_set(1647); pA = MG.matrix_world.translation.copy(); s.frame_set(1762); pB = MG.matrix_world.translation.copy()
for k in range(140):
    t = RNG.random(); c = pA.lerp(pB, t) + V((RNG.gauss(0, 7), RNG.gauss(0, 7), RNG.gauss(0, 5)))
    r = RNG.uniform(.015, .05)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=M.Translation(c))
me = bpy.data.meshes.new('FX3 sky motes'); bm.to_mesh(me); bm.free(); me.materials.append(mm)
motes = bpy.data.objects.new('FX3 sky motes', me); link(motes); keyvis(motes, [(1645, 1770)])
gl = point_light('FX3 giant spear light', (.35, .65, 1.0), [(1645, 0), (1650, 6000), (1760, 6000), (1782, 3000), (1790, 0)], radius=3.0)
gl.parent = MG; gl.location = (0, -.06, -.9)

# R2: cloud / dust cards hiding the spear's ground entry (source f1762–1782: spear dives into bright dust clouds)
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
cam5 = O['SEG3 C5']
hit = None
for f in range(1750, 1800):
    s.frame_set(f); tip = MG.matrix_world @ V((0, 0, -1.37))
    if tip.z < 2.0: hit = (f, tip.copy()); break
if hit is None: s.frame_set(1782); hit = (1782, MG.matrix_world @ V((0, 0, -1.37)))
LOG['spear_ground_entry'] = [hit[0], [round(x, 2) for x in hit[1]]]
hp = V((hit[1].x, hit[1].y, 0))
clouds = []
cl_ms = [mat_cloud('FX3 landing cloud %d' % k, col=c, em=e, seed=k * 1.7) for k, (c, e) in enumerate([((.42, .40, .38), .8), ((.28, .27, .26), .7), ((.58, .58, .60), .9)])]
for k in range(16):
    r = RNG.uniform(0, 9); a = RNG.uniform(0, math.tau)
    p = hp + V((r * math.cos(a), r * math.sin(a), RNG.uniform(.3, 3.5)))
    o = annulus('FX3 landing cloud card %d' % k, cl_ms[k % 3], r0=0.0, r1=1.0, nu=32, nv=6)
    o.location = p; sc = RNG.uniform(5, 11); o.scale = (sc, sc * RNG.uniform(.55, .9), 1)
    c = o.constraints.new('DAMPED_TRACK'); c.target = cam5; c.track_axis = 'TRACK_Z'; clouds.append(o)
# low dense dust bank on the camera side of the entry point: the part of the spear that the layout drives below ground is veiled
cf = cam_frame(1766, cam5); toward = V((cf['loc'].x - hp.x, cf['loc'].y - hp.y, 0)).normalized()
for k in range(7):
    p = hp + toward * RNG.uniform(3.0, 7.0) + V((RNG.uniform(-4, 4), RNG.uniform(-4, 4), RNG.uniform(.3, 2.5)))
    o = annulus('FX3 landing dust bank %d' % k, cl_ms[k % 3], r0=0.0, r1=1.0, nu=32, nv=6)
    o.location = p; sc = RNG.uniform(4, 7); o.scale = (sc, sc * .6, 1)
    c = o.constraints.new('DAMPED_TRACK'); c.target = cam5; c.track_axis = 'TRACK_Z'; clouds.append(o)
for o in clouds: keyvis(o, [(1752, 1794)])
for m in cl_ms:
    keyval(matval(m, 'OPACITY'), [(1752, 0.0), (1760, 1.0), (1785, 1.0), (1794, 0.0)])
# dust burst at the entry point (expanding ring + light)
make_ring('landing dust ring', None, hp + V((0, 0, .8)), V((0, 0, 1)), hit[0], min(hit[0] + 18, 1800), 2.0, 14.0, 1.4)

# ================================================================= E8 · C5 tail (1836–1852): descending spear light on Titan raising sword
d = bpy.data.lights.new('FX3 descending spear light', 'SPOT'); d.color = (.45, .68, 1.0); d.spot_size = math.radians(70); d.spot_blend = .6
lo = bpy.data.objects.new('FX3 descending spear light', d); link(lo)
s.frame_set(1846); tc = O['TITAN_ROOT'].matrix_world.translation.copy()
lo.location = tc + V((-1.5, 1.0, 9.0)); lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (tc + V((0, 0, 1.8)) - lo.location).to_track_quat('-Z', 'Y')
for f, e in [(1830, 0), (1838, 1500), (1846, 4500), (1850, 4000), (1860, 2500), (1882, 2000)]:
    d.energy = e; d.keyframe_insert('energy', frame=f)
# ================================================================= compositor: dispersion, beat grade, ghosts, streak glints
nt = s.node_tree
comp = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeComposite')
src_link = comp.inputs['Image'].links[0]; src = src_link.from_socket
def cnode(t, name, x, y):
    n = nt.nodes.new(t); n.name = n.label = name; n.location = (x, y); return n
ld = cnode('CompositorNodeLensdist', 'FX3 dispersion', 300, 300); ld.inputs['Distortion'].default_value = 0
nt.links.new(src, ld.inputs['Image'])
keyval(ld.inputs['Dispersion'], [(1384, 0), (1392, 0), (1393, .015), (1395, .03), (1398, .015), (1405, .012), (1407, .035), (1411, .03), (1413, 0),
                                 (1463, 0), (1464, .02), (1466, 0), (1574, 0), (1575, .015), (1578, 0), (1646, 0), (1650, .012), (1760, .012), (1770, 0)])
gr = cnode('CompositorNodeMixRGB', 'FX3 beat grade', 500, 300); gr.blend_type = 'MULTIPLY'
gr.inputs[2].default_value = (.20, .34, .95, 1)
nt.links.new(ld.outputs[0], gr.inputs[1])
keyval(gr.inputs['Fac'], [(1384, 0), (1391, 0), (1392, .35), (1393, .85), (1397, .8), (1398, .35), (1399, 0), (1406, 0), (1407, .5), (1410, .4), (1412, 0),
                          (1574, 0), (1575, .25), (1578, 0), (1644, 0), (1782, 0)])  # R2: no multiply over the giant spear (keeps cream white)
tn = cnode('CompositorNodeMixRGB', 'FX3 sky tint', 600, 450); tn.blend_type = 'COLOR'
tn.inputs[2].default_value = (.10, .30, 1.0, 1)
nt.links.new(gr.outputs[0], tn.inputs[1])
# R2: sky tint only on darker pixels (luminance mask) so the cream blade / cyan edge keep their colour
bw = cnode('CompositorNodeRGBToBW', 'FX3 tint luma', 450, 600); nt.links.new(gr.outputs[0], bw.inputs[0])
mr = cnode('CompositorNodeMapRange', 'FX3 tint mask', 520, 600); nt.links.new(bw.outputs[0], mr.inputs[0])
mr.inputs[1].default_value = .12; mr.inputs[2].default_value = .45; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0; mr.use_clamp = True
mk = cnode('CompositorNodeMath', 'FX3 tint fac', 560, 600); mk.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], mk.inputs[0])
keyval(mk.inputs[1], [(1384, 0), (1646, 0), (1652, .9), (1758, .9), (1770, .2), (1782, 0)])
nt.links.new(mk.outputs[0], tn.inputs['Fac'])
gr = tn
gh = cnode('CompositorNodeGlare', 'FX3 ghosts', 500, 0); gh.glare_type = 'GHOSTS'
gh.inputs['Threshold'].default_value = 1.4
nt.links.new(gr.outputs[0], gh.inputs['Image'])
ad1 = cnode('CompositorNodeMixRGB', 'FX3 ghosts add', 700, 300); ad1.blend_type = 'ADD'
nt.links.new(gr.outputs[0], ad1.inputs[1]); nt.links.new(gh.outputs['Glare'], ad1.inputs[2])
keyval(ad1.inputs['Fac'], [(1384, 0), (1616, 0), (1617, .9), (1644, .9), (1648, .25), (1660, 0), (1700, 0)])
stk = cnode('CompositorNodeGlare', 'FX3 streak glints', 700, 0); stk.glare_type = 'STREAKS'
stk.inputs['Threshold'].default_value = 2.0
try:
    stk.inputs['Streaks'].default_value = 2; stk.inputs['Streaks Angle'].default_value = math.radians(4); stk.inputs['Fade'].default_value = .93
except Exception: pass
nt.links.new(ad1.outputs[0], stk.inputs['Image'])
ad2 = cnode('CompositorNodeMixRGB', 'FX3 streak add', 900, 300); ad2.blend_type = 'ADD'
nt.links.new(ad1.outputs[0], ad2.inputs[1]); nt.links.new(stk.outputs['Glare'], ad2.inputs[2])
keyval(ad2.inputs['Fac'], [(1384, 0), (1392, 0), (1393, .8), (1398, .5), (1399, 0), (1406, 0), (1407, .8), (1411, .5), (1412, 0), (1463, 0), (1464, .05), (1466, 0),
                           (1572, 0), (1574, .6), (1576, 0)])
for l in list(comp.inputs['Image'].links): nt.links.remove(l)
nt.links.new(ad2.outputs[0], comp.inputs['Image'])
for n in [n for n in nt.nodes if n.bl_idname == 'CompositorNodeViewer']:
    for l in list(n.inputs[0].links): nt.links.remove(l)
    nt.links.new(ad2.outputs[0], n.inputs[0])
set_interp(nt, 'LINEAR')

# all FX3 material keys: linear between beats
for m in bpy.data.materials:
    if m.name.startswith('FX3') and m.node_tree and m.node_tree.animation_data:
        for fc in m.node_tree.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                if fc.data_path.endswith('default_value') and 'TIME' not in fc.data_path: k.interpolation = 'LINEAR'

# ---------------------------------------------------------------- render settings needed by FX (no camera/anim change)
try:
    s.eevee.volumetric_end = max(s.eevee.volumetric_end, 120.0)
except Exception: pass

s.frame_set(F0)
LOG['objects'] = len(COL.all_objects)
print('FX3_LOG', json.dumps(LOG, ensure_ascii=False))
if OUT:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
print('FX3_DONE')
