"""SEG2 round 2 rework on top of round-1 SEG2-final (after r2_mat.py + r10/src/sword_bronze.py).
Blender -b cache/stage1.blend --python src/r2_build.py -- OUT.blend [canary frames...]
Changes (Lor QC r1): S20 leap+down-slash medium framing; S21/S22 bust close-ups with orbit;
S23 vertical glowing sword in front of face; S24 two-blade clash insert; S25 Dracaene facing camera,
Titan reading a paper in his left hand; Titan own blade/body search for all non-contact frames."""
import bpy, math, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
SEG = Path(__file__).resolve().parents[2]; R2 = SEG / 'round2'
args = sys.argv[sys.argv.index('--') + 1:]; OUT = args[0]; CANARY = [int(x) for x in args[1:]]
s = bpy.context.scene; O = bpy.data.objects
code = (SEG / 'src/build.py').read_text(); exec(code[code.index('def U():'):code.index('# SHIELD base')])
LOG = []
def sq(direction, roll=0):  # native Lindverne blade -X forward (same as round-1 build.py)
    x = -V(direction).normalized(); up = V((0, 0, 1))
    if abs(x.dot(up)) > .94: up = V((1, 0, 0))
    z = (up - x * x.dot(up)).normalized(); y = z.cross(x).normalized(); return M((x, y, z)).transposed().to_quaternion() @ Q((1, 0, 0), roll)
def log(*a):
    print('R2', *a, flush=True); LOG.append(' '.join(str(x) for x in a))
ov = {o.override_library.reference.name: o for o in s.objects if o.override_library}
ta = ov['TITAN_RIG']; root = ov['TITAN_ROOT']; sw = ov['TITAN_SWORD_GRIP']; tm = ov['TITAN.body']
body = [o for o in root.children_recursive if o.type == 'MESH' and o.name.startswith('TITAN.') and not o.hide_render]
allsteel = [o for o in sw.children_recursive if o.type == 'MESH' and not o.hide_render]
steel = [o for o in allsteel if 'Sable' in o.name or 'Cobertor' in o.name]
def tb(n): return next(p for p in ta.pose.bones if p.name == n or p.name.startswith(n + '_'))
def tp(n): return ta.matrix_world @ tb(n).head
hero = O['SB_LINDVERNE']; ha = O['林德薇恩_arm']; hm = O['林德薇恩_mesh']; hw = O['武器_mesh.001']; hp = O['SB_LINDVERNE_PROP']
rs = O['SEG2 LIND right wrist socket']; driver = O['SEG2 LIND sword right grip driver']
P = Path.home() / 'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
hb = {k: ha.pose.bones[v['bone']] for k, v in json.loads((P / 'lindverne/axes.json').read_text())['axes'].items()}
dr = O['SB_DRACAENE']; dm = O['德蕾琪娜_mesh']; da = O['德蕾琪娜_arm']
db = {k: da.pose.bones[v['bone']] for k, v in json.loads((P / 'dracaene/axes.json').read_text())['axes'].items()}
D = json.loads((SEG / 'witness/bake.json').read_text()); CONTACTS = D['contacts']; TIP = D['tip_index']
cams = {n: O[n] for n in ['S20 approach', 'S21 blade clash', 'S22 counter close', 'S23 Titan recoil', 'S24 impact insert', 'S25 exchange']}
for c in cams.values():
    c.rotation_mode = 'QUATERNION'
# ---------------------------------------------------------------- materials: steel blade + purple-pink glow
sable = bpy.data.materials['Sable R2']; nt = sable.node_tree
# blade tint comes from r10/src/sword_bronze.py (Sable -> near-white steel, Lor 2026-12-09 16:10)
bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
bs.inputs['Emission Color'].default_value = (0.85, 0.12, 1.0, 1)
GLOW = [(730, 0), (799, 0), (801, 9), (805, 9), (807, 1.2), (814, 1.2), (816, 10), (824, 10), (826, 1.2), (831, 1.2), (833, 12), (835, 12),
        (836, 3), (839, 3), (841, 14), (846, 14), (848, 4), (851, 4), (852, 0), (989, 0)]
def glow(f): return .2 * cv(f, GLOW, True)
gl = bpy.data.lights.new('R2 sword glow', 'POINT'); gl.color = (1.0, 0.3, 0.9); gl.shadow_soft_size = .3
glo = O.new('R2 sword glow', gl); s.collection.objects.link(glo); glo.parent = sw; glo.location = (0, 1.0, 0)
for f in range(730, 990):
    bs.inputs['Emission Strength'].default_value = glow(f); bs.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    gl.energy = 40 * glow(f); gl.keyframe_insert('energy', frame=f)
