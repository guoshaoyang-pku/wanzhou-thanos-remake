"""FIX1-4 + FIX1-5 (pose part)  SEG6.
Blender -b IN.blend --disable-autoexec --python-exit-code 1 --python fix_seg6.py -- OUT.blend [father_lib.blend] [key=value ...]
4) S4 group shot f3123-3243:
   * Eldreda holds her spear at the weapon's own grip (prop bone 'Bip001 Prop1', prop-local z=1.368, the thin section between
     the ornament and the head); the shaft runs through her fist, head up-right behind her shoulder, butt down-left to the ground.
   * Dracaene's shield stands upright at her right side (bottom ~1.5 cm above the ground, follows her walk), clover face to the
     camera; her right arm reaches it by IK and her fist closes on the rim lobe (prop-local (.45,-.12,-.63)).
   Both props stay Child-Of the right wrist bone (constraint 'grip').  Lindverne and everything else untouched.
5) S5 father snap f3244-3381: right-hand fingers rebuilt from an anatomical hand frame: relaxed -> set (middle pad on thumb pad,
   index naturally extended, ring/pinky curled into the palm) -> snap at 3342-3343 (middle slides off the thumb and hits the
   heel of the palm, thumb pushes forward) -> relaxes by ~3362.
Every channel we touch is pinned to its recorded value on every frame outside its edit window (pinkeys.py)."""
import bpy, sys, os, math, json
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
LIB = argv[1] if len(argv) > 1 and argv[1].endswith('.blend') else None
P = dict(E_AX=.50, E_AY=.50, E_AZ=.71, E_FORE=.4, D_X=-.62, D_Y=-.08, D_TH=30.0, D_YAW=0.0, D_LIFT=.015)
for a in argv[1:]:
    if '=' in a: k, v = a.split('='); P[k] = float(v)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pinkeys.py')).read())
s = bpy.context.scene; O = bpy.data.objects
def U(): bpy.context.view_layer.update()
def smooth(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
LOG = {}
# =========================================================== 4) weapons
EA = O['艾尔妲_arm']; ER = O['SB_ELDREDA']; EP = O['SB_ELDREDA_PROP']; EM = O['武器_mesh.001']
DA = O['德蕾琪娜_arm']; DR = O['SB_DRACAENE']; DP = O['SB_DRACAENE_PROP']; DM = O['武器_mesh']
for r in (EP, DP):
    c = r.constraints['grip']; assert c.type == 'CHILD_OF' and c.subtarget == '右手首'
    assert all(abs(x - y) < 1e-6 for x, y in zip([v for row in c.inverse_matrix for v in row], [v for row in M.Identity(4) for v in row]))
def pb(arm, n): return arm.pose.bones[n]
def w(arm, n): return arm.matrix_world @ arm.pose.bones[n].head
def palm_normal(arm, hand):
    rest = arm.data.bones[hand.name].matrix_local.to_3x3(); cur = hand.matrix.to_3x3(); mw = arm.matrix_world.to_3x3().normalized()
    return (mw @ (cur @ rest.inverted() @ (mw.inverted() @ V((0, 0, -1))))).normalized()
def palm(arm):
    hand = pb(arm, '右手首')
    c = (w(arm, '右中指１') + w(arm, '右人指１') + w(arm, '右小指１') + w(arm, '右手首')) / 4
    lat = (w(arm, '右小指１') - w(arm, '右人指１')).normalized(); n = palm_normal(arm, hand)
    return c + n * .022, lat, n
def rot_world(arm, p, axis, ang, pivot=None):
    U(); a = (arm.matrix_world.to_3x3().inverted() @ V(axis)).normalized()
    m = p.matrix.copy(); h = m.translation.copy() if pivot is None else pivot
    p.matrix = M.Translation(h) @ Q(a, ang).to_matrix().to_4x4() @ M.Translation(-h) @ m; U()
def frame3(x, y): x = x.normalized(); y = (y - x * x.dot(y)).normalized(); return M((x, y, x.cross(y))).transposed()
def place_prop(r, arm, world):
    U(); hm = arm.matrix_world @ arm.pose.bones['右手首'].matrix
    r.rotation_mode = 'QUATERNION'; r.matrix_basis = hm.inverted() @ world; U()
def prop_world(ax_local, y_local, a_world, n_world, gp_local, at_world):
    Pm = frame3(V(ax_local), V(y_local)); Wm = frame3(V(a_world), V(n_world)); rot = Wm @ Pm.inverted()
    Mw = rot.to_4x4(); Mw.translation = V(at_world) - rot @ V(gp_local); return Mw
def set_dir(arm, p, d):
    U(); d = (arm.matrix_world.to_3x3().inverted() @ V(d)).normalized(); old = (p.tail - p.head).normalized()
    mm = (old.rotation_difference(d).to_matrix() @ p.matrix.to_3x3()).to_4x4(); mm.translation = p.head; p.matrix = mm; U()
def joint(p, g, L1, L2, pole):
    v = g - p; n = v.normalized(); d = max(abs(L1 - L2) + .001, min(v.length, L1 + L2 - .001)); v = V(pole) - p; v -= n * v.dot(n)
    x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); y = math.sqrt(max(0, L1 * L1 - x * x)); return p + n * x + v.normalized() * y
