# FX4 · SEG4 (4K f1883–f2491) native 3D VFX pass, same look language as FX3 R2
# (flat high-key blades + hard colour bands, additive emissive ribbons/rings, compositor glow).
# Usage:  Blender -b <any SEG4 blend, e.g. SEG4-r3.blend or ENVC seg4_env.blend> --disable-autoexec -P apply_fx.py -- <out.blend>
# Needs fxkit.py next to this file.  Adds collection "FX4" + compositor nodes "FX4*", parks the blocking FX placeholders
# ("SEG4 violet*/blue contact*/blue sword trail*/effect ray*/spark*/blue point") in a hidden collection.
# Never writes cameras, characters, weapons or their animation.  Idempotent on its own output.
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else None
s = bpy.context.scene; O = bpy.data.objects
F0, F1 = 1883, 2491
RNG = random.Random(1883)
LOG = {}
HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- idempotency + placeholders
def purge_previous():
    c = bpy.data.collections.get('FX4')
    if c:
        for o in list(c.all_objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(c)
    nt0 = s.node_tree
    if nt0:
        up = None; d0 = nt0.nodes.get('FX4 dispersion')
        if d0 and d0.inputs['Image'].links: up = d0.inputs['Image'].links[0].from_socket
        for n in list(nt0.nodes):
            if n.name.startswith('FX4'): nt0.nodes.remove(n)
        if up is not None:
            for n in [n for n in nt0.nodes if n.bl_idname in ('CompositorNodeComposite', 'CompositorNodeViewer')]:
                nt0.links.new(up, n.inputs[0])
purge_previous()
COL = bpy.data.collections.new('FX4'); s.collection.children.link(COL)
exec(open(os.path.join(HERE, 'fxkit.py')).read())
_cf_raw, _cf_cache = cam_frame, {}
def cam_frame(f, cam=None):
    # camera matrices only depend on the camera's own animation -> cache per (frame, camera)
    if cam is None: return _cf_raw(f, cam)
    k = (f, cam.name)
    if k not in _cf_cache: _cf_cache[k] = _cf_raw(f, cam)
    return _cf_cache[k]

def park():
    dis = bpy.data.collections.get('FX4_parked_blocking_fx') or bpy.data.collections.new('FX4_parked_blocking_fx')
    if dis.name not in [c.name for c in s.collection.children]: s.collection.children.link(dis)
    dis.hide_render = True; dis.hide_viewport = True; names = []
    for o in list(O):
        if o.name.startswith(('SEG4 violet', 'SEG4 blue contact', 'SEG4 blue sword trail', 'SEG4 effect ray', 'SEG4 spark', 'SEG4 blue point')):
            for c in list(o.users_collection):
                if c != dis: c.objects.unlink(o)
            if o.name not in dis.objects: dis.objects.link(o)
            names.append(o.name)
    LOG['parked'] = names
park()

def cam(n): return O['SEG4_' + n]
def mesh_world(o, idx=None):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); mw = o.matrix_world
    vs = [mw @ me.vertices[i].co for i in idx] if idx is not None else [mw @ v.co for v in me.vertices]
    e.to_mesh_clear(); return vs
def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); bm = bmesh.new()
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); tmp = bmesh.new(); tmp.from_mesh(me); tmp.transform(o.matrix_world)
        m2 = bpy.data.meshes.new('_tmp'); tmp.to_mesh(m2); bm.from_mesh(m2); bpy.data.meshes.remove(m2); tmp.free(); e.to_mesh_clear()
    t = BVHTree.FromBMesh(bm); bm.free(); return t

TBL = [O[n] for n in ('Line001_Sable_0', 'Line003_Sable_0') if O.get(n)]
LSW = O.get('武器_mesh.002'); DSH = O.get('武器_mesh'); TBODY = O.get('TITAN.body')
GRIP = O.get('TITAN_SWORD_GRIP')

def t_tips(f):
    """world tips of the two Thanos blades (upper first)."""
    s.frame_set(f); g = GRIP.matrix_world.translation; tips = []
    for b in TBL:
        vs = mesh_world(b); tips.append(max(vs, key=lambda p: (p - g).length))
    return sorted(tips, key=lambda p: -p.z)
L_IDX = None
def l_blade(f):
    """(base, tip) of Lindverne's greatsword in world space (tip = rest-mesh min-x vertex, as in SEG3 build)."""
    global L_IDX
    if L_IDX is None:
        vs = LSW.data.vertices; L_IDX = (max(range(len(vs)), key=lambda i: vs[i].co.x), min(range(len(vs)), key=lambda i: vs[i].co.x))
    s.frame_set(f); a, b = mesh_world(LSW, L_IDX); return a, b
def clamp01(x): return max(0.0, min(1.0, x))
def scr_dir(cf, du, dv):
    return (cf['right'] * du - cf['up'] * dv)

# ---------------------------------------------------------------- shared materials (palette)
PURPLE_CORE = srgb(255, 232, 255); PURPLE = srgb(185, 80, 255); PINK = srgb(255, 90, 205); VIOLET = srgb(95, 25, 210)
BLUE = srgb(70, 150, 255); CYAN = srgb(40, 200, 230); GOLD = srgb(255, 196, 90); WHITE = (1, 1, 1)