# compositor glow halo from emissive blade (threshold keeps normal highlights)
cn = s.node_tree; rl = next(n for n in cn.nodes if n.type == 'R_LAYERS'); hs = next(n for n in cn.nodes if n.type == 'HUECORRECT' or n.bl_idname == 'CompositorNodeHueSat')
gn = cn.nodes.new('CompositorNodeGlare'); gn.glare_type = 'FOG_GLOW'; gn.quality = 'MEDIUM'
gn.inputs['Threshold'].default_value = 1.2; gn.inputs['Size'].default_value = .4; gn.inputs['Strength'].default_value = .3
mxn = next(n for n in cn.nodes if n.bl_idname == 'CompositorNodeMixRGB')
for f in range(826, 852):  # round-1 full-frame pink add was washing out the shot; keep it as a short tint
    s.frame_set(f); v = mxn.inputs[0].default_value
    if f < 852: mxn.inputs[0].default_value = v * .35; mxn.inputs[0].keyframe_insert('default_value', frame=f)
for l in list(cn.links):
    if l.from_node == rl and l.to_node == hs: cn.links.remove(l)
cn.links.new(rl.outputs['Image'], gn.inputs['Image']); cn.links.new(gn.outputs['Image'], hs.inputs['Image'])
s.eevee.taa_render_samples = 12
try: s.eevee.shadow_ray_count = max(s.eevee.shadow_ray_count, 4)
except Exception: pass
# ---------------------------------------------------------------- shared math
at(990); S990 = sw.matrix_world.copy(); K = (ta.matrix_world @ tb('hand_r').matrix).inverted() @ S990; SWS = S990.to_scale().x
def sword_S(d, n, hand):
    y = V(d).normalized(); x = V(n) - y * V(n).dot(y); x.normalize(); z = x.cross(y)
    S0 = M((x, y, z)).transposed().to_4x4() @ M.Scale(SWS, 4); S0.translation = V(hand) - (S0 @ K.inverted()).translation; return S0
def capfit(k):
    p = tb('CTRL_Armor.' + k.upper()); c = tb('clavicle_' + k); u = tb('upperarm_' + k)
    dc = (c.matrix.to_3x3() @ c.bone.matrix_local.to_3x3().inverted()).to_quaternion(); du = (u.matrix.to_3x3() @ u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
    q = dc.slerp(du, .42); p.matrix = M.Translation(u.head) @ q.to_matrix().to_4x4() @ M.Translation(-p.bone.head_local) @ p.bone.matrix_local; U()
TARM = [tb(n) for n in ['upperarm_r', 'lowerarm_r', 'hand_r', 'CTRL_Armor.R']]
def tsolve(S, ang):
    u, l, h = TARM[:3]
    desired = ta.matrix_world.inverted() @ S @ K.inverted(); goal = ta.matrix_world @ desired.translation; sh = ta.matrix_world @ u.head
    axis = (goal - sh).normalized(); pole = sh + V((-.6, .20, -.55)); pole = sh + Q(axis, math.radians(ang)) @ (pole - sh)
    err = arm_to(ta, u, l, h, goal, pole); m = desired.to_quaternion().to_matrix().to_4x4(); m.translation = h.head; h.matrix = m; U(); capfit('r'); return err
def own_pairs():
    sv, st = geom(steel); bv, bt = geom(body); return len(st.overlap(bt)), min(p.z for p in sv)
def place_sword(S, prefer=(0, 45, -45, 90, -90, 135, -135, 180)):
    base = {p.name: p.matrix_basis.copy() for p in TARM}; best = None
    for deg in prefer:
        for p in TARM: p.matrix_basis = base[p.name]
        U(); e = tsolve(S, deg); n, z = own_pairs(); sc = n * 5 + e * 3000 + max(0, .02 - z) * 4000 + abs(deg) * .01
        if best is None or sc < best[0]: best = (sc, deg, n, e, z, {p.name: p.matrix_basis.copy() for p in TARM})
        if n == 0 and e < .01 and z > .02: break
    for p in TARM: p.matrix_basis = best[5][p.name]
    U(); return {'elbow': best[1], 'own': best[2], 'reach_err': best[3], 'minz': best[4]}
def keyT(f):
    for pb in ta.pose.bones:
        if pb.name.startswith(('pelvis', 'spine', 'neck', 'head', 'clavicle', 'upperarm', 'lowerarm', 'hand', 'foot', 'CTRL_')): key(pb, f, ('location', 'rotation_quaternion', 'scale'))
def tframe():
    q = root.matrix_world.to_quaternion(); return q @ V((0, -1, 0)), q @ V((-1, 0, 0)), V((0, 0, 1))  # forward, Titan's right, up
def look(c, f, loc, tgt, lens=None, roll=0.0):
    c.location = loc; c.rotation_quaternion = (V(tgt) - V(loc)).to_track_quat('-Z', 'Y') @ Q((0, 0, 1), roll)
    if lens: c.data.lens = lens; c.data.keyframe_insert('lens', frame=f)
    key(c, f, ('location', 'rotation_quaternion'))
def set_uv(c, p, u, v):
    for _ in range(8):
        U(); q = world_to_camera_view(s, c, p); ex = q.x - u; ey = 1 - q.y - v
        if abs(ex) + abs(ey) < .0005: break
        c.rotation_quaternion = c.rotation_quaternion @ Q((0, 1, 0), -math.atan(ex * 36 / c.data.lens)) @ Q((1, 0, 0), -math.atan(ey * 36 / c.data.lens * 9 / 16))
def pbox(c, obs, step=9):
    v = []
    for o in obs:
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); n = len(e.data.vertices); co = np.empty(n * 3, dtype=np.float32)
        e.data.vertices.foreach_get('co', co); mw = e.matrix_world
        v += [mw @ V(x) for x in co.reshape(-1, 3)[::step]]
    p = [world_to_camera_view(s, c, x) for x in v]; p = [(q.x, 1 - q.y) for q in p if q.z > .03]
    xs = sorted(a for a, b in p); ys = sorted(b for a, b in p); lo = lambda t: t[int(.005 * (len(t) - 1))]; hi = lambda t: t[int(.995 * (len(t) - 1))]
    return lo(xs), lo(ys), hi(xs), hi(ys)