def ik(arm, goal, pole):
    sh = w(arm, '右腕'); el = w(arm, '右ひじ'); wr = w(arm, '右手首')
    e = joint(sh, V(goal), (el - sh).length, (wr - el).length, pole)
    set_dir(arm, pb(arm, '右腕'), e - sh); set_dir(arm, pb(arm, '右ひじ'), V(goal) - w(arm, '右ひじ'))
    return (w(arm, '右手首') - V(goal)).length
def bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get(); v = []; t = []
    for o in objs:
        e = o.evaluated_get(dg); m = e.data; m.calc_loop_triangles(); off = len(v)
        v.extend(e.matrix_world @ p.co for p in m.vertices); t.extend(tuple(off + i for i in q.vertices) for q in m.loop_triangles)
    return BVHTree.FromPolygons(v, t, all_triangles=True)
W4 = (3123, 3243); W5 = (3244, 3381)
E_BONES = [pb(EA, n) for n in ('右ひじ', '右手首')]
D_BONES = [pb(DA, n) for n in ('右腕', '右ひじ', '右手首')]
FR = next(o for o in s.objects if o.type == 'ARMATURE' and o.name.startswith('FATHER_RIG'))
def fb(pref): return next(p for p in FR.pose.bones if p.name.startswith(pref))
FING = {k: [fb(f'{k}_0{i}_r_') for i in (1, 2, 3)] for k in ('thumb', 'index', 'middle', 'ring', 'pinky')}
FBONES = sum(FING.values(), [])
CH4 = channels_of([EP, DP]) + channels_of(E_BONES + D_BONES)   # incl. scale: matrix edits must not leave scale drift
FHAND = next(p for p in FR.pose.bones if p.name.startswith('hand_r_'))
CH5 = channels_of(FBONES + [FHAND])
for p in E_BONES + D_BONES + FBONES + [FHAND]: assert p.rotation_mode == 'QUATERNION', p.name
ALL = list(range(s.frame_start, s.frame_end + 1))
OUT4 = [f for f in ALL if not W4[0] <= f <= W4[1]]; OUT5 = [f for f in ALL if not W5[0] <= f <= W5[1]]
QUICK = os.environ.get('FIX1_QUICK') == '1'   # test mode: S5 only, no pinning
if QUICK: OUT4 = OUT5 = []; W4 = (3123, 3122)
REC4 = record(CH4, OUT4); REC5 = record(CH5, OUT5)
# shield mesh (prop-local, rest) for ground contact
dme = DM.data; Lp = DP.matrix_world.inverted() @ DM.matrix_world
SHV = [Lp @ v.co for v in dme.vertices]
E_GP, E_AX = V((0.824, 0.0, 1.368)), V((0, 0, 1))
D_GP = V((0.45, -0.12, -0.63))
log4 = []
for f in range(W4[0], W4[1] + 1):
    s.frame_set(f); U()
    SC0 = {p.name: tuple(p.scale) for p in E_BONES + D_BONES}
    # ---------------- Eldreda: rotate forearm/wrist so the fist's tube axis carries the shaft
    a = V((P['E_AX'], P['E_AY'], P['E_AZ'])).normalized()
    a = ER.matrix_world.to_quaternion() @ a
    c, lat, n = palm(EA)
    q = (-lat).rotation_difference(a)
    ax, ang = q.to_axis_angle()
    rot_world(EA, pb(EA, '右ひじ'), ax, ang * P['E_FORE'])
    c, lat, n = palm(EA); q = (-lat).rotation_difference(a); ax, ang = q.to_axis_angle()
    rot_world(EA, pb(EA, '右手首'), ax, ang)
    c, lat, n = palm(EA)
    Wsp = prop_world(E_AX, V((0, 1, 0)), -lat, n, E_GP, c)
    place_prop(EP, EA, Wsp)
    # ---------------- Dracaene: shield upright at her right side
    rq = DR.matrix_world.to_quaternion(); fwd = rq @ V((0, -1, 0)); rgt = rq @ V((-1, 0, 0)); Z = V((0, 0, 1))
    front = Q(Z, math.radians(P['D_YAW'])) @ fwd
    th = math.radians(P['D_TH']); u = (Z * math.cos(th) - rgt * math.sin(th))            # prop +x lobe: up and toward her
    Rs = frame3(u, front)                                                                 # prop x -> u, prop y (clover face) -> front
    Rs = M((Rs.col[0], Rs.col[1], Rs.col[0].cross(Rs.col[1]))).transposed()
    zmin = min((Rs @ v).z for v in SHV)
    centre = DR.matrix_world.translation + rgt * -P['D_X'] + fwd * -P['D_Y']
    Ws = Rs.to_4x4(); Ws.translation = V((centre.x, centre.y, P['D_LIFT'] - zmin)) - Rs @ V((0, -.1, -.63)) * 0 + V((0, 0, 0))
    # put the prop origin so that the shield centre (local (0,-.1,-.63)) sits at 'centre' horizontally
    off = Rs @ V((0, -.1, -.63)); Ws.translation = V((centre.x - off.x, centre.y - off.y, P['D_LIFT'] - zmin))
    grip = Ws @ D_GP
    t = Rs.col[1].cross(u).normalized()                                                   # rim tangent at the lobe tip
    err = 0
    for it in range(3):
        c, lat, n = palm(DA); wr = w(DA, '右手首')
        goal = grip - (c - wr)
        sh = w(DA, '右腕'); err = ik(DA, goal, sh + rgt * .3 - Z * .4 + fwd * -.25)
        c, lat, n = palm(DA)
        tt = t if lat.dot(t) >= 0 else -t
        Cur = frame3(lat, n); Tgt = frame3(tt, -u)
        R = Tgt @ Cur.inverted(); hp = pb(DA, '右手首')
        mw3 = DA.matrix_world.to_3x3().normalized()
        rot_q = R.to_quaternion(); axw, angw = rot_q.to_axis_angle()
        rot_world(DA, hp, axw, angw)
    c, lat, n = palm(DA)
    place_prop(DP, DA, Ws)
    for p in E_BONES + D_BONES: p.scale = SC0[p.name]
    U(); place_prop(EP, EA, Wsp); place_prop(DP, DA, Ws)     # re-attach after removing scale drift
    for o, p in CH4:
        o.keyframe_insert(p, frame=f)
    log4.append(dict(f=f, d_reach_err_m=round((c - grip).length, 3)))
