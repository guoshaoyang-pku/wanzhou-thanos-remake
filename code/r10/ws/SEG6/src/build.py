"""SEG6 blocking (4K f2980-f3381). Blender -b --factory-startup --python build.py -- out.blend
Father: Library Link + override of SEG6/assets/father.blend (derived from TITAN_rigged.blend).
Heroes: append official PMX rigs (shape keys need local mesh data) - sunbringer x3, Robin base;
placeholders: 'KAFKA' = Robin skin outfit, 'PINK' (winged pink-haired girl) = Robin base x0.85."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q, Matrix as M
W = Path(__file__).resolve().parents[1]; P = Path.home() / 'Desktop/workdir/video-replica-BV1cQCMzXET6'
out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene; D = bpy.data; R = math.radians; Z = V((0, 0, 1))
F0, F1 = 2980, 3381
CHAIN = {}
CUTS = [(2980, 'S1'), (3030, 'S2'), (3090, 'S3'), (3123, 'S4'), (3244, 'S5')]
def U(): bpy.context.view_layer.update()
def key(o, f, *ps):
    for p in ps: o.keyframe_insert(data_path=p, frame=f)
def smooth(u): return u * u * (3 - 2 * u)
def interp(n, pts):
    if n <= pts[0][0]: return pts[0][1]
    for (a, v), (b, w) in zip(pts, pts[1:]):
        if n <= b:
            u = smooth((n - a) / (b - a)) if b > a else 1
            if isinstance(v, (int, float)): return v + (w - v) * u
            return V(v).lerp(V(w), u)
    return pts[-1][1]
def mat(name, col, rough=.6, emit=None, strength=0, alpha=None):
    m = D.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = strength
    if alpha is not None: p.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    return m

# ---------- characters ----------
def append_collection(path, name):
    with D.libraries.load(str(path), link=False) as (a, b):
        assert name in a.collections, (name, list(a.collections)); b.collections = [name]
    c = b.collections[0]; s.collection.children.link(c); return c
class Hero:
    def __init__(s_, key_, path, coll, scale=1.0):
        c = append_collection(path, coll); s_.c = c; s_.k = key_
        s_.root = next(o for o in c.all_objects if o.type == 'EMPTY' and o.parent is None and o.name.startswith('SB_'))
        s_.arm = next(o for o in c.all_objects if o.type == 'ARMATURE')
        s_.mesh = next(o for o in c.all_objects if o.type == 'MESH' and o.data.shape_keys)
        s_.meshes = [o for o in c.all_objects if o.type == 'MESH' and not o.hide_render]
        s_.pb = s_.arm.pose.bones; s_.scale = scale
        s_.root.animation_data_clear(); s_.arm.animation_data_clear()
        s_.root.scale = (scale,) * 3
        for p in s_.pb: p.rotation_mode = 'QUATERNION'
    def w(s_, b, tail=False):
        p = s_.pb[b]; return s_.arm.matrix_world @ (p.tail if tail else p.head)
hero = {}
SB = P / 'assets/sunbringer'
hero['D'] = Hero('D', SB / 'dracaene/rig.blend', 'SUNBRINGER_DRACAENE')
hero['E'] = Hero('E', SB / 'eldreda/rig.blend', 'SUNBRINGER_ELDREDA')
hero['L'] = Hero('L', SB / 'lindverne/rig.blend', 'SUNBRINGER_LINDVERNE')
hero['R'] = Hero('R', W / 'assets/robin/rig_base.blend', 'CHAR_ROBIN')
hero['K'] = Hero('K', W / 'assets/robin/rig_skin.blend', 'CHAR_ROBIN', 1.0)      # Kafka placeholder
hero['P'] = Hero('P', W / 'assets/robin/rig_base.blend', 'CHAR_ROBIN', 0.85)     # pink winged girl placeholder
props = {}
for k, n in [('D', 'dracaene'), ('E', 'eldreda'), ('L', 'lindverne')]:
    c = append_collection(SB / n / 'prop.blend', 'SUNBRINGER_%s_PROP' % n.upper())
    r = next(o for o in c.all_objects if o.type == 'EMPTY' and o.parent is None); r.animation_data_clear()
    props[k] = (r, [o for o in c.all_objects if o.type == 'MESH' and not o.hide_render])

# ---------- father (link + override) ----------
FP = W / 'assets/father.blend'
with D.libraries.load(str(FP), link=True) as (a, b): b.collections = ['FATHER']
fl = b.collections[0]; s.collection.children.link(fl)
fo = fl.override_hierarchy_create(s, bpy.context.view_layer, do_fully_editable=True)
if fo.name not in s.collection.children: s.collection.children.link(fo)
if fl.name in s.collection.children: s.collection.children.unlink(fl)
froot = next(o for o in fo.all_objects if o.name.startswith('FATHER_ROOT'))
frig = next(o for o in fo.all_objects if o.type == 'ARMATURE')
for p in frig.pose.bones: p.rotation_mode = 'QUATERNION'
for side, ids in (('l', ('39_33', '36_34', '33_35')), ('r', ('67_61', '64_62', '61_63'))):
    pass
_fn = list(frig.pose.bones.keys())
def _find(pref): return next(n for n in _fn if n.startswith(pref))
for sd in ('l', 'r'):
    CHAIN[_find('upperarm_%s_' % sd)] = _find('lowerarm_%s_' % sd); CHAIN[_find('lowerarm_%s_' % sd)] = _find('hand_%s_' % sd)
    CHAIN[_find('thigh_%s_' % sd)] = _find('calf_%s_' % sd); CHAIN[_find('calf_%s_' % sd)] = _find('foot_%s_' % sd)
    CHAIN[_find('hand_%s_' % sd)] = _find('middle_01_%s_' % sd)
    for fg in ('index', 'middle', 'ring', 'pinky', 'thumb'):
        CHAIN[_find('%s_01_%s_' % (fg, sd))] = _find('%s_02_%s_' % (fg, sd)); CHAIN[_find('%s_02_%s_' % (fg, sd))] = _find('%s_03_%s_' % (fg, sd))
U()

# speed: meshes are not evaluated while posing (viewport-hidden); restored before save
HIDDEN = [o for o in s.objects if o.type == 'MESH' and not o.hide_viewport]
for o in HIDDEN: o.hide_viewport = True
import time; T0 = time.time()
def log(*a): print('[%.0fs]' % (time.time() - T0), *a, flush=True)
# ---------- pose helpers (world-space, rig-agnostic) ----------
# CHAIN (defined at top): glTF (father) bones have arbitrary tails: use the chain child's head as the segment end
def seg(pb):
    c = CHAIN.get(pb.name)
    if c: return pb.id_data.pose.bones[c].head - pb.head
    if pb.id_data.name.startswith('FATHER') and pb.parent and not pb.children: return pb.head - pb.parent.head
    return pb.tail - pb.head
def set_world_dir(arm, pb, d):
    """rotate pose bone so its segment (head->child head / tail) points along world dir d (minimal rotation)"""
    U(); d = (arm.matrix_world.to_3x3().inverted() @ V(d)).normalized()
    old = seg(pb).normalized()
    mm = (old.rotation_difference(d).to_matrix() @ pb.matrix.to_3x3()).to_4x4(); mm.translation = pb.head; pb.matrix = mm; U()
def rot_world(arm, pb, axis, deg):
    """rotate pose bone about a world axis through its head"""
    U(); a = (arm.matrix_world.to_3x3().inverted() @ V(axis)).normalized()
    m = pb.matrix.copy(); h = m.translation.copy(); r = Q(a, R(deg)).to_matrix().to_4x4()
    m = M.Translation(h) @ r @ M.Translation(-h) @ m; pb.matrix = m; U()
def palm_normal(arm, hand):
    # rest pose palms face world -Z for both rig families (T/A-pose, palms down)
    rest = arm.data.bones[hand.name].matrix_local.to_3x3(); cur = hand.matrix.to_3x3()
    mw = arm.matrix_world.to_3x3().normalized()
    n = mw @ (cur @ rest.inverted() @ (mw.inverted() @ V((0, 0, -1))))
    return n.normalized()
def curl(arm, chain, deg, hand):
    """curl a finger chain toward palm: each segment rotated about (dir x palmN)"""
    for pb in chain:
        U(); d = (arm.matrix_world.to_3x3() @ seg(pb)).normalized(); n = palm_normal(arm, hand)
        ax = d.cross(n)
        if ax.length < 1e-4: continue
        rot_world(arm, pb, ax, deg)
def reset(h):
    for p in h.pb: p.matrix_basis = M.Identity(4)
    U()
def keyall(h, f):
    key(h.root, f, 'location', 'rotation_quaternion')
    for p in h.pb:
        n = p.bone.name
        if n.startswith(('_dummy', '_shadow')) or not any(x in n for x in KEYB): continue
        key(p, f, 'location', 'rotation_quaternion')
KEYB = ('腕', 'ひじ', '手首', '指', '頭', '首', 'ＩＫ', 'センター', '上半身', 'ひざ')
def place(h, loc, yaw):
    h.root.location = loc; h.root.rotation_mode = 'QUATERNION'; h.root.rotation_quaternion = Q(Z, R(yaw)); U()
def fwd(h): return h.root.rotation_quaternion @ V((0, -1, 0))
def rgt(h): return h.root.rotation_quaternion @ V((-1, 0, 0))   # character's right (faces -Y => right is -X)
FING = ['親指', '人指', '中指', '薬指', '小指']
def fist(h, side, amt=1.0, keep=()):
    S = '右' if side == 'R' else '左'; hand = h.pb[S + '手首']
    for fn in FING:
        if fn in keep: continue
        ch = [h.pb[S + fn + n] for n in (['１', '２'] if fn == '親指' else ['１', '２', '３']) if (S + fn + n) in h.pb]
        curl(h.arm, ch, (35 if fn == '親指' else 75) * amt, hand)
def hero_pose(h, mode, t=0.0, f=None):
    """modes: rest (arms relaxed down), talk_raise (D S1), grip_low (hold weapon low R), walk(t=phase)"""
    reset(h); fw = fwd(h); rt = rgt(h); dn = V((0, 0, -1))
    def arm(side, up, fo):
        S = '右' if side == 'R' else '左'
        set_world_dir(h.arm, h.pb[S + '腕'], up); set_world_dir(h.arm, h.pb[S + 'ひじ'], fo)
    sw = math.sin(t * 2 * math.pi) if mode == 'walk' else 0
    if mode in ('rest', 'walk', 'grip_low', 'shield'):
        arm('L', dn * 1 - rt * .16 + fw * (.10 - .25 * sw), dn * .95 - rt * .08 + fw * (.30 - .3 * sw))
        if mode == 'grip_low':
            arm('R', dn + rt * .30 + fw * .18, dn * .55 + rt * .25 + fw * .75)
        elif mode == 'shield':
            arm('R', dn * .8 + rt * .55, dn * .3 + rt * .35 + fw * .7)
        else:
            arm('R', dn * 1 + rt * .16 + fw * (.10 + .25 * sw), dn * .95 + rt * .08 + fw * (.30 + .3 * sw))
        fist(h, 'L', .45); fist(h, 'R', 1.0 if mode in ('grip_low', 'shield') else .45)
    elif mode == 'talk_raise':
        arm('L', dn * 1 - rt * .16 + fw * .1, dn * .95 - rt * .05 + fw * .35)
        arm('R', dn * .35 + rt * .9 + fw * .25, Z * .95 - rt * .25 + fw * .25)
        fist(h, 'L', .45); fist(h, 'R', .25)
    elif mode == 'spear_spin':  # S3: right arm swings spear behind head; t 0..1
        ang = R(-40 + 160 * t)
        upd = (fw * math.cos(ang) + rt * math.sin(ang)) * .55 + Z * .45 + rt * .45
        arm('R', upd, upd + Z * .4)
        arm('L', dn - rt * .16 + fw * .1, dn * .9 + fw * .4)
        fist(h, 'R', 1.0); fist(h, 'L', .45)
    if mode == 'walk':  # torso counter-rotation
        h.pb['上半身'].rotation_quaternion = Q((0, 1, 0), R(4 * sw)) if False else h.pb['上半身'].rotation_quaternion
    U()
def head_turn(h, yaw=0, pitch=0):
    if yaw: rot_world(h.arm, h.pb['頭'], Z, yaw)
    if pitch: rot_world(h.arm, h.pb['頭'], rgt(h), pitch)
def face(h, f, a=0, blink=0, extra=()):
    kb = h.mesh.data.shape_keys.key_blocks
    for n, v in [('あ', a), ('まばたき', blink), *extra]:
        if n in kb: kb[n].value = v; key(kb[n], f, 'value')
def feet_world(h, side, target):
    """pin MMD foot IK bone at a world target (location only)"""
    S = '右' if side == 'R' else '左'; pb = h.pb[S + '足ＩＫ']; U()
    m = pb.matrix.copy(); m.translation = h.arm.matrix_world.inverted() @ V(target); pb.matrix = m; U()

# ---------- weapons: Child-Of on hand bone, grip point placed in palm ----------
GRIP = {  # prop-local grip point and axis pointing toward the blade (slice probe, see REPORT)
    'E': (V((0.825, 0, 0.12)), V((0, 0, 1))),     # spear: vertical shaft x=.825, z 0..2.47, tip at +z
    'L': (V((-0.12, 0, 0)), V((-1, 0, 0))),       # sword: grip x -.25..-.04, blade toward -x
    'D': (V((0.45, -0.12, -0.63)), V((1, 0, 0))),  # shield: held near the +x rim behind the convex back (clover face = +y)
}
# Eldreda prop also carries a flat 3.2 m x 0.6 m sheet (x<.7, z>1.75) not seen in the source: removed
import bmesh
for o in props['E'][1]:
    bm = bmesh.new(); bm.from_mesh(o.data)
    dl = [v for v in bm.verts if v.co.x < .70 and v.co.z > 1.75]
    bmesh.ops.delete(bm, geom=dl, context='VERTS'); bm.to_mesh(o.data); bm.free()
def palm(h, side):
    S = '右' if side == 'R' else '左'; hand = h.pb[S + '手首']
    c = (h.w(S + '中指１') + h.w(S + '人指１') + h.w(S + '小指１') + h.w(S + '手首') * 1.0) / 4
    lat = (h.w(S + '小指１') - h.w(S + '人指１')).normalized()
    n = palm_normal(h.arm, hand)
    return c + n * .022 * h.scale, lat, n, (h.w(S + '中指１') - h.w(S + '手首')).normalized()
def grip_prop(k, side, f, shaft_world_dir=None, flip=False, normal=None):
    """position prop so grip point sits in palm and shaft runs through fist (palm lateral axis),
    optionally twisted so blade points along shaft_world_dir; then Child-Of hand bone (inverse set)."""
    h = hero[k]; r, ms = props[k]; gp, ax = GRIP[k]
    c, lat, n, fd = palm(h, side)
    a = lat if shaft_world_dir is None else V(shaft_world_dir).normalized()
    if flip: a = -a
    # build orthonormal frames: prop (ax, y) -> world (a, n')
    y0 = V((0, 1, 0)) if abs(ax.y) < .9 else V((1, 0, 0)); y0 = (y0 - y0.project(ax)).normalized()
    nn = V(normal) if normal is not None else n
    nn = (nn - nn.project(a)).normalized()
    Pm = M((ax, y0, ax.cross(y0))).transposed(); Wm = M((a, nn, a.cross(nn))).transposed()
    rot = Wm @ Pm.inverted()
    loc = c - rot @ (gp * 1.0)
    S = '右' if side == 'R' else '左'
    con = r.constraints.get('grip') or r.constraints.new('CHILD_OF'); con.name = 'grip'
    con.target = h.arm; con.subtarget = S + '手首'; con.set_inverse_pending = False
    U(); hm = h.arm.matrix_world @ h.pb[S + '手首'].matrix
    world = M.Translation(loc) @ rot.to_4x4()
    con.inverse_matrix = M.Identity(4)
    r.rotation_mode = 'QUATERNION'
    r.matrix_basis = hm.inverted() @ world   # local to hand (Child-Of with identity inverse)
    key(r, f, 'location', 'rotation_quaternion', 'scale')
def stow(k, f):  # weapon away (hero off stage): keep following hand far away
    pass

# ---------- stage ----------
s.world = D.worlds.new('SEG6 neutral'); s.world.use_nodes = True
bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (.42, .45, .52, 1); bg.inputs[1].default_value = .7
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.object; g.name = 'ground'
g.data.materials.append(mat('ground neutral', (.16, .15, .14), .9))
def light(n, typ, loc, rot, E, col, size=1):
    d = D.lights.new(n, typ); d.energy = E; d.color = col
    if typ == 'SUN': d.angle = R(3)
    else: d.size = size
    o = D.objects.new(n, d); s.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; return o
light('warm backlight', 'SUN', (0, 30, 20), (R(-60), 0, R(180)), 3.5, (1, .9, .78))
light('cool fill', 'SUN', (0, -30, 10), (R(70), 0, R(15)), 1.2, (.8, .87, 1))
light('father purple rim', 'AREA', (60, 6, 6), (R(-60), 0, R(180)), 2500, (.7, .4, 1), 6)
light('father key', 'AREA', (56, -6, 5), (R(55), 0, R(-25)), 1500, (.95, .9, 1), 6)
# throne (simple) and father placement at x=60
FX = V((60, 0, 0))
cloth = mat('throne dark', (.03, .025, .035), .7)
def box(n, loc, sc, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = n; o.scale = sc; o.data.materials.append(m); return o
box('throne seat', FX + V((0, .25, .55)), (2.3, 1.4, 1.1), cloth)
box('throne back', FX + V((0, 1.05, 2.0)), (2.4, .3, 4.0), cloth)
for sx in (-1, 1): box('throne arm', FX + V((sx * 1.35, 0, 1.25)), (.45, 1.6, .25), cloth)

# ---------- FX: purple fog cards, flash cards, teleports ----------
def fog_mat(name, col, dens, scale, emit):
    m = D.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = emit
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.name = 'drift'
    L(tc.outputs['Object'], mp.inputs['Vector'])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6; nz.inputs['Distortion'].default_value = 1.5
    L(mp.outputs[0], nz.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = .42; cr.inputs['From Max'].default_value = .8
    cr.inputs['To Max'].default_value = dens; L(nz.outputs['Fac'], cr.inputs['Value'])
    # radial falloff so card edges vanish
    gr = N.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; L(tc.outputs['Object'], gr.inputs['Vector'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L(cr.outputs[0], mul.inputs[0]); L(gr.outputs['Fac'], mul.inputs[1])
    fade = N.new('ShaderNodeMath'); fade.operation = 'MULTIPLY'; fade.name = 'fade'; fade.inputs[1].default_value = 1
    L(mul.outputs[0], fade.inputs[0])
    L(fade.outputs[0], mix.inputs['Fac']); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], o.inputs['Surface'])
    m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = True
    return m
def card(n, loc, size, rot, m, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc); o = bpy.context.object; o.name = n
    o.scale = (size[0] / 2 * 2, size[1] / 2 * 2, 1); o.rotation_euler = rot; o.data.materials.append(m)
    o.visible_shadow = False
    if parent: o.parent = parent
    return o
fogs = []
for i, (dx, dy, dz, sx, sz, col) in enumerate([(-2.2, -.4, 2.0, 3, 3.5, (.55, .25, 1)), (2.2, -.6, 2.1, 3, 3.5, (.6, .3, 1)),
                                                   (0, 1.4, 3.6, 6, 3, (.7, .45, 1)), (-2.6, -1.2, .9, 3, 2.4, (.5, .2, .95)),
                                                   (2.7, -1.1, 1.0, 3, 2.4, (.55, .25, 1)), (0, .9, 1.6, 7, 4, (.45, .2, .9))]):
    m = fog_mat('purple fog %d' % i, col, .45, 1.3 + .2 * i, 2.0)
    # ensure local object coords span ~ -1..1: unit plane scaled
    o = card('purple fog %d' % i, FX + V((dx, dy, dz)), (sx, sz), (R(90), 0, R(8 * i - 20)), m); fogs.append((o, m))
# eye flame wisps (emissive ribbons) bone-parented to father head
eyefl = fog_mat('eye flame', (.75, .45, 1), 1.0, 3.5, 25)
wisps = []
for side, bn, sx in ():   # eye flame cards dropped in r2 (read as opaque slabs); glow comes from eye shells + glare
    U(); pe = frig.matrix_world @ frig.pose.bones[bn].head
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = 'eye flame ' + side
    o.data.materials.append(eyefl); o.visible_shadow = False
    o.parent = frig; o.parent_type = 'BONE'; o.parent_bone = 'head_96_90'
    o.matrix_world = M.Translation(pe + V((sx * .19, -.03, .03))) @ M.Rotation(R(90), 4, 'X') @ M.Diagonal((.42, .16, 1, 1))
    wisps.append(o)
# full-frame flash cards (one per camera, white emissive, animated strength via shared material alpha)
flash_m = D.materials.new('flash white'); flash_m.use_nodes = True; nt = flash_m.node_tree; N = nt.nodes
for n in list(N): N.remove(n)
fo_ = N.new('ShaderNodeOutputMaterial'); fmix = N.new('ShaderNodeMixShader'); fmix.name = 'flashmix'
ftr = N.new('ShaderNodeBsdfTransparent'); fem = N.new('ShaderNodeEmission'); fem.inputs['Strength'].default_value = 1.0
fem.inputs['Color'].default_value = (1, 1, 1, 1)
nt.links.new(ftr.outputs[0], fmix.inputs[1]); nt.links.new(fem.outputs[0], fmix.inputs[2]); nt.links.new(fmix.outputs[0], fo_.inputs['Surface'])
flash_m.surface_render_method = 'BLENDED'
def flash_key(f, v):
    fmix.inputs['Fac'].default_value = v; fmix.inputs['Fac'].keyframe_insert('default_value', frame=f)
# flash timeline (white overlay opacity) measured from reference luma
for f, v in [(F0, 0), (3027, 0), (3028, .25), (3029, .65), (3030, .95), (3031, .9), (3032, .55), (3034, .05), (3035, 0),
             (3122, 0), (3123, .35), (3124, .3), (3125, .12), (3127, 0),
             (3342, 0), (3343, .30), (3350, .34), (3356, .40), (3363, .62), (3370, .85), (3376, .97), (3381, 1.0)]:
    flash_key(f, v)
# snap starburst (emissive) at father's right hand
starm = D.materials.new('snap star'); starm.use_nodes = True; snt = starm.node_tree; sN = snt.nodes
for n in list(sN): sN.remove(n)
so = sN.new('ShaderNodeOutputMaterial'); smix = sN.new('ShaderNodeMixShader'); smix.name = 'starmix'
st_ = sN.new('ShaderNodeBsdfTransparent'); se = sN.new('ShaderNodeEmission'); se.inputs['Color'].default_value = (1, .95, 1, 1); se.inputs['Strength'].default_value = 40
tc = sN.new('ShaderNodeTexCoord'); grd = sN.new('ShaderNodeTexGradient'); grd.gradient_type = 'SPHERICAL'
vs2 = sN.new('ShaderNodeVectorMath'); vs2.operation = 'SCALE'; vs2.inputs['Scale'].default_value = 2.2
snt.links.new(tc.outputs['Object'], vs2.inputs[0]); snt.links.new(vs2.outputs[0], grd.inputs['Vector'])
pw = sN.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3; snt.links.new(grd.outputs['Fac'], pw.inputs[0])
sm_ = sN.new('ShaderNodeMath'); sm_.operation = 'MULTIPLY'; sm_.name = 'starfade'; sm_.inputs[1].default_value = 0
snt.links.new(pw.outputs[0], sm_.inputs[0])
snt.links.new(sm_.outputs[0], smix.inputs['Fac']); snt.links.new(st_.outputs[0], smix.inputs[1]); snt.links.new(se.outputs[0], smix.inputs[2]); snt.links.new(smix.outputs[0], so.inputs['Surface'])
starm.surface_render_method = 'BLENDED'
bpy.ops.mesh.primitive_plane_add(size=1); star = bpy.context.object; star.name = 'snap star'; star.data.materials.append(starm); star.visible_shadow = False
for f, v in [(F0, 0), (3341, 0), (3343, 1.0), (3360, 1.0), (3381, 1.0)]:
    sm_.inputs[1].default_value = v; sm_.inputs[1].keyframe_insert('default_value', frame=f)
# teleport flashes (glowing capsules)
def teleport(n, col, loc, f_in, f_peak, f_out, height):
    m = mat('teleport ' + n, col, .5, col, 0)
    pr = m.node_tree.nodes['Principled BSDF']; m.surface_render_method = 'BLENDED'
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.35, depth=height, location=V(loc) + V((0, 0, height / 2)))
    o = bpy.context.object; o.name = 'teleport ' + n; o.data.materials.append(m); o.visible_shadow = False
    for f, a, e in [(F0, 0, 0), (f_in, 0, 0), (f_peak, .75, 18), (f_out, 0, 0)]:
        pr.inputs['Alpha'].default_value = a; pr.inputs['Emission Strength'].default_value = e
        pr.inputs['Alpha'].keyframe_insert('default_value', frame=f); pr.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    return o

# ---------- cameras ----------
cams = []
def cam(n, f, lens):
    d = D.cameras.new(n); d.lens = lens; d.sensor_width = 36; d.clip_start = .02; d.clip_end = 300
    c = D.objects.new(n, d); s.collection.objects.link(c); c.rotation_mode = 'QUATERNION'
    mk = s.timeline_markers.new(n, frame=f); mk.camera = c; cams.append(c)
    fc = card(n + ' flash', (0, 0, 0), (1, 1), (0, 0, 0), flash_m, c); fc.location = (0, 0, -.05); fc.scale = (.2, .2, 1); fc.rotation_euler = (0, 0, 0)
    return c
def camkey(c, f, loc, look, lens=None, roll=0, sx=0, sy=0):
    c.location = loc; c.rotation_quaternion = (V(look) - V(loc)).to_track_quat('-Z', 'Y') @ Q((0, 0, 1), R(roll))
    key(c, f, 'location', 'rotation_quaternion')
    if lens: c.data.lens = lens; c.data.keyframe_insert('lens', frame=f)
    c.data.shift_x = sx; c.data.shift_y = sy; c.data.keyframe_insert('shift_x', frame=f); c.data.keyframe_insert('shift_y', frame=f)

AWAY = V((0, 200, 0))
def park(k, f):
    h = hero[k]; place(h, AWAY + V((len(k) * 3 + ord(k) % 7 * 3, 0, 0)), 0); hero_pose(h, 'rest'); keyall(h, f)

# ===== S1 2980-3029 Dracaene close-up, right arm raised, talking =====
for k in hero: park(k, F0)
h = hero['D']
for f in range(2980, 3030, 3):
    s.frame_set(f); place(h, V((0, 0, 0)), 0); hero_pose(h, 'talk_raise')
    head_turn(h, yaw=interp(f, [(2980, -4), (3005, 2), (3026, 0), (3029, 18)]), pitch=interp(f, [(2980, 2), (3029, -2)]))
    keyall(h, f)
for f in range(2980, 3030):
    talk = (2991 <= f <= 3024)
    a = (.15 + .35 * abs(math.sin((f - 2991) * .55))) if talk else 0
    face(h, f, a=a, blink=1.0 if f in (3010, 3011) else (.5 if f in (3009, 3012) else 0))
c1 = cam('S1 2980 Dracaene CU', 2980, 50)
s.frame_set(2980); hd = h.w('頭')
camkey(c1, 2980, hd + V((.0, -1.36, -.02)), hd + V((.0, 0, -.10)), 50, sx=.07, sy=-.06)
camkey(c1, 3027, hd + V((-.02, -1.32, -.02)), hd + V((.0, 0, -.10)), 50, sx=.07, sy=-.06)
camkey(c1, 3029, hd + V((-.40, -1.32, -.02)), hd + V((.25, 0, -.10)), 50, sx=.07, sy=-.06)   # whip start
s.frame_set(3030); park('D', 3030)

# ===== father poses (S2 & S5) =====
fpb = frig.pose.bones
def fb(n): return fpb[n]
def fw_(n, tail=False): U(); p = fpb[n]; return frig.matrix_world @ (p.tail if tail else p.head)
def father_pose(mode, t=0, talk=0, f=None):
    for p in fpb: p.matrix_basis = M.Identity(4)
    froot.location = FX + V((0, 0, -0.92)); froot.rotation_mode = 'XYZ'; froot.rotation_euler = (0, 0, 0); U()
    fwd_ = V((0, -1, 0)); dn = V((0, 0, -1))
    # seated legs
    for side, sx in (('l', 1), ('r', -1)):
        th = [n for n in fpb.keys() if n.startswith('thigh_%s_' % side) and 'twist' not in n][0]
        ca = [n for n in fpb.keys() if n.startswith('calf_%s_' % side) and 'twist' not in n][0]
        set_world_dir(frig, fb(th), fwd_ * .95 + V((sx * .22, 0, 0)) + dn * .08)
        set_world_dir(frig, fb(ca), dn * .95 + fwd_ * .15)
    # torso lean forward, head level
    for n, a in (('spine_02_102_28', 6), ('spine_03_101_29', 6), ('spine_04_100_30', 4)):
        rot_world(frig, fb(n), V((1, 0, 0)), a)
    rot_world(frig, fb('head_96_90'), V((1, 0, 0)), -8)
    # arms: wide, resting on armrests
    for side, sx in (('l', 1), ('r', -1)):
        ua = 'upperarm_%s_%s' % (side, '39_33' if side == 'l' else '67_61'); la = 'lowerarm_%s_%s' % (side, '36_34' if side == 'l' else '64_62')
        set_world_dir(frig, fb(ua), V((sx * .75, -.25, -.62)))
        set_world_dir(frig, fb(la), V((sx * .25, -.95, -.05)))
    if mode == 'fold':   # S5 start: right hand resting on left forearm
        set_world_dir(frig, fb('upperarm_r_67_61'), V((-.35, -.45, -.82)))
        set_world_dir(frig, fb('lowerarm_r_64_62'), V((.85, -.45, -.05)))
    if mode == 'raise':  # t 0..1 : right hand rises to face level, palm toward camera, ready to snap
        u = smooth(min(1, t))
        ua = V((-.35, -.45, -.82)).lerp(V((-.32, -.94, .08)), u); fa = V((.85, -.45, -.05)).lerp(V((.12, -.5, .86)), u)
        set_world_dir(frig, fb('upperarm_r_67_61'), ua); set_world_dir(frig, fb('lowerarm_r_64_62'), fa)
    # jaw talk
    if talk: rot_world(frig, fb('C_jaw_86_104'), V((1, 0, 0)), 7 * talk)
    U()
def snap_hand(stage):
    """stage 0: relaxed; 1: set (thumb pressed to middle tip, ring/pinky curled); 2: snapped (middle hits palm)"""
    hand = fb('hand_r_61_63')
    def ch(fn): return [fb(n) for n in fpb.keys() if n.startswith(fn + '_0') and n.split('_')[2] == 'r'] if False else [fb(n) for n in sorted(fpb.keys()) if (n.startswith(fn + '_01_r') or n.startswith(fn + '_02_r') or n.startswith(fn + '_03_r'))]
    thumb = ch('thumb'); idx = ch('index'); mid = ch('middle'); ring = ch('ring'); pky = ch('pinky')
    if stage == 0:
        for c_, a in ((idx, 12), (mid, 15), (ring, 20), (pky, 25), (thumb, 8)): curl(frig, c_, a, hand)
    elif stage == 1:
        curl(frig, ring, 80, hand); curl(frig, pky, 85, hand); curl(frig, idx, 30, hand); curl(frig, mid, 32, hand); curl(frig, thumb, 28, hand)
    else:
        curl(frig, ring, 85, hand); curl(frig, pky, 88, hand); curl(frig, idx, 40, hand); curl(frig, mid, 88, hand); curl(frig, thumb, -5, hand)
    U()
def father_key(f):
    key(froot, f, 'location', 'rotation_euler')
    for p in fpb: key(p, f, 'rotation_quaternion', 'location')
fhome = froot.location.copy()
# park father while not on screen: place far
def father_park(f):
    for p in fpb: p.matrix_basis = M.Identity(4)
    froot.location = V((0, -400, 0)); U(); father_key(f)
father_park(F0)
log('stage', '# ===== S2')
# ===== S2 3030-3089 father talks; camera pulls back =====
for f in range(3030, 3090, 2):
    talk = (.5 + .5 * math.sin((f - 3036) * .5)) if 3036 <= f <= 3082 else 0
    father_pose('wide', talk=talk); snap_hand(0); father_key(f)
c2 = cam('S2 3030 father MCU', 3030, 40)
s.frame_set(3036); e = (fw_('R_eye_89_110') + fw_('L_eye_92_113')) / 2
camkey(c2, 3030, e + V((0, -1.75, -.25)), e + V((0, 0, -.45)), 40, sy=.06)
camkey(c2, 3036, e + V((0, -1.95, -.25)), e + V((0, 0, -.45)), 40, sy=.06)
camkey(c2, 3052, e + V((.05, -3.05, -.3)), e + V((0, 0, -.6)), 40, sy=.12)
camkey(c2, 3089, e + V((.12, -3.20, -.3)), e + V((0, 0, -.6)), 40, sy=.12)
# fog sweeping across lens at 3043-3047 and 3082-3087: a near card moving laterally
sweep_m = fog_mat('fog sweep', (.6, .35, 1), .95, 1.1, 2.5)
sweep = card('fog sweep', (0, 0, 0), (1.6, 1.0), (0, 0, 0), sweep_m, c2); sweep.rotation_euler = (0, 0, 0)
for f, x in [(F0, -3), (3042, -1.6), (3045, 0), (3048, 1.6), (3080, -1.6), (3084, 0), (3088, 1.6), (3089, 3)]:
    sweep.location = (x, 0, -.6); key(sweep, f, 'location')
father_park(3090)

log('stage', '# ===== S3')
# ===== S3 3090-3122 Eldreda side CU, spear spin, orbiting camera =====
E = hero['E']
for f in range(3090, 3123, 2):
    s.frame_set(f); place(E, V((0, 0, 0)), 55)   # faces screen-right
    hero_pose(E, 'grip_low'); head_turn(E, yaw=interp(f, [(3090, 0), (3122, 25)]))
    keyall(E, f); grip_prop('E', 'R', f, shaft_world_dir=V((.12, -.88, -.25)), normal=V((0, 0, 1)))   # S4 hold rotated by her 55 deg yaw
for f in range(3090, 3123):
    face(E, f, a=0, blink=1.0 if f in (3108, 3109) else 0)
c3 = cam('S3 3090 Eldreda side CU', 3090, 55)
s.frame_set(3090); hd = E.w('頭')
camkey(c3, 3090, hd + V((.95, -1.25, .05)), hd + V((0, 0, -.08)), 55, sx=.08, sy=-.05)
camkey(c3, 3106, hd + V((.35, -1.5, .12)), hd + V((0, 0, -.08)), 55, sx=.05, sy=-.05)
camkey(c3, 3122, hd + V((-.30, -1.48, .15)), hd + V((0, 0, -.08)), 55, sx=.05, sy=-.05)

log('stage', '# ===== S4')
# ===== S4 3123-3243 group: arrivals then walk toward camera =====
POS = {'K': V((-2.17, 1.1, 0)), 'P': V((-1.45, 1.17, 0)), 'L': V((-.75, 1.15, 0)), 'E': V((0, 0, 0)), 'D': V((1.45, .58, 0)), 'R': V((1.96, 1.25, 0))}
ARRIVE = {'E': 3123, 'L': 3143, 'P': 3170, 'K': 3175, 'D': 3123, 'R': 3199}
WALK0, WALK1, SPEED = 3203, 3243, 0.75   # m/s toward camera (-Y)
STEP = 22  # frames per step
def walk_offset(f):
    return 0 if f < WALK0 else (f - WALK0) / 30 * SPEED
def stage_pose(k, f):
    h = hero[k]; base = POS[k].copy()
    if k == 'D':   # walks in from right foreground to her spot 3183-3199
        base = interp(f, [(3123, V((1.55, -.55, 0))), (3183, V((1.55, -.55, 0))), (3199, POS['D'])])
    if k == 'P':   # descends from above
        base = base + V((0, 0, interp(f, [(3163, 2.8), (3183, 0)])))
    off = walk_offset(f); loc = base - V((0, off, 0))
    place(h, loc, 0)
    moving = (f >= WALK0) or (k == 'D' and 3183 <= f <= 3199)
    phase = ((f - WALK0) / (2 * STEP)) if moving else 0
    mode = {'E': 'grip_low', 'L': 'grip_low', 'D': 'shield'}.get(k, 'walk' if moving else 'rest')
    hero_pose(h, mode, t=phase)
    if k == 'E' and f < 3140: head_turn(h, yaw=-10)
    # feet: planted stepping (world) while moving, else rest
    if moving and k != 'P' or (k == 'P' and f >= 3183 and moving):
        for side, sx in (('L', 1), ('R', -1)):
            S = '右' if side == 'R' else '左'
            # rest foot offset relative to root
            U()
            restp = h.arm.matrix_world @ h.arm.data.bones[S + '足ＩＫ'].head_local
            # step phase: each foot alternates; planted foot holds world pos
            ph = (phase + (0 if side == 'L' else .5)) % 1.0
            stride = SPEED * (2 * STEP) / 30
            if ph < .5:   # stance: foot slides back relative to root at walk speed => fixed world
                fwdpos = stride * (.25 - ph)
                lift = 0
            else:
                u = (ph - .5) / .5; fwdpos = stride * (-.25 + .5 * smooth(u)); lift = .07 * math.sin(math.pi * u)
            feet_world(h, side, restp + V((0, -fwdpos, lift)))
    if k == 'P' and f < 3183:
        for S in ('右', '左'):
            rot_world(h.arm, h.pb[S + 'ひざ'], V((1, 0, 0)), 0)
    keyall(h, f)
for k in hero:
    for f in sorted(set(list(range(3123, 3244, 2)) + [3243, ARRIVE[k] - 1, ARRIVE[k]])):
        s.frame_set(f)
        if f < ARRIVE[k]: park(k, f); continue
        stage_pose(k, f)
        if k in props: grip_prop(k, 'R', f, shaft_world_dir={'E': V((-.65, -.6, -.25)), 'L': V((-.5, -.4, -.75)), 'D': V((1, 0, 0))}[k],
                                 normal={'E': V((0, 0, 1)), 'L': V((0, 0, 1)), 'D': V((0, -1, 0))}[k])   # blade dir (world); D: shield front faces camera
for k in hero:
    for f in range(3123, 3244):
        face(hero[k], f, a=0, blink=1.0 if (f + 7 * ord(k)) % 97 in (0, 1) else 0)
for k, col, f0 in [('L', (.4, .6, 1), 3141), ('K', (.7, .3, 1), 3173), ('R', (.75, .45, 1), 3197)]:
    teleport(k, col, POS[k], f0, ARRIVE[k] + 1, ARRIVE[k] + 6, 1.9 * hero[k].scale)
c4 = cam('S4 3123 group wide', 3123, 24)
camkey(c4, 3123, V((.15, -1.2, .9)), V((.05, 0, 1.25)), 24, sx=0, sy=0)
camkey(c4, 3128, V((.05, -1.85, .85)), V((0, 0, 1.2)), 24, sy=0)
camkey(c4, 3200, V((0, -2.7, .75)), V((0, 0, 1.1)), 24, sy=0)
camkey(c4, 3243, V((0, -2.7 - (WALK1 - WALK0) / 30 * SPEED, .75)), V((0, -(WALK1 - WALK0) / 30 * SPEED, 1.1)), 24, sy=0)
# park everyone after S4
for k in hero: s.frame_set(3244); park(k, 3244)

log('stage', '# ===== S5')
# ===== S5 3244-3381 father: hand rises, snap at 3342 =====
for f in list(range(3244, 3382, 2)) + [3341, 3342, 3343]:
    t = interp(f, [(3272, 0), (3307, 1)])
    mode = 'fold' if f < 3272 else 'raise'
    talk = (.5 + .5 * math.sin((f - 3293) * .55)) if 3293 <= f <= 3336 else 0
    father_pose(mode, t=t, talk=talk)
    snap_hand(0 if f < 3290 else (1 if f < 3342 else 2))
    father_key(f)
c5 = cam('S5 3244 father snap', 3244, 40)
s.frame_set(3300); e = (fw_('R_eye_89_110') + fw_('L_eye_92_113')) / 2
camkey(c5, 3244, e + V((-.1, -3.0, -.3)), e + V((-.1, 0, -.35)), 40, sy=.04)
camkey(c5, 3381, e + V((-.05, -2.75, -.3)), e + V((-.1, 0, -.35)), 40, sy=.04)
# snap star follows the right hand (Child-Of hand bone)
U()
cs = star.constraints.new('CHILD_OF'); cs.target = frig; cs.subtarget = 'middle_03_r_45_71'
cs.inverse_matrix = M.Identity(4)
star.location = (0, 0, 0); star.scale = (60, 60, 60)
star.rotation_euler = (0, 0, 0)
dt = star.constraints.new('DAMPED_TRACK'); dt.target = c5; dt.track_axis = 'TRACK_Z'
# prop visibility per shot (hidden objects stay attached)
def vis(objs, ranges):
    for f in [c for c, _ in CUTS]:
        show = any(a <= f <= b for a, b in ranges)
        for o in objs: o.hide_render = not show; key(o, f, 'hide_render')
vis(props['E'][1], [(3090, 3243)]); vis(props['L'][1], [(3123, 3243)]); vis(props['D'][1], [(3123, 3243)])

log('stage', '# ---------- interpolation')
# ---------- interpolation & render setup ----------
def fix_curves(idb):
    ad = idb.animation_data
    if not ad or not ad.action: return
    for fc in ad.action.fcurves:
        pts = fc.keyframe_points
        for kp in pts: kp.interpolation = 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
        # hold across cuts: constant before each cut so nothing interpolates across a hard cut
        cutf = [c for c, _ in CUTS[1:]]
        xs = sorted(((kp.co.x, i) for i, kp in enumerate(pts)))
        for (x0, i0), (x1, i1) in zip(xs, xs[1:]):
            if any(x0 < c <= x1 for c in cutf): pts[i0].interpolation = 'CONSTANT'
objs = list(s.objects)
for o in objs:
    fix_curves(o)
    if o.type == 'CAMERA': fix_curves(o.data)
for h in hero.values(): fix_curves(h.mesh.data.shape_keys)
for o in HIDDEN: o.hide_viewport = False
s.render.engine = 'BLENDER_EEVEE_NEXT'; s.eevee.taa_render_samples = 12
try: s.eevee.shadow_ray_count = 4
except Exception: pass
s.render.resolution_x, s.render.resolution_y = 960, 540; s.render.fps = 30; s.frame_start, s.frame_end = F0, F1
s.view_settings.view_transform = 'AgX'; s.render.film_transparent = False
# compositor glow (eyes, snap, teleports)
s.use_nodes = True; ct = s.node_tree
for n in list(ct.nodes): ct.nodes.remove(n)
rl = ct.nodes.new('CompositorNodeRLayers'); gl = ct.nodes.new('CompositorNodeGlare'); co = ct.nodes.new('CompositorNodeComposite')
gl.glare_type = 'FOG_GLOW'
try: gl.quality = 'MEDIUM'
except Exception: pass
for nm, v in (('threshold', 1.0), ('size', 7)):
    try: setattr(gl, nm, v)
    except Exception:
        try: gl.inputs[nm.capitalize()].default_value = v
        except Exception: pass
ct.links.new(rl.outputs['Image'], gl.inputs['Image']); ct.links.new(gl.outputs['Image'], co.inputs['Image'])
s.frame_set(F0); s.camera = cams[0]
json.dump({'cuts': [[f, n] for f, n in CUTS], 'cams': [c.name for c in cams]}, open(W / 'work/build_receipt.json', 'w'), indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=False)
print('BUILD_OK', out)