def hero_coll():
    w, bt = geom(hw); v, ht = geom(hm)
    e = hw.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.data; m.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in m.loop_triangles]; inv = hp.matrix_world.inverted(); pairs = bt.overlap(ht)
    return sum(all((inv @ w[k]).x < -.28 for k in tris[i]) for i, j in pairs)
def hsolve(goal, pole):
    u, l, h = [hb[n + '.R'] for n in ['upper_arm', 'forearm', 'hand']]; p = ha.matrix_world @ u.head
    el, end = joint(p, goal, u.bone.length, l.bone.length, pole); aim(ha, u, el - p); aim(ha, l, end - ha.matrix_world @ l.head); U()
    return (ha.matrix_world @ l.tail - ha.matrix_world @ h.head).length
def hero_right_arm(f):
    u, l = [hb[n + '.R'] for n in ['upper_arm', 'forearm']]; base = {p.name: p.matrix_basis.copy() for p in [u, l]}
    goal = rs.matrix_world.translation.copy(); sh = ha.matrix_world @ u.head; axis = (goal - sh).normalized(); p0 = sh + V((-.40, -.10, -.45)); best = None
    for deg in [0, 45, -45, 90, -90, 135, -135, 180]:
        for p in [u, l]: p.matrix_basis = base[p.name]
        U(); e = hsolve(goal, sh + Q(axis, math.radians(deg)) @ (p0 - sh)); b = hero_coll(); sc = b * 10 + e * 30000 + abs(deg) * .015
        if best is None or sc < best[0]: best = (sc, deg, b, e, {p.name: p.matrix_basis.copy() for p in [u, l]})
        if b == 0 and e < .002: break
    for p in [u, l]: p.matrix_basis = best[4][p.name]; key(p, f, ('location', 'rotation_quaternion', 'rotation_euler'))
    U(); return {'elbow': best[1], 'blade_self': best[2], 'chain': best[3]}
def hero_left_arm(f, off):
    u, l, h = [hb[x + '.L'] for x in ('upper_arm', 'forearm', 'hand')]; sh = ha.matrix_world @ u.head
    arm_to(ha, u, l, h, sh + V(off), sh + V((.55, 0, -.5))); aim(ha, h, V((.2, .1, -1)))
    for pb in [u, l, h]: key(pb, f, ('location', 'rotation_quaternion', 'rotation_euler'))
REC = {'frames': {}}
def rec(f, **k): REC['frames'].setdefault(f, {}).update(k)
# ================================================================ S20 730-760: leap from upper-left, down-slash, land, whip pan
at(743); q743 = driver.rotation_quaternion.copy(); off743 = driver.location - ha.matrix_world @ hb['upper_arm.R'].head
APEX, LAND = 727, 742; HAPEX = 4.9 * ((LAND - APEX) / 30) ** 2
def arc(f): return max(0.0, HAPEX - 4.9 * ((f - APEX) / 30) ** 2) if f < LAND else 0.0
q_air = sq(V((-.12, -.42, .90)), 0)
for f in range(730, 743):
    at(f)
    gfeet = {k: ha.matrix_world @ hb['foot_ik.' + k].head for k in 'LR'}  # round-1 ground stance targets
    hero.location.z = hero.location.z + arc(f); key(hero, f, ('location',)); U()
    tilt = cv(f, [(730, -.18), (736, -.22), (739, .25), (742, .36)])
    for k in ['spine', 'chest', 'head', 'neck']:
        pb = hb[k]; pb.location = (0, 0, 0); basis(pb, ((tilt * .52 if k == 'spine' else tilt * .25 if k == 'chest' else -tilt * .18), .035 * math.sin(f * .17), .06 * math.sin(f * .26))); key(pb, f, ('location', 'rotation_quaternion'))
    U()
    w = smooth((f - 738) / 4.0); rt = hero.location.copy()
    for k, rel in [('L', V((.11, -.34, cv(f, [(730, .16), (737, .34), (741, .30)])))), ('R', V((-.13, .16, cv(f, [(730, .30), (737, .48), (741, .36)]))))]:
        pb = hb['foot_ik.' + k]; g = (rt + rel).lerp(gfeet[k], w); set_target(ha, pb, g); key(pb, f, ('location', 'rotation_quaternion'))
    U()
    shR = ha.matrix_world @ hb['upper_arm.R'].head; wsw = ((f - 736) / 7.0) ** 2 if f > 736 else 0.0
    driver.location = shR + V((-.05, -.06, .30)).lerp(off743, wsw); driver.rotation_quaternion = q_air.slerp(q743, wsw)
    key(driver, f, ('location', 'rotation_quaternion')); U()
    rec(f, hero_arm=hero_right_arm(f)); hero_left_arm(f, (.28, -.05, cv(f, [(730, .05), (740, -.18)])))
    rec(f, hero_z=hero.location.z)