restore(CH4, REC4, OUT4)
if log4: LOG['S4'] = dict(max_shield_grip_err_m=max(x['d_reach_err_m'] for x in log4), first=log4[0], last=log4[-1])
# =========================================================== 5) father snap
hand = fb('hand_r_'); fr = FR.data.bones
fd0 = (fr[FING['middle'][0].name].head_local - fr[hand.name].head_local).normalized()
ts0 = fr[FING['thumb'][0].name].head_local - fr[hand.name].head_local; ts0 = (ts0 - fd0 * ts0.dot(fd0)).normalized()
pn0 = ts0.cross(fd0)        # right hand: out of the palm
NEXT = {ch[i].name: ch[i + 1] for ch in FING.values() for i in range(2)}
def segv(p):   # glTF bone tails are arbitrary: use the next joint's head (last joint: continue the previous segment)
    return (NEXT[p.name].head - p.head) if p.name in NEXT else (p.head - p.parent.head)
def fdir(p): return (FR.matrix_world.to_3x3() @ segv(p)).normalized()
def pnw(): return (FR.matrix_world.to_3x3().normalized() @ (hand.matrix.to_3x3() @ fr[hand.name].matrix_local.to_3x3().inverted() @ pn0)).normalized()
def fdw(): return (FR.matrix_world.to_3x3().normalized() @ (hand.matrix.to_3x3() @ fr[hand.name].matrix_local.to_3x3().inverted() @ fd0)).normalized()
def flex(chain, degs):
    for p, d in zip(chain, degs):
        U(); ax = fdw().cross(pnw()) if not p.name.startswith('thumb') else fdir(p).cross(pnw())   # fingers: hand's lateral axis
        if ax.length > 1e-5: rot_world(FR, p, ax, math.radians(d))
def reset_f():
    for p in FBONES: p.matrix_basis = M.Identity(4)
    U()
def tip(p): return FR.matrix_world @ (p.head + segv(p) * .85)
def snapshot(): return {p.name: p.rotation_quaternion.copy() for p in FBONES}
s.frame_set(3320); U()
SCF = {p.name: tuple(p.scale) for p in FBONES + [FHAND]}   # original (un-keyed) scales
# relaxed
reset_f(); flex(FING['index'], (10, 12, 8)); flex(FING['middle'], (14, 16, 10)); flex(FING['ring'], (20, 22, 14)); flex(FING['pinky'], (26, 24, 16)); flex(FING['thumb'], (4, 6, 4))
RELAX = snapshot()
# set: middle pad pressed onto the thumb pad, index extended, ring/pinky curled
def set_pose(mid):
    reset_f(); flex(FING['index'], (6, 8, 4)); flex(FING['middle'], mid); flex(FING['ring'], (72, 88, 55)); flex(FING['pinky'], (78, 85, 55))