def glow_copy(src, name, mat, offset_m, parent_to_src=True):
    """Glow skin: new object sharing src mesh, pushed out along normals by offset_m (world), object-level material."""
    o = bpy.data.objects.new(name, src.data); link(o)
    o.parent = src; o.matrix_parent_inverse = M.Identity(4)
    sc = sum(src.matrix_world.to_scale()) / 3 or 1.0
    md = o.modifiers.new('FX4 push', 'DISPLACE'); md.mid_level = 0.0; md.strength = offset_m / sc
    for i in range(len(o.material_slots)):
        o.material_slots[i].link = 'OBJECT'; o.material_slots[i].material = mat
    # copy armature deformation if the source is skinned
    for m0 in src.modifiers:
        if m0.type == 'ARMATURE':
            am = o.modifiers.new('FX4 arm', 'ARMATURE'); am.object = m0.object; am.use_vertex_groups = m0.use_vertex_groups
            o.modifiers.move(len(o.modifiers) - 1, 0)
    return o

def mat_skin(name, face, edge, strength):
    """Opaque flat high-key skin: facing colour -> edge colour by Layer Weight; emission only."""
    m, nt = new_mat(name); m.surface_render_method = 'DITHERED'
    I = value(nt, 'I', strength); lw = N(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .35
    col = mix_col(nt, math_(nt, 'POWER', lw.outputs['Facing'], 1.6), face, edge)
    em = N(nt, 'ShaderNodeEmission'); nt.links.new(col, em.inputs['Color']); nt.links.new(I, em.inputs['Strength'])
    out = N(nt, 'ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs['Surface']); return m

def screen_rays(tag, cam_o, frames, center_fn, size_fn, I_fn, rays=((0, 1.0, .010), (90, .75, .008), (45, .22, .006), (-45, .22, .006)),
                core=PURPLE_CORE, edge=PURPLE, disc_col=PURPLE):
    """Star flare: soft disc + hard screen-aligned rays (angle deg in screen, length as frame-width fraction)."""
    dm = mat_disc('FX4 %s disc' % tag, col=disc_col, core=core); disc = annulus('FX4 %s disc' % tag, dm, r0=0, r1=1, nu=48, nv=8)
    c = disc.constraints.new('DAMPED_TRACK'); c.target = cam_o; c.track_axis = 'TRACK_Z'
    rm = mat_beam('FX4 %s ray' % tag, core=core, edge=edge, kcore=7, khalo=1.0, pcore=10, endfade=.5, grain=.15, seed=len(tag))
    robs = [unit_ribbon('FX4 %s ray %d' % (tag, k), rm) for k in range(len(rays))]
    for f in frames:
        cf = cam_frame(f, cam_o); p = V(center_fn(f)); d = depth(cf, p) - .3
        hw = d * cf['k'] * 2; I = I_fn(f)
        key_obj(disc, f, loc=p - cf['fwd'] * .3, scale=size_fn(f) * hw)
        for (ang, ln, w), o in zip(rays, robs):
            a = math.radians(ang); dirv = cf['right'] * math.cos(a) + cf['up'] * math.sin(a)
            L = ln * hw * (.6 + .4 * clamp01(I / 8)); q = p - cf['fwd'] * .3
            place_ribbon(o, q - dirv * L / 2, q + dirv * L / 2, w * hw, cf, f)
        keyval(matval(dm, 'I'), [(f, I)]); keyval(matval(rm, 'I'), [(f, I * .9)])
    for o in [disc] + robs: keyvis(o, [(frames[0], frames[-1])])
    return disc, robs, dm, rm

def spark_burst(tag, cam_o, origin, f0, n, speed, life, col_core, col_edge, I0, gravity=9.8, spread=V((1, 1, 1)), bias=V((0, 0, 0)), width=.012, seed=0):
    m = mat_beam('FX4 %s sparks' % tag, core=col_core, edge=col_edge, kcore=6, khalo=.8, pcore=8, endfade=.3, grain=.2, seed=seed)
    r = random.Random(seed * 31 + n); obs = []
    for k in range(n):
        o = unit_ribbon('FX4 %s spark %d' % (tag, k), m)
        d = (V((r.uniform(-1, 1) * spread.x, r.uniform(-1, 1) * spread.y, r.uniform(-1, 1) * spread.z)) + bias).normalized()
        sp = speed * r.uniform(.5, 1.3); lf = int(life * r.uniform(.6, 1.0))
        for i in range(lf + 1):
            f = f0 + i; t = i / 30; cf = cam_frame(f, cam_o)
            p = V(origin) + d * sp * t + V((0, 0, -.5 * gravity * t * t)); tail = p - (d * sp + V((0, 0, -gravity * t))) * (1 / 30) * 1.3
            place_ribbon(o, tail, p, width, cf, f)
        keyvis(o, [(f0, f0 + lf)]); obs.append(o)
    keyval(matval(m, 'I'), [(f0, I0), (f0 + life // 2, I0 * .6), (f0 + life, 0)])
    return obs

def motes(name, centers, radius, n, size, col, strength, vis, seed, drift=V((0, 0, .02)), f_anim=None):
    mm = mat_emit('FX4 %s' % name, col, strength); bm = bmesh.new(); r = random.Random(seed)
    for k in range(n):
        c = V(centers[k % len(centers)]) + V((r.gauss(0, radius), r.gauss(0, radius), r.gauss(0, radius * .7)))
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size * r.uniform(.5, 1.4), matrix=M.Translation(c))
    me = bpy.data.meshes.new('FX4 ' + name); bm.to_mesh(me); bm.free(); me.materials.append(mm)
    o = bpy.data.objects.new('FX4 ' + name, me); link(o); keyvis(o, [vis])
    if f_anim:
        a, b = f_anim; key_obj(o, a, loc=V((0, 0, 0))); key_obj(o, b, loc=drift * (b - a))
    return o, mm

def dust_cards(tag, cam_o, centers, f0, f1, size0, size1, col=(.42, .38, .34), em=.6, n_per=3, seed=0, opacity=1.0, rise=1.0):
    ms = [mat_cloud('FX4 %s dust %d' % (tag, k), col=tuple(c * (1 + .15 * k) for c in col), em=em, seed=seed + k * 1.3) for k in range(2)]
    r = random.Random(seed); obs = []
    for ci, c in enumerate(centers):
        for k in range(n_per):
            o = annulus('FX4 %s dust card %d_%d' % (tag, ci, k), ms[k % 2], r0=0, r1=1, nu=32, nv=6)
            off = V((r.uniform(-1, 1), r.uniform(-1, 1), 0)) * size0 * .6
            for f, sc, z in ((f0, size0, .3), (f1, size1, .3 + rise)):
                key_obj(o, f, loc=V(c) + off * (1 + (f - f0) / max(1, f1 - f0)) + V((0, 0, z * sc / max(size1, .01) + .2)), scale=(sc, sc * .65, 1))
            cn = o.constraints.new('DAMPED_TRACK'); cn.target = cam_o; cn.track_axis = 'TRACK_Z'
            keyvis(o, [(f0, f1)]); obs.append(o)
    for m in ms:
        keyval(matval(m, 'OPACITY'), [(f0, 0), (f0 + 3, opacity), (f1 - (f1 - f0) // 3, opacity * .8), (f1, 0)])
    return obs

# ================================================================= E01 · C00 f1904–2040: Thanos sword purple crystal glow (also lit through C02–C04)
sw_skin = mat_skin('FX4 thanos blade skin', srgb(235, 150, 255), srgb(140, 40, 255), 0.0)
sw_rim = mat_rim_shell('FX4 thanos blade rim'); 
for nd in sw_rim.node_tree.nodes:
    if nd.bl_idname == 'ShaderNodeEmission': nd.inputs['Color'].default_value = (*PINK, 1)
for b in TBL:
    k1 = glow_copy(b, 'FX4 %s purple skin' % b.name, sw_skin, .004); k2 = glow_copy(b, 'FX4 %s purple rim' % b.name, sw_rim, .03)
    SWW = [(1904, 1922), (1929, 1960), (2004, 2040), (2126, 2147)]
    keyvis(k1, SWW); keyvis(k2, SWW)
keyval(matval(sw_skin, 'I'), [(1903, 0), (1906, .5), (1910, 1.0), (1922, 1.0), (1929, 1.2), (2040, 1.2), (2126, .9), (2147, .9)])
keyval(matval(sw_rim, 'I'), [(1903, 0), (1910, 3.0), (1960, 3.5), (2040, 3.5), (2126, 2.5), (2147, 2.5)])

# ================================================================= E02 · C01 f1923–1927: blue light spear crossing the sky
c1 = cam('C01'); cf = cam_frame(1923, c1); dsky = 30.0
bolt_root = bpy.data.objects.new('FX4 sky spear', None); bolt_root.rotation_mode = 'QUATERNION'; link(bolt_root)
cream = mat_flat('FX4 spear cream', srgb(250, 248, 235), 3.0); cyanm = mat_flat('FX4 spear cyan', CYAN, 1.6)
bb = build_blade('FX4 sky spear blade', bolt_root, mat=cream)
eb = [build_edge_band('FX4 sky spear edge %+d' % sd, bolt_root, sd, cyanm, lambda t: max(blade_profile(t), .001) * .9, lambda t: max(blade_profile(t), .001) + .05 + teeth(t)) for sd in (1, -1)]
shaft = path_ribbon('FX4 sky spear shaft', mat_beam('FX4 sky spear shaft glow', core=(.85, .95, 1), edge=BLUE, kcore=5, khalo=1.2, pcore=6, endfade=.08, grain=.5, seed=3),
                    [(0, 0, -.46 + 2.2 * i / 20) for i in range(21)], [.05] * 21, [(1, 0, 0)] * 21); shaft.parent = bolt_root
trail = unit_ribbon('FX4 sky spear trail', mat_beam('FX4 sky spear trail', core=(.6, .85, 1), edge=(.05, .25, 1), kcore=3, khalo=1, pcore=8, endfade=.1, seed=4))
A = scr(cf, .38, .22, dsky); B = scr(cf, 1.15, .78, dsky); dvec = (B - A); spd = dvec.length / 4.2; dn = dvec.normalized()
q = dn.to_track_quat('-Z', 'Y')
for f in range(1923, 1928):
    p = A + dn * spd * (f - 1923 + .4); key_obj(bolt_root, f, loc=p, rot=q, scale=1.6)
    place_ribbon(trail, p - dn * 9.0, p - dn * 1.5, .5, cam_frame(f, c1), f)
for o in [bb, *eb, shaft, trail]: keyvis(o, [(1923, 1927)])

# ================================================================= E03 · C02 f1929–1960: spear meets the raised sword – purple star, beam, concentric arcs
c2 = cam('C02')
tipC2 = {f: t_tips(f)[0] for f in range(1929, 1961)}
starI = lambda f: 10 if f < 1932 else 8 + 1.5 * math.sin((f - 1929) * .7)
screen_rays('C02 star', c2, list(range(1929, 1961)), lambda f: tipC2[f], lambda f: .045 + .01 * math.sin(f * .5), starI,
            rays=((90, 1.6, .010), (0, .9, .009), (30, .25, .005), (-30, .25, .005)))
# incoming beam (the thrown spear's energy) from upper-left into the star
bm_m = mat_beam('FX4 C02 beam', core=(.92, .95, 1), edge=(.35, .5, 1), kcore=6, khalo=1.4, pcore=10, endfade=.05, grain=.4, seed=7)
beam = unit_ribbon('FX4 C02 beam', bm_m)
for f in range(1929, 1961):
    cf = cam_frame(f, c2); p = tipC2[f]; d = depth(cf, p)
    place_ribbon(beam, scr(cf, .30, .05, d * 1.05), p, .10, cf, f)
keyval(matval(bm_m, 'I'), [(1929, 5), (1945, 4), (1960, 3)]); keyvis(beam, [(1929, 1960)])
# concentric purple arcs spawned from the contact (facing camera)
for k, f0 in enumerate([1931, 1937, 1943, 1949, 1955]):
    cf = cam_frame(f0, c2); make_ring('C02 arc %d' % k, None, tipC2[f0], -cf['fwd'], f0, min(f0 + 12, 1960), .4, 3.2, 2.4)
for o in COL.objects:
    if o.name.startswith('FX4 C02 arc'):
        mt = o.data.materials[0]
        for nd in mt.node_tree.nodes:
            if nd.bl_idname == 'ShaderNodeMix' and nd.data_type == 'RGBA': nd.inputs[6].default_value = (*PURPLE_CORE, 1); nd.inputs[7].default_value = (*PURPLE, 1)
point_light('FX4 C02 light', PURPLE, [(1928, 0), (1929, 2500), (1960, 2000), (1961, 0)], loc_fn=lambda f: tipC2.get(f, tipC2[1960]) + V((0, -1, 0)), radius=.5)
motes('C02 motes', [tipC2[1945]], 1.6, 70, .02, PINK, 10, (1931, 1960), 11, drift=V((0, 0, .03)), f_anim=(1931, 1960))

# ================================================================= E04 · C03 f1961–2003: distant purple star on the ground, light pillar, diagonal purple wave
c3 = cam('C03')
s.frame_set(1980); tp3 = t_tips(1980)[0]
screen_rays('C03 star', c3, list(range(1961, 2004)), lambda f: tp3, lambda f: .03, lambda f: 9 + 1.5 * math.sin(f * .6),
            rays=((90, 2.2, .006), (0, 1.2, .006), (20, .15, .003), (-20, .15, .003)))
cf = cam_frame(1980, c3); d3 = depth(cf, tp3)
wave_ms = [mat_flame('FX4 C03 wave %d' % k, core=PURPLE_CORE, edge=VIOLET, seed=k * 5.1, freq=3 + k) for k in range(3)]
for k, m in enumerate(wave_ms):
    pts, ws, sds = [], [], []
    for i in range(41):
        t = i / 40; u = .52 + .50 * t; v = .95 - .85 * t ** .8 - .05 * k
        pts.append(scr(cf, u, v, d3 * (1 - .15 * t))); ws.append(d3 * cf['k'] * 2 * (.05 + .10 * math.sin(math.pi * t)) * (1 - .25 * k))
        sds.append(-cf['fwd'].cross(scr_dir(cf, .5, -.85).normalized()))
    o = path_ribbon('FX4 C03 wave %d' % k, m, pts, ws, sds); keyvis(o, [(1961, 2003)])
    keyval(matval(m, 'I'), [(1961, 2.2 - .5 * k), (2003, 2.0 - .5 * k)])
animate_time(wave_ms, 1961, 2003, .05)
point_light('FX4 C03 light', PURPLE, [(1960, 0), (1961, 2500), (2003, 2500), (2004, 0)], loc_fn=lambda f: tp3 + V((0, 0, .5)), radius=1.0)

# ================================================================= E05 · C04 f2004–2040: magic circle around the raised sword
c4 = cam('C04')
tipC4 = {f: t_tips(f)[0] for f in range(2004, 2041)}
def magic_circle(tag, cam_o, frames, center_fn, R0, I0, spin=.04):
    root = bpy.data.objects.new('FX4 %s circle' % tag, None); root.rotation_mode = 'QUATERNION'; link(root)
    parts = []
    dm = mat_disc('FX4 %s centre' % tag, col=PURPLE, core=PURPLE_CORE); dsk = annulus('FX4 %s centre' % tag, dm, r0=0, r1=1, nu=48, nv=8); dsk.parent = root; dsk.scale = (.55,) * 3
    parts.append(dsk)
    rm = []
    for k, (r0, r1, I) in enumerate([(.22, .36, 1.0), (.40, .54, .8), (.58, .72, .8), (.76, .88, .6), (.92, 1.0, .5)]):
        m = mat_ring('FX4 %s ring %d' % (tag, k), col=PURPLE_CORE, edge=PURPLE, seed=k * 3.3); rm.append((m, I))
        o = annulus('FX4 %s ring %d' % (tag, k), m, r0=r0 / r1, r1=1.0, nu=128, nv=2); o.parent = root; o.scale = (r1,) * 3
        o.rotation_mode = 'QUATERNION'; parts.append(o)
        for f in (frames[0], frames[-1]):
            key_obj(o, f, rot=Q((0, 0, 1), (spin if k % 2 else -spin) * (f - frames[0]) * (1 + .3 * k)))
        fc = [c for c in o.animation_data.action.fcurves if c.data_path == 'rotation_quaternion']
        for c in fc:
            for kp in c.keyframe_points: kp.interpolation = 'LINEAR'
    for f in frames:
        cf = cam_frame(f, cam_o); p = V(center_fn(f))
        key_obj(root, f, loc=p - cf['fwd'] * .2, rot=(-cf['fwd']).to_track_quat('Z', 'Y'), scale=R0 * (1 + .04 * math.sin(f * .45)))
        keyval(matval(dm, 'I'), [(f, I0 * 1.6)])
        for m, I in rm: keyval(matval(m, 'I'), [(f, I0 * I * (.85 + .15 * math.sin(f * .7 + I * 9)))])
    for o in parts: keyvis(o, [(frames[0], frames[-1])])
    return root
magic_circle('C04', c4, list(range(2004, 2041)), lambda f: tipC4[f], 2.6, 3.0)
motes('C04 motes', [tipC4[2020]], 1.8, 120, .025, PINK, 9, (2004, 2040), 12, drift=V((0, 0, .04)), f_anim=(2004, 2040))
point_light('FX4 C04 light', PURPLE, [(2003, 0), (2004, 2500), (2040, 2500), (2041, 0)], loc_fn=lambda f: tipC4.get(f, tipC4[2040]), radius=.8)

# ================================================================= E06 · C05 f2046–2104: Eldreda's landing dust (purple-lit)
c5 = cam('C05')
EM = O.get('艾尔妲_mesh')
s.frame_set(2060); ec = V((-0.47, 0.0, 0.0))
if EM:
    vs = [p for p in mesh_world(EM) if abs(p.x) < 20 and abs(p.y) < 20]; ec = sum(vs, V()) / len(vs); ec.z = 0
dust_cards('C05', c5, [ec + V((.8, 1.2, 0)), ec + V((-.6, 1.8, 0)), ec + V((1.5, .4, 0))], 2048, 2100, .6, 2.4, col=(.40, .33, .48), em=.7, n_per=3, seed=5, opacity=.8)

# ================================================================= E07 · C07 f2126–2158: purple orb at Thanos, pink flash (2140), blue aura on Lindverne's blade (2146–2158)
c7 = cam('C07')
tipC7 = {f: t_tips(f)[0] for f in range(2126, 2148)}
magic_circle('C07', c7, list(range(2126, 2148)), lambda f: tipC7[f], 2.6, 2.6, spin=.08)
lb = {f: l_blade(f) for f in range(2126, 2159)}
screen_rays('C07 pink flash', c7, list(range(2138, 2146)), lambda f: lb[f][0].lerp(lb[f][1], .5), lambda f: .03,
            lambda f: {2138: 2, 2139: 5, 2140: 7, 2141: 6, 2142: 4, 2143: 3, 2144: 5, 2145: 2}[f],
            rays=((90, .9, .010), (0, .3, .006)), core=srgb(255, 170, 225), edge=PINK, disc_col=PINK)
spark_burst('C07 pink', c7, lb[2140][0].lerp(lb[2140][1], .5), 2140, 24, 3.0, 10, (1, .85, .95), PINK, 6, gravity=2.0, seed=71, width=.01)
motes('C07 blue aura', [lb[2152][0].lerp(lb[2152][1], t) for t in (.2, .5, .8)], .35, 90, .012, BLUE, 12, (2146, 2158), 13, drift=V((-.04, 0, .03)), f_anim=(2146, 2158))
lsk = mat_skin('FX4 L blade skin', srgb(40, 50, 120), srgb(130, 185, 255), 0.0); lrim = mat_rim_shell('FX4 L blade rim', col=BLUE)
for o in (glow_copy(LSW, 'FX4 L blade skin', lsk, .004), glow_copy(LSW, 'FX4 L blade rim', lrim, .03)):
    keyvis(o, [(2144, 2230)] if o.name.endswith('skin') else [(2144, 2230), (2462, 2491)])
keyval(matval(lsk, 'I'), [(2143, 0), (2146, 1.4), (2230, 1.4)])
keyval(matval(lrim, 'I'), [(2143, 0), (2146, 3), (2230, 3), (2462, 2), (2491, 3)])

# ================================================================= E08 · C08 f2159–2230: greatsword spin/jump slashes – swept blue arcs + impact flashes
c8 = cam('C08')
LBC8 = {f: l_blade(f) for f in range(2157, 2232)}
def sweep_trail(tag, a, b, I0, col_core=(.9, .95, 1), col_edge=(.15, .35, 1)):
    """Swept surface between blade base->tip over frames a..b (u=time, v=along blade); head/tail keyed to the current frame."""
    m = mat_beam('FX4 %s' % tag, core=col_core, edge=col_edge, kcore=5, khalo=1.2, pcore=6, endfade=.02, grain=.45, seed=len(tag))
    # across profile should favour the tip: remap v by swapping core/halo using pcore small; emphasise with mesh widths
    vs, fs, uvs = [], [], []; n = b - a; nv = 6
    for i in range(n + 1):
        base, tip = LBC8[a + i]
        for j in range(nv + 1):
            t = .82 + .26 * j / nv; p = base.lerp(tip, t); vs.append(tuple(p)); uvs.append((i / n, j / nv))
    for i in range(n):
        for j in range(nv):
            k = i * (nv + 1) + j; fs.append((k, k + nv + 1, k + nv + 2, k + 1))
    o = mesh_obj('FX4 %s' % tag, vs, fs, uvs, m)
    for f in range(a, b + 4):
        u = (f - a) / n; keyval(matval(m, 'S'), [(f, u + .02)]); keyval(matval(m, 'T'), [(f, u - .55)])
    keyval(matval(m, 'I'), [(a, I0), (b, I0), (b + 3, 0)]); keyvis(o, [(a, b + 3)])
    return o
for k, (a, b) in enumerate([(2160, 2168), (2168, 2176), (2176, 2183), (2183, 2190), (2192, 2201), (2214, 2222)]):
    sweep_trail('C08 arc %d' % k, a, b, 5.0)
for k, f0 in enumerate([2172, 2179, 2186, 2199]):
    base, tip = LBC8[f0]
    screen_rays('C08 hit %d' % k, c8, list(range(f0 - 1, f0 + 3)), lambda f, tip=tip, base=base: base.lerp(tip, .8), lambda f: .03,
                lambda f, f0=f0: {f0 - 1: 3, f0: 9, f0 + 1: 5, f0 + 2: 2}[f], rays=((0, .9, .008), (90, .5, .006)), core=WHITE, edge=BLUE, disc_col=BLUE)
    spark_burst('C08 hit %d' % k, c8, base.lerp(tip, .8), f0, 10, 4.0, 7, (.85, .9, 1), BLUE, 5, gravity=3, seed=80 + k, width=.008)
base, tip = LBC8[2222]
screen_rays('C08 burst', c8, list(range(2220, 2227)), lambda f: base.lerp(tip, .7), lambda f: .06,
            lambda f: {2220: 3, 2221: 7, 2222: 9, 2223: 8, 2224: 5, 2225: 3, 2226: 1}[f], rays=((0, 1.6, .012), (90, .9, .01), (45, .3, .006), (-45, .3, .006)), core=WHITE, edge=BLUE, disc_col=BLUE)
spark_burst('C08 burst', c8, base.lerp(tip, .7), 2221, 40, 5.0, 10, (.9, .95, 1), BLUE, 6, gravity=2, seed=88, width=.01)
point_light('FX4 C08 light', BLUE, [(2158, 0), (2159, 300), (2172, 1000), (2174, 300), (2179, 1000), (2181, 300), (2186, 1000), (2188, 300), (2199, 1000), (2201, 300), (2221, 1500), (2226, 300), (2230, 300), (2231, 0)],
            loc_fn=lambda f: LBC8.get(f, LBC8[2230])[1], radius=.4)

# ================================================================= E09 · C09 f2244 / f2261: blade clashes – white star, streak, gold spark shower
c9 = cam('C09')
def clash_point(f):
    s.frame_set(f); t = bvh_of(TBL); vs = mesh_world(LSW)
    best = None
    for p in vs[::3]:
        r = t.find_nearest(p)
        if r[0] is not None and (best is None or r[3] < best[1]): best = (r[0].lerp(p, .5), r[3])
    return best
cp = {}
for fc in (2244, 2261):
    p, dist = clash_point(fc); cp[fc] = p; LOG['clash_%d' % fc] = [[round(x, 3) for x in p], round(dist, 4)]
    screen_rays('C09 clash %d' % fc, c9, list(range(fc - 1, fc + 6)), lambda f, p=p: p, lambda f, fc=fc: .045 if f == fc else .03,
                lambda f, fc=fc: {fc - 1: 2, fc: 9, fc + 1: 6, fc + 2: 4, fc + 3: 3, fc + 4: 2, fc + 5: 1}[f],
                rays=((0, 1.8, .012), (90, .8, .01), (60, .25, .005), (-60, .25, .005)), core=(1, .97, .9), edge=GOLD, disc_col=GOLD)
    spark_burst('C09 gold %d' % fc, c9, p, fc, 46, 4.5, 14, (1, .92, .6), (1, .55, .1), 7, gravity=6, seed=fc, spread=V((1, .6, .8)), bias=V((0, 0, .5)), width=.010)
    motes('C09 embers %d' % fc, [p + V((.3, .2, .4))], .6, 50, .012, GOLD, 10, (fc + 2, fc + 12), fc + 1, drift=V((.02, 0, .04)), f_anim=(fc + 2, fc + 12))
point_light('FX4 C09 light', (1, .85, .6), [(2242, 0), (2244, 1200), (2247, 300), (2250, 0), (2259, 0), (2261, 1200), (2264, 300), (2267, 0)],
            loc_fn=lambda f: cp[2244] if f < 2255 else cp[2261], radius=.3)

# ================================================================= E10 · C11 f2326–2402: shield glow, contact shock, slow-mo wind, launch debris + dust
c11 = cam('C11')
shm = mat_rim_shell('FX4 shield rim', col=(.6, .8, 1.0))
sg = glow_copy(DSH, 'FX4 shield rim', shm, .03); keyvis(sg, [(2326, 2402)])
keyval(matval(shm, 'I'), [(2326, 1.0), (2331, 2.0), (2332, 6.0), (2336, 3.0), (2392, 3.0), (2394, 6.0), (2398, 2.0), (2402, 0)])
def shield_c(f):
    s.frame_set(f); vs = mesh_world(DSH); return sum(vs, V()) / len(vs)
sc0, sc1 = shield_c(2332), shield_c(2394)
chg = V((sc1.x - sc0.x, sc1.y - sc0.y, 0)); chg = chg.normalized() if chg.length > 1e-3 else V((.76, .65, 0))
LOG['charge_dir'] = [round(x, 3) for x in chg]
make_ring('C11 contact ring', None, sc0 + chg * .3, chg, 2332, 2346, .4, 3.0, 2.6)
make_ring('C11 launch ring', None, sc1 + chg * .3, chg, 2394, 2400, .6, 3.5, 1.6)
screen_rays('C11 contact', c11, list(range(2331, 2337)), lambda f: sc0 + chg * .25, lambda f: .035,
            lambda f: {2331: 3, 2332: 10, 2333: 7, 2334: 4, 2335: 2, 2336: 1}[f], rays=((0, .7, .008), (90, .4, .006)), core=WHITE, edge=(.6, .8, 1), disc_col=(.6, .8, 1))
# slow-motion wind streaks flowing back past the contact along the charge axis
wm = mat_beam('FX4 C11 wind', core=(.95, .97, 1), edge=(.6, .7, .9), kcore=1.2, khalo=.7, pcore=4, endfade=.4, grain=.6, seed=111)
side = chg.cross(V((0, 0, 1))).normalized(); r = random.Random(2332); sc_mid = shield_c(2360)
for k in range(14):
    o = unit_ribbon('FX4 C11 wind %d' % k, wm); off = side * r.uniform(-1.6, 1.6) + V((0, 0, r.uniform(.4, 2.8))); L = r.uniform(.8, 2.0); ph = r.uniform(0, 1)
    for f in range(2334, 2393):
        cf = cam_frame(f, c11); t = ((f - 2334) * .012 + ph) % 1.0
        c = sc_mid + off + chg * (1.5 - 4.0 * t)
        place_ribbon(o, c - chg * L / 2, c + chg * L / 2, .02, cf, f)
    keyvis(o, [(2334, 2392)])
keyval(matval(wm, 'I'), [(2333, 0), (2338, .9), (2390, .9), (2393, 0)])
# launch debris (dark rock chunks) + dust bank at Thanos's feet
def rocks(tag, cam_o, origin, f0, n, speed, life, seed, up=.8, dirb=V((0, 0, 0))):
    rm_ = bpy.data.materials.new('FX4 %s rock' % tag); rm_.use_nodes = True
    bsdf = rm_.node_tree.nodes.get('Principled BSDF'); bsdf.inputs['Base Color'].default_value = (.08, .07, .065, 1); bsdf.inputs['Roughness'].default_value = .9
    r = random.Random(seed)
    for k in range(n):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(.03, .11))
        for v in bm.verts: v.co *= r.uniform(.7, 1.3)
        me = bpy.data.meshes.new('FX4 %s rock %d' % (tag, k)); bm.to_mesh(me); bm.free(); me.materials.append(rm_)
        o = bpy.data.objects.new(me.name, me); link(o); o.rotation_mode = 'XYZ'
        d = (V((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(.2, 1) * up)) + dirb).normalized(); sp = speed * r.uniform(.5, 1.2)
        for i in range(life + 1):
            t = i / 30; p = V(origin) + d * sp * t + V((0, 0, -4.9 * t * t)); p.z = max(p.z, .03)
            o.location = p; o.rotation_euler = (i * .3 * k % 3, i * .2, i * .25); o.keyframe_insert('location', frame=f0 + i); o.keyframe_insert('rotation_euler', frame=f0 + i)
        keyvis(o, [(f0, f0 + life)])
s.frame_set(2394); tfeet = V(O['TITAN_ROOT'].matrix_world.translation); tfeet.z = 0
rocks('C11 launch', c11, tfeet + V((0, 0, .1)), 2394, 26, 5.0, 9, 2394, dirb=chg * .8)
dust_cards('C11 launch', c11, [tfeet, tfeet + chg * 1.2, tfeet - chg * .8], 2394, 2402, .8, 2.6, col=(.36, .34, .32), em=.55, n_per=3, seed=21, opacity=.85)
dust_cards('C11 run', c11, [shield_c(2332) * V((1, 1, 0)) - chg * 1.0], 2330, 2392, .6, 2.0, col=(.36, .34, .32), em=.5, n_per=3, seed=22, opacity=.45, rise=.4)

# ================================================================= E11 · C12 f2403–2447: Thanos tumble – dust puffs where the body hits the ground
c12 = cam('C12')
hits, last = [], -99
for f in range(2405, 2447):
    s.frame_set(f); vs = mesh_world(TBODY)[::5]; zmin = min(p.z for p in vs)
    if zmin < .12 and f - last > 5:
        low = [p for p in vs if p.z < zmin + .25]; c = sum(low, V()) / len(low); c.z = 0; hits.append((f, c)); last = f
LOG['tumble_ground_hits'] = [(f, [round(x, 2) for x in c]) for f, c in hits]
for k, (f, c) in enumerate(hits[:5]):
    dust_cards('C12 hit %d' % k, c12, [c, c + V((.8, .3, 0)), c + V((-.6, -.4, 0))], f, min(f + 18, 2447), .7, 2.8, col=(.30, .28, .27), em=.45, n_per=2, seed=40 + k, opacity=.8)
    rocks('C12 hit %d' % k, c12, c + V((0, 0, .1)), f, 10, 3.0, 8, 400 + k)

# ================================================================= E12 · C14 f2462–2491: greatsword charges – red star + blue edge glow
c14 = cam('C14')
def visible_blade_point(f, target_uv):
    from bpy_extras.object_utils import world_to_camera_view as w2c
    s.frame_set(f); base, tip = l_blade(f); best = None
    for i in range(21):
        p = base.lerp(tip, i / 20); c = w2c(s, c14, p); u, v = c.x, 1 - c.y
        sc = (u - target_uv[0]) ** 2 + (v - target_uv[1]) ** 2 + (5 if not (0 < u < 1 and 0 < v < 1) else 0)
        if best is None or sc < best[0]: best = (sc, p)
    return best[1]
redp = {f: visible_blade_point(f, (.07, .30)) for f in range(2462, 2492)}
screen_rays('C14 red star', c14, list(range(2462, 2492)), lambda f: redp[f], lambda f: .03 + .01 * clamp01((f - 2462) / 10),
            lambda f: 2 + 8 * clamp01((f - 2462) / 8) + 1.5 * math.sin(f * .9), rays=((0, .55, .008), (90, .45, .007), (45, .12, .004), (-45, .12, .004)),
            core=(1, .85, .85), edge=srgb(255, 40, 70), disc_col=srgb(255, 40, 90))

# ================================================================= compositor: dispersion, purple tint (luma-masked), flash add, streak glints
nt = s.node_tree; comp = next(n for n in nt.nodes if n.bl_idname == 'CompositorNodeComposite')
src = comp.inputs['Image'].links[0].from_socket
def cnode(t, name, x, y):
    n = nt.nodes.new(t); n.name = n.label = name; n.location = (x, y); return n
ld = cnode('CompositorNodeLensdist', 'FX4 dispersion', 300, 300); nt.links.new(src, ld.inputs['Image'])
disp = [(1883, 0)]
for f0 in (1929, 2172, 2179, 2186, 2199):
    disp += [(f0 - 1, 0), (f0, .03), (f0 + 3, 0)]
disp += [(2158, 0), (2160, .012), (2230, .012), (2231, 0), (2243, 0), (2244, .05), (2248, .01), (2252, 0), (2260, 0), (2261, .05), (2265, .01), (2268, 0),
         (2219, .012), (2221, .04), (2225, .012)]
keyval(ld.inputs['Dispersion'], sorted(disp))
bw = cnode('CompositorNodeRGBToBW', 'FX4 tint luma', 450, 600); nt.links.new(ld.outputs[0], bw.inputs[0])
mr = cnode('CompositorNodeMapRange', 'FX4 tint mask', 520, 600); nt.links.new(bw.outputs[0], mr.inputs[0])
mr.inputs[1].default_value = .15; mr.inputs[2].default_value = .9; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = .25; mr.use_clamp = True
mk = cnode('CompositorNodeMath', 'FX4 tint fac', 560, 600); mk.operation = 'MULTIPLY'; nt.links.new(mr.outputs[0], mk.inputs[0])
keyval(mk.inputs[1], [(1883, 0), (1928, 0), (1929, .75), (2003, .75), (2004, .85), (2040, .85), (2041, 0), (2042, .7), (2125, .5), (2126, 0)])
tn = cnode('CompositorNodeMixRGB', 'FX4 purple tint', 600, 450); tn.blend_type = 'COLOR'; tn.inputs[2].default_value = (*srgb(150, 60, 255), 1)
nt.links.new(ld.outputs[0], tn.inputs[1]); nt.links.new(mk.outputs[0], tn.inputs['Fac'])
fl = cnode('CompositorNodeMixRGB', 'FX4 flash', 750, 450); fl.blend_type = 'ADD'; fl.inputs[2].default_value = (1, .97, .93, 1)
nt.links.new(tn.outputs[0], fl.inputs[1])
keyval(fl.inputs['Fac'], [(1883, 0), (1928, 0), (1929, .08), (1931, 0), (2220, 0), (2222, .08), (2225, 0), (2243, 0), (2244, .1), (2246, 0), (2260, 0), (2261, .1), (2263, 0),
                          (2331, 0), (2332, .05), (2334, 0), (2393, 0), (2394, .05), (2396, 0)])
stk = cnode('CompositorNodeGlare', 'FX4 streak glints', 900, 0); stk.glare_type = 'STREAKS'; stk.inputs['Threshold'].default_value = 4.0
try: stk.inputs['Streaks'].default_value = 2; stk.inputs['Streaks Angle'].default_value = 0; stk.inputs['Fade'].default_value = .93
except Exception: pass
nt.links.new(fl.outputs[0], stk.inputs['Image'])
ad = cnode('CompositorNodeMixRGB', 'FX4 streak add', 1050, 450); ad.blend_type = 'ADD'
nt.links.new(fl.outputs[0], ad.inputs[1]); nt.links.new(stk.outputs['Glare'], ad.inputs[2])
keyval(ad.inputs['Fac'], [(1883, 0), (1928, 0), (1929, .25), (2003, .2), (2040, .15), (2041, 0), (2137, 0), (2140, .25), (2146, 0), (2220, 0), (2222, .3), (2226, 0),
                          (2243, 0), (2244, .35), (2248, 0), (2260, 0), (2261, .35), (2265, 0), (2461, 0), (2470, .2), (2491, .2)])
for l in list(comp.inputs['Image'].links): nt.links.remove(l)
nt.links.new(ad.outputs[0], comp.inputs['Image'])
for n in [n for n in nt.nodes if n.bl_idname == 'CompositorNodeViewer']:
    for l in list(n.inputs[0].links): nt.links.remove(l)
    nt.links.new(ad.outputs[0], n.inputs[0])
set_interp(nt, 'LINEAR')
for m in bpy.data.materials:
    if m.name.startswith('FX4') and m.node_tree and m.node_tree.animation_data and m.node_tree.animation_data.action:
        for fc in m.node_tree.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'

s.frame_set(F0)
LOG['objects'] = len(COL.all_objects)
print('FX4_LOG', json.dumps(LOG, ensure_ascii=False))
if OUT:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=False)
print('FX4_DONE')