log('S20 hero leap apex', APEX, 'land', LAND, 'height m', round(HAPEX, 3))
# camera S20: behind Titan's right shoulder; per-frame lens fit to hero height target, whip pan right after 751
c = cams['S20 approach']
def s20_cam_pos():
    best = None; samples = {}
    at(730); TR0 = root.location.copy()
    for f in (731, 734, 737, 740, 743, 746, 749, 751):
        at(f); bv, bt = geom(body + allsteel); samples[f] = (bt, [ha.matrix_world @ hb[k].head for k in ('head', 'chest', 'hips', 'shin.L', 'forearm.R')], TR0)
    for dx in (1.2, 1.7, 2.3, 2.9):
        for dy in (1.6, 2.4, 3.2, 4.0):
            for z in (1.2, 1.7, 2.3):
                occ = 0; near = 0
                for f, (bt, ps, tr) in samples.items():
                    cpos = V((tr.x + dx, tr.y + dy, z))
                    for p in ps:
                        d = p - cpos; hit = bt.ray_cast(cpos, d.normalized(), d.length)
                        occ += hit[0] is not None
                sc = occ * 10 + dx + dy * .8
                if best is None or sc < best[0]: best = (sc, dx, dy, z, occ)
    return best
at(730); TR0 = root.location.copy(); CP = s20_cam_pos(); log('S20 cam search (score,dx,dy,z,occluded samples)', CP)
HT = [(730, .38), (738, .86), (741, .90), (746, .72), (751, .70)]; UT = [(730, .26), (738, .33), (741, .40), (746, .42), (751, .45)]; VT = [(730, .27), (738, .46), (742, .48), (746, .50), (751, .52)]
for f in range(730, 761):
    at(f); fr = min(f, 751); tr = root.location
    loc = V((TR0.x + CP[1], TR0.y + CP[2], CP[3]))
    if f <= 751:
        lens = 40.0
        for it in range(3):
            c.location = loc; c.data.lens = lens; c.rotation_quaternion = ((hero.location + V((0, 0, .85))) - loc).to_track_quat('-Z', 'Y'); U()
            x0, y0, x1, y1 = pbox(c, [hm]); h = max(.05, y1 - y0); lens = max(18, min(95, lens * cv(f, HT) / h))
        c.data.lens = lens; U(); x0, y0, x1, y1 = pbox(c, [hm]); cen = V(((x0 + x1) / 2, (y0 + y1) / 2))
        # recentre: rotate by the bbox-centre offset
        for it in range(4):
            ex = cen.x - cv(f, UT); ey = cen.y - cv(f, VT)
            c.rotation_quaternion = c.rotation_quaternion @ Q((0, 1, 0), -math.atan(ex * 36 / lens)) @ Q((1, 0, 0), -math.atan(ey * 36 / lens * 9 / 16)); U()
            x0, y0, x1, y1 = pbox(c, [hm]); cen = V(((x0 + x1) / 2, (y0 + y1) / 2))
        c.data.keyframe_insert('lens', frame=f); key(c, f, ('location', 'rotation_quaternion')); q751 = c.rotation_quaternion.copy(); l751 = c.location.copy()
        rec(f, cam='S20', hero_box=[x0, y0, x1, y1], lens=lens)
    else:
        u = (f - 751) / 9.0; yaw = -math.radians(16) * u * u
        c.location = l751; c.rotation_quaternion = Q((0, 0, 1), yaw) @ q751; c.data.keyframe_insert('lens', frame=f); key(c, f, ('location', 'rotation_quaternion'))