def thumb_to(target, base):
    # curl thumb 02/03 so the chain reach matches, then aim thumb_01 so the thumb pad lands on 'target'
    t1 = FING['thumb'][0]; best = None
    for c in range(0, 75, 5):
        for p in FING['thumb']: p.rotation_quaternion = base[p.name]
        U(); flex(FING['thumb'][1:], (c, c * .8))
        for _ in range(3):
            h = FR.matrix_world @ t1.head; q = (tip(FING['thumb'][2]) - h).rotation_difference(target - h)
            ax, an = q.to_axis_angle(); rot_world(FR, t1, ax, an)
        d = (tip(FING['thumb'][2]) - target).length
        if best is None or d < best[0]: best = (d, c, {p.name: p.rotation_quaternion.copy() for p in FING['thumb']})
    for p in FING['thumb']: p.rotation_quaternion = best[2][p.name]
    U(); return (round(best[0], 4), best[1])
set_pose((38, 48, 22))
mid_pad = (FR.matrix_world @ FING['middle'][2].head).lerp(tip(FING['middle'][2]), .6)
b0 = {p.name: p.rotation_quaternion.copy() for p in FING['thumb']}
best_set = thumb_to(mid_pad, b0)
SET = snapshot()
# snapped: middle slams into the heel of the palm, thumb pushes forward (toward the index side)
set_pose((82, 95, 45))
for p in FING['thumb']: p.rotation_quaternion = SET[p.name]
U(); t1 = FING['thumb'][0]; rot_world(FR, t1, fdir(t1).cross(pnw()), math.radians(-22))
flex(FING['index'], (8, 6, 4))
SNAP = snapshot()
# after: loose relaxed hand (slightly more open than RELAX)
AFTER = RELAX
def blend(A, B, t): return {k: A[k].slerp(B[k], t) for k in A}
def pose_at(f):
    if f < 3284: return RELAX
    if f < 3296: return blend(RELAX, SET, smooth((f - 3284) / 12))
    if f <= 3341: return SET
    if f == 3342: return blend(SET, SNAP, .55)
    if f <= 3348: return SNAP
    if f < 3362: return blend(SNAP, AFTER, smooth((f - 3348) / 14))
    return AFTER
gaps = {}
for f in range(W5[0], W5[1] + 1):
    s.frame_set(f); pz = pose_at(f); SC5 = SCF
    # wrist: hand upright for the snap (fingers up, palm turned to the camera like the source)
    wgt = smooth((f - 3280) / 14)
    if wgt > 0:
        mw = FR.matrix_world; mwq = mw.to_quaternion().to_matrix()
        R0h = fr[hand.name].matrix_local.to_3x3(); A0h = M((fd0, ts0, pn0)).transposed()
        Kh = A0h.inverted() @ R0h
        cur = mwq @ hand.matrix.to_3x3().normalized()
        fdt = V((0, 0, 1)) * .85 + V((0, -1, 0)) * .15 + V((1, 0, 0)) * .15
        pnt = V((1, 0, 0)) * .45 + V((0, -1, 0)) * .85   # palm mostly to camera (as in the source), slightly inward
        fdt.normalize(); pnt = (pnt - fdt * pnt.dot(fdt)).normalized(); tst = fdt.cross(pnt)   # right hand: pn = ts x fd -> ts = fd x pn
        tgt = M((fdt, tst, pnt)).transposed() @ Kh
        q = cur.to_quaternion().slerp(tgt.to_quaternion(), wgt)
        mm = (mwq.inverted() @ q.to_matrix()).to_4x4(); mm.translation = hand.matrix.translation.copy(); hand.matrix = mm; U()
    for p in FBONES: p.rotation_quaternion = pz[p.name]; p.location = (0, 0, 0)
    for p in FBONES + [FHAND]: p.scale = SC5[p.name]
    U()
    if f in (3300, 3341, 3343): gaps[f] = round((tip(FING['thumb'][2]) - (FR.matrix_world @ FING['middle'][2].head).lerp(tip(FING['middle'][2]), .6)).length, 4)
    for o, p in CH5: o.keyframe_insert(p, frame=f)
restore(CH5, REC5, OUT5)
LOG['S5'] = dict(thumb_search=best_set, thumb_to_middle_pad_m=gaps)
# =========================================================== father look library (round3 asset)
if LIB:
    for L in bpy.data.libraries:
        if L.filepath.endswith('father.blend'): print('RELINK', L.filepath, '->', LIB); L.filepath = LIB; L.reload()
print('FIX1_SEG6', json.dumps(LOG))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True, relative_remap=False)
print('FIX1_SEG6_DONE')