log('S20 camera done')
# ================================================================ S21 761-778 / S22 779-795: hero bust close-ups
def bust(f, c, az, dist, lens, hu, hv, roll):
    head = ha.matrix_world @ hb['head'].head; fwd = hero.matrix_world.to_quaternion() @ V((0, -1, 0)); fwd.z = 0; fwd.normalize()
    d = Q((0, 0, 1), az) @ fwd; loc = head + d * dist + V((0, 0, -.10)); look(c, f, loc, head + V((0, 0, -.18)), lens, roll); set_uv(c, head, hu, hv); key(c, f, ('rotation_quaternion',))
for f in range(761, 779):
    at(f); u = (f - 761) / 17
    bust(f, cams['S21 blade clash'], math.radians(-28 + 40 * u), .95 - .08 * u, 30, .32 + .32 * u, .26, .06 * math.sin((f - 761) * .7))
for f in range(779, 796):
    at(f); u = smooth((f - 779) / 16)
    bust(f, cams['S22 counter close'], math.radians(78 - 85 * u), 1.05, 28, .28 + .36 * (f - 779) / 16, .25, -.05 + .10 * u)
log('S21/S22 cameras done')
# ================================================================ S23 796-835: Titan close, vertical glowing sword in front of the face
# beats (source): 796-804 hilt at face, blade vertical; 805-814 raise overhead; 815-825 vertical/diagonal again; 826-835 swing down-right
def s23_sword(f):
    F, R, Z = tframe(); head = tp('head'); chest = tp('spine_05')
    H = [(796, chest + F * .62 - Z * .08 + R * .10), (804, chest + F * .64 - Z * .02 + R * .12), (810, head + F * .42 + Z * .36 + R * .10),
         (814, head + F * .40 + Z * .34 + R * .12), (819, chest + F * .66 - Z * .06 + R * .10), (825, chest + F * .66 - Z * .08 + R * .14),
         (830, chest + F * .64 + Z * .05 + R * .38), (835, chest + F * .62 - Z * .12 + R * .46)]
    Dd = [(796, Z * 1.0 + F * .06), (804, Z * 1.0 + F * .04), (810, Z * .55 - F * .85), (814, Z * .45 - F * .9), (819, Z * 1 - R * .2 + F * .08),
          (825, Z * 1 - R * .35 + F * .1), (830, Z * .55 - R * .85 + F * .1), (835, Z * .62 - R * .78 + F * .12)]
    def lerpv(ps):
        if f <= ps[0][0]: return ps[0][1]
        for (a, x), (b, y) in zip(ps, ps[1:]):
            if f <= b: return x.lerp(y, smooth((f - a) / (b - a)))
        return ps[-1][1]
    return sword_S(lerpv(Dd), F, lerpv(H))
for f in range(796, 836):
    at(f); r = place_sword(s23_sword(f)); keyT(f); rec(f, titan_sword=r)
    if f % 8 == 0: log('S23', f, r)
c = cams['S23 Titan recoil']
for f in range(796, 836):
    at(f); F, R, Z = tframe(); head = tp('head'); hand = tp('hand_r'); u = (f - 796) / 39
    az = math.radians(cv(f, [(796, -18), (805, -6), (814, 8), (822, 22), (835, 30)])); dist = cv(f, [(796, 2.25), (806, 2.15), (816, 2.25), (835, 2.1)])
    d = Q((0, 0, 1), az) @ F; tgt = head.lerp(hand, .45); loc = tgt + d * dist + V((0, 0, cv(f, [(796, -.12), (804, -.15), (808, -.70), (814, -.60), (818, -.15), (835, -.25)])))
    look(c, f, loc, tgt, 26, .05 * math.sin((f - 796) * .45))
    set_uv(c, head, cv(f, [(796, .40), (805, .62), (814, .40), (823, .66), (835, .40)], True), cv(f, [(796, .30), (806, .40), (812, .42), (818, .33), (835, .30)])); key(c, f, ('rotation_quaternion',))
log('S23 done')
# Lindverne is off-screen in source S23; her blade was cutting into the front of the close-up camera -> hide for this shot only
for o in [hm, hw]:
    for f in range(796, 836): o.hide_render = True; o.keyframe_insert('hide_render', frame=f)
# ================================================================ S24 836-851: blade clash insert (static camera)
at(835); hpose = hero.location.copy(); tr835 = root.location.copy()
hero_pos = V((tr835.x - .55, tr835.y - 2.05, hpose.z))
for o in [hm, hw]:
    for f in range(836, 852): o.hide_render = False; o.keyframe_insert('hide_render', frame=f)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=852)
def hero_guard(f):
    hero.location = hero_pos; key(hero, f, ('location', 'rotation_quaternion')); U()
    shR = ha.matrix_world @ hb['upper_arm.R'].head; up = cv(f, [(836, .55), (842, .70), (843, .45), (846, .25), (851, .25)])
    driver.location = shR + V((-.10, .30, -.12 - .10 * (1 - up))); driver.rotation_quaternion = sq(V((.18, .95, up)), .2); key(driver, f, ('location', 'rotation_quaternion')); U()
    rec(f, hero_arm=hero_right_arm(f)); hero_left_arm(f, (.12, .12, -.32))
for f in range(836, 852): at(f); hero_guard(f)
at(843); tipC = verts(hw)[TIP]
def s24_sword(f):
    F, R, Z = tframe(); sh = tp('upperarm_r')
    dC = (F * .6 - R * .75 - Z * .25).normalized()
    Hc = tipC - dC * (1.02 * SWS / .7767)  # blade point ~1.0 m out from grip meets hero tip
    H = [(836, sh + Z * .55 + F * .25), (840, sh + Z * .60 + F * .30), (843, Hc), (846, Hc + F * .03), (851, Hc + F * .03)]
    Dd = [(836, Z * .9 - F * .45), (840, Z * .95 + F * .2), (843, dC), (846, dC), (851, dC)]
    def lv(ps):
        if f <= ps[0][0]: return ps[0][1]
        for (a, x), (b, y) in zip(ps, ps[1:]):
            if f <= b: return x.lerp(y, ((f - a) / (b - a)) ** 1.6 if a == 840 else smooth((f - a) / (b - a)))
        return ps[-1][1]
    return sword_S(lv(Dd), R, lv(H))
# move Titan so contact is reachable: shoulder->contact distance <= 0.95 * arm
at(843); armL = (tp('lowerarm_r') - tp('upperarm_r')).length + (tp('hand_r') - tp('lowerarm_r')).length
for f in range(836, 852):
    at(f); root.location = tr835 + V((0, -0.0, 0)); key(root, f, ('location', 'rotation_quaternion'))
at(843); need = (tipC - (tp('upperarm_r'))).length; log('S24 reach', round(need, 3), 'arm', round(armL, 3))
for f in range(836, 852):
    at(f); r = place_sword(s24_sword(f)); keyT(f); rec(f, titan_sword=r)
def s24_contact():
    at(843); S0 = sw.matrix_world.copy(); best = None
    for k in range(0, 40):
        S = S0.copy(); S.translation = S0.translation + V((0, 0, .01 * k)); r = place_sword(S)
        sv, st = geom(steel); wv, wt = geom(hw); gap = min(st.find_nearest(p)[3] for p in wv[::3]); cross = len(wt.overlap(st))
        sc = cross * 10 + abs(gap - .01) * 100 + r['own'] * 20
        if best is None or sc < best[0]: best = (sc, k, gap, cross, {p.name: p.matrix_basis.copy() for p in TARM})
        if cross == 0 and gap < .03 and r['own'] == 0: break
    for p in TARM: p.matrix_basis = best[4][p.name]
    U(); keyT(843); return best[1:4]
r = s24_contact()
for f in range(844, 852):  # hold the bind with the same lift; her blade drops away (recoil)
    at(f); S = sw.matrix_world.copy(); S.translation += V((0, 0, .01 * r[0])); place_sword(S); keyT(f)
log('S24 contact (lift steps, gap m, sword-sword pairs)', r)
c = cams['S24 impact insert']; at(843); F, R, Z = tframe(); C = tipC
mid = C + V((0, 0, .05)); camloc = C - R * 1.45 + F * .55 + V((0, 0, -.42))
for f in range(836, 852):
    at(f); look(c, f, camloc, mid + R * .10 + V((0, 0, .18)), 24, .015 * pulse(f, 843, 1.5)); set_uv(c, C, .40, .62); key(c, f, ('rotation_quaternion',))
log('S24 done')
# ================================================================ S25 852-954: Dracaene front, Titan reads a paper (left hand)
c = cams['S25 exchange']; CAM = V((-.60, -1.60, .85)); LENS25 = 32.0
c.location = CAM; c.rotation_quaternion = Q((1, 0, 0), math.radians(90)); c.data.lens = LENS25   # looking +Y, level
U(); cq = c.matrix_world.to_quaternion(); cf = cq @ V((0, 0, -1)); crt = cq @ V((1, 0, 0))
def ground_at(u, depth, lens):
    wd = depth * 36 / lens; p = CAM + cf * depth + crt * ((u - .5) * wd); p.z = 0; return p
DRAC = ground_at(.215, 2.85, LENS25); DRAC.z = -.035
TITP = ground_at(.70, 3.45, LENS25)
# paper prop: bent sheet, Child-Of Titan left hand
if 'R2 paper' not in O:
    me = bpy.data.meshes.new('R2 paper'); nx, ny = 10, 8; Wp, Hp = .50, .36; vs = []; fs = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = (i / nx - .5) * Wp; y = (j / ny - .5) * Hp; vs.append((x, y, .045 * (2 * x / Wp) ** 2 + .012 * math.sin(3.1 * y / Hp)))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    me.from_pydata(vs, [], fs); me.update()
    pm = bpy.data.materials.new('R2 paper'); pm.use_nodes = True; pb_ = pm.node_tree.nodes['Principled BSDF']
    pb_.inputs['Base Color'].default_value = (.86, .82, .70, 1); pb_.inputs['Roughness'].default_value = .75
    pb_.inputs['Subsurface Weight'].default_value = .0; me.materials.append(pm)
    paper = O.new('R2 paper', me); s.collection.objects.link(paper)
    sol = paper.modifiers.new('thickness', 'SOLIDIFY'); sol.thickness = .003
paper = O['R2 paper']
for f, v in [(730, True), (851, True), (852, False), (954, False), (955, True), (989, True)]:
    paper.hide_render = v; paper.keyframe_insert('hide_render', frame=f)
for fc in paper.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
# Titan yaw: face 3/4 toward camera-left (his left side to camera), reading
fwd_t = (V((-1.0, -.55, 0))).normalized(); yaw_t = V((0, -1, 0)).rotation_difference(fwd_t)
fwd_d0 = (V((1, .25, 0))).normalized()  # Dracaene in profile toward Titan, then turns to camera
def drac_yaw(f):
    tocam = (CAM - DRAC); tocam.z = 0; tocam.normalize(); front = Q((0, 0, 1), math.radians(14)) @ tocam  # slightly toward Titan
    a = V((0, -1, 0)).rotation_difference(fwd_d0); b = V((0, -1, 0)).rotation_difference(front); return a.slerp(b, smooth((f - 876) / 20))
anch = {}
def titan_s25(f):
    root.location = TITP; root.rotation_quaternion = yaw_t @ Q((0, 0, 1), .05 * math.sin((f - 852) * .05)); key(root, f, ('location', 'rotation_quaternion')); U()
    read = smooth((f - 866) / 14) * (1 - smooth((f - 938) / 14)); load = .55 + .45 * read
    for n, amt in [('pelvis', .13), ('spine_01', .09), ('spine_02', .12), ('spine_03', .12), ('spine_04', .10), ('spine_05', .09), ('neck_01', .12), ('neck_02', .10), ('head', .16 * read)]:
        pb = tb(n); basis(pb, (load * amt, .02 * math.sin(f * .11), .03 * math.sin(f * .07) + (.10 * read if n == 'head' else 0)))
    pel = tb('pelvis'); pel.location = pel.bone.matrix_local.to_3x3().inverted() @ V((0, 0, -(40 + 25 * read))); U()
    F, R, Z = tframe(); Lft = -R
    # left hand: low by side -> raised in front of chest reading
    sh = tp('upperarm_l'); low = sh + Lft * .30 + F * .25 - Z * .75; up = tp('spine_05') + F * .66 + Lft * .12 - Z * .38
    lu, ll, lh = [tb(n + '_l') for n in ['upperarm', 'lowerarm', 'hand']]
    arm_to(ta, lu, ll, lh, low.lerp(up, read) + Z * .015 * math.sin(f * .3), sh + Lft * .6 - Z * .5 + F * -.1)
    m = lh.matrix.copy(); m3 = ll.matrix.to_3x3(); mm = m3.to_4x4(); mm.translation = lh.head; lh.matrix = mm; U(); capfit('l')
    # right hand holds the sword low at the far side, blade forward-down, away from legs
    r = place_sword(sword_S(Z * .9 + R * .3 - F * .2, F, tp('upperarm_r') + R * .45 - F * .30 - Z * .55))
    for k in 'lr':
        side = .37 if k == 'l' else -.37; g = TITP + R * (-side) + F * (.05 if k == 'l' else -.08); g.z = .26
        pbk = tb('CTRL_Foot_IK.' + k.upper()); gg, cc = solvefoot(ta, tm, pbk, D['titan_sole_ids'][k], g, 0, anch.get(k), tb('foot_' + k))
        if k not in anch: anch[k] = cc.copy()
    ta['JawOpen'] = int(max(pulse(f, 884, 4), pulse(f, 899, 3), pulse(f, 913, 4), pulse(f, 926, 4), pulse(f, 940, 3)) > .45); ta['Blink'] = .8 * max(pulse(f, 905, 1.2), pulse(f, 946, 1.2))
    ta.keyframe_insert('["JawOpen"]', frame=f); ta.keyframe_insert('["Blink"]', frame=f); ta.update_tag(); U(); keyT(f); return r
for f in range(852, 955):
    at(f); r = titan_s25(f); rec(f, titan_sword=r)
    dr.location = DRAC; dr.rotation_mode = 'QUATERNION'; dr.rotation_quaternion = drac_yaw(f); key(dr, f, ('location', 'rotation_quaternion'))
    for k, xyz in [('spine', (.03, 0, .02)), ('chest', (.02, 0, .03)), ('head', (-.03, .03 * math.sin(f * .09), .05 * math.sin(f * .07))), ('neck', (-.02, 0, .02))]:
        pb = db[k]; basis(pb, xyz); key(pb, f, ('rotation_quaternion',))
    U()
    for k, sg in [('L', 1), ('R', -1)]:
        u, l, h = [db[n + '.' + k] for n in ['upper_arm', 'forearm', 'hand']]; shd = da.matrix_world @ u.head
        fw = dr.matrix_world.to_quaternion() @ V((0, -1, 0)); sdv = dr.matrix_world.to_quaternion() @ V((sg, 0, 0))
        arm_to(da, u, l, h, shd + sdv * .10 + fw * .07 - V((0, 0, .34)), shd + sdv * .4 - V((0, 0, .4)) - fw * .1)
        aim(da, h, fw * .1 + sdv * .05 - V((0, 0, 1)))
        for pb in [u, l, h]: key(pb, f, ('location', 'rotation_quaternion', 'rotation_euler'))
    if f == 852: log('S25 852', r)
# attach paper to the left hand at the reading pose (Child-Of, inverse at f900)
at(900); F, R, Z = tframe(); lh = tb('hand_l'); hw_ = ta.matrix_world @ lh.matrix; hpos = hw_.translation
eye = tp('head') + F * .12; pc = hpos + Z * .13 - R * .06 + F * .06; nrm = (eye - pc).normalized()
for cns in list(paper.constraints): paper.constraints.remove(cns)
paper.matrix_world = M.Translation(pc) @ (V((0, 0, 1)).rotation_difference(nrm)).to_matrix().to_4x4()
cc = paper.constraints.new('CHILD_OF'); cc.target = ta; cc.subtarget = lh.name; cc.inverse_matrix = hw_.inverted(); cc.name = 'R2 paper left-hand grip'
U()
# camera S25 fixed; aim so Titan head sits near source (u .74, v .15) by pitch only if possible
at(900); c.location = CAM; c.rotation_quaternion = Q((1, 0, 0), math.radians(90)); U()
head = tp('head'); q = world_to_camera_view(s, c, head); pitch = math.atan((.17 - (1 - q.y)) * 36 / LENS25 * 9 / 16)
pitch = max(0, min(math.radians(4), pitch)); c.rotation_quaternion = Q((1, 0, 0), math.radians(90) + pitch)
for f in range(852, 955):
    c.data.lens = LENS25; c.data.keyframe_insert('lens', frame=f); key(c, f, ('location', 'rotation_quaternion'))
log('S25 cam pitch deg', math.degrees(pitch))
# ================================================================ Titan own blade/body repair (S20-S22 non-contact frames)
fixes = []
for f in range(730, 955):
    if f in CONTACTS or f == 843: continue
    at(f); n, z = own_pairs()
    if n == 0: continue
    S0 = sw.matrix_world.copy(); best = None; base = {p.name: p.matrix_basis.copy() for p in TARM}
    F, R, Z = tframe()
    for ang in [0, 10, -10, 20, -20, 35, -35, 50, -50]:
        for push in [0, .12, .25]:
            rot = Q(R, math.radians(ang)).to_matrix().to_4x4() @ S0.to_quaternion().to_matrix().to_4x4()
            S = rot @ M.Scale(SWS, 4); S.translation = S0.translation + F * push
            for p in TARM: p.matrix_basis = base[p.name]
            U(); r = place_sword(S, (0, 60, -60, 120)); sc = r['own'] * 5 + r['reach_err'] * 3000 + abs(ang) * .05 + push * 10
            if best is None or sc < best[0]: best = (sc, ang, push, r, {p.name: p.matrix_basis.copy() for p in TARM})
            if r['own'] == 0 and r['reach_err'] < .01: break
        if best[3]['own'] == 0 and best[3]['reach_err'] < .01: break
    for p in TARM: p.matrix_basis = best[4][p.name]
    U(); keyT(f); fixes.append({'f': f, 'before': n, 'after': best[3]['own'], 'rot_deg': best[1], 'push_m': best[2]}); log('FIX', fixes[-1])
REC['own_fixes'] = fixes
# ================================================================ finalize
for ac in bpy.data.actions:
    if ac.library: continue
    for fc in ac.fcurves:
        for k in fc.keyframe_points:
            if 730 <= k.co.x < 990: k.interpolation = 'CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
for nt_ in [sable.node_tree]:
    if nt_.animation_data and nt_.animation_data.action:
        for fc in nt_.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
(R2 / 'witness').mkdir(exist_ok=True)
(R2 / 'witness/build_r2.json').write_text(json.dumps({'log': LOG, 'rec': REC}, indent=1, default=str))
at(730); s.render.filepath = str(R2 / 'render/f_'); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
for f in CANARY:
    at(f); s.render.resolution_percentage = 50; s.render.filepath = str(R2 / 'canary' / f'c_{f:04d}.png'); bpy.ops.render.render(write_still=True)
s.render.resolution_percentage = 100
print('R2 DONE', flush=True)
