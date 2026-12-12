"""FIX1-1  SEG2 S25 (f852-954): Titan reads the paper with a natural left-hand grip.
Blender -b SEG2/round2/SEG2-r2.blend --disable-autoexec --python-exit-code 1 --python fix_seg2_hand.py -- OUT.blend [test f,f,..]
Root cause of the "wrist folded down": r2_build.py set hand_l.matrix = lowerarm_l.matrix, but in this rig the hand bone's
rest direction is 114 deg away from the lowerarm's, so copying the forearm orientation bent the wrist ~114 deg.
New pose (only left arm chain + left fingers + CTRL_Armor.L + R2 paper, frames 852-954):
 * hand orientation built from an anatomical frame (finger dir / thumb side / palm normal measured on the rest rig):
   fingers continue the forearm with ~12 deg extension (wrist straight, slightly up), palm turned toward Titan's eyes;
 * forearm raised so the sheet is in front of the chest at his (bowed) eye line;
 * fingers flexed slightly behind the sheet, thumb flexed onto the front face (sheet pinched between thumb and fingers);
 * paper re-attached Child-Of hand_l with a new inverse so its near edge sits in the thumb/finger pinch, normal to his eyes.
Keys are written per frame (LINEAR, same as round 2); frames outside 852-954 are untouched (guard keys at 851/955)."""
import bpy, sys, math, json
from mathutils import Vector as V, Matrix as M, Quaternion as Q
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]; TEST = [int(x) for x in argv[1].split(',')] if len(argv) > 1 else []
s = bpy.context.scene; O = bpy.data.objects
from pathlib import Path
SEG = Path(__file__).resolve().parents[2] / 'SEG2'   # helpers from SEG2/src/build.py (same as r2_build.py)
code = (SEG / 'src/build.py').read_text(); exec(code[code.index('def U():'):code.index('# SHIELD base')])
from mathutils.bvhtree import BVHTree
ov = {o.override_library.reference.name: o for o in s.objects if o.override_library}
ta = ov['TITAN_RIG']; root = ov['TITAN_ROOT']
paper = O['R2 paper']
def tb(n): return next(p for p in ta.pose.bones if p.name == n or p.name.startswith(n + '_'))
def tp(n): return ta.matrix_world @ tb(n).head
def capfit(k):
    p = tb('CTRL_Armor.' + k.upper()); c = tb('clavicle_' + k); u = tb('upperarm_' + k)
    dc = (c.matrix.to_3x3() @ c.bone.matrix_local.to_3x3().inverted()).to_quaternion(); du = (u.matrix.to_3x3() @ u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
    q = dc.slerp(du, .42); p.matrix = M.Translation(u.head) @ q.to_matrix().to_4x4() @ M.Translation(-p.bone.head_local) @ p.bone.matrix_local; U()
def tframe():
    q = root.matrix_world.to_quaternion(); return q @ V((0, -1, 0)), q @ V((-1, 0, 0)), V((0, 0, 1))
lu, ll, lh = tb('upperarm_l'), tb('lowerarm_l'), tb('hand_l')
FING = {k: [tb(f'{k}_0{i}_l') for i in (1, 2, 3)] for k in ('index', 'middle', 'ring', 'pinky')}
META = [tb(f'{k}_metacarpal_l') for k in ('index', 'middle', 'ring', 'pinky')]
THUMB = [tb(f'thumb_0{i}_l') for i in (1, 2, 3)]
ARM = [lu, ll, lh, tb('CTRL_Armor.L')] + META + sum(FING.values(), []) + THUMB
# ---- anatomical frame of the rest hand (armature space)
R0 = lh.bone.matrix_local.to_3x3()
fd0 = (FING['middle'][0].bone.head_local - lh.bone.head_local).normalized()
ts0 = THUMB[0].bone.head_local - lh.bone.head_local; ts0 = (ts0 - fd0 * ts0.dot(fd0)).normalized()
pn0 = fd0.cross(ts0)  # left hand: out of the palm
A0 = M((fd0, ts0, pn0)).transposed()
K = A0.inverted() @ R0
def frame(fd, pn):
    fd = fd.normalized(); pn = (pn - fd * pn.dot(fd)).normalized(); ts = pn.cross(fd); return M((fd, ts, pn)).transposed()
def rot_bone(p, axis_w, ang):
    ax = (ta.matrix_world.to_3x3().inverted() @ axis_w).normalized()
    R = Q(ax, ang).to_matrix().to_4x4(); p.matrix = M.Translation(p.head) @ R @ M.Translation(-p.head) @ p.matrix; U()
def wdir(p): return (ta.matrix_world.to_3x3() @ (p.tail - p.head)).normalized()
P = dict(CAMW=.45, EXT=12, FLEX=(.12, .18, .12), THUMB=(.25, .60, .45), UP_F=.70, UP_L=.10, UP_Z=-.18)
for a in argv[2:]:
    k, v = a.split('='); P[k] = json.loads(v)
def pose(f):
    read = smooth((f - 866) / 14) * (1 - smooth((f - 938) / 14))
    F, R, Z = tframe(); Lft = -R
    sh = tp('upperarm_l')
    low = sh + Lft * .30 + F * .25 - Z * .75
    up = tp('spine_05') + F * P['UP_F'] + Lft * P['UP_L'] + Z * P['UP_Z']
    goal = low.lerp(up, read) + Z * .015 * math.sin(f * .3)
    arm_to(ta, lu, ll, lh, goal, sh + Lft * .6 - Z * .5 + F * -.1)
    fa = wdir(ll)
    eye = tp('head') + F * .12
    # wrist: fingers continue the forearm, extended (bent back/up) by EXT deg toward the palm-back side
    camp = s.camera.matrix_world.translation; hp_ = ta.matrix_world @ lh.head
    pn_read = (eye - hp_).normalized().lerp((camp - hp_).normalized(), P['CAMW']); pn_low = R * 1.0  # by the side: palm faces the thigh
    pn = pn_low.lerp(pn_read.normalized(), read)
    Aw = frame(fa, pn)
    fdw = Aw.col[0].copy(); pnw = Aw.col[2].copy(); ax = fdw.cross(pnw)        # rotating fd about ax moves it toward pn (flex)
    Aw = Q(ax, -math.radians(P['EXT'])).to_matrix() @ Aw                       # extension = away from palm
    Ra = ta.matrix_world.to_quaternion().to_matrix().inverted() @ Aw @ K
    m = Ra.to_4x4(); m.translation = lh.head; lh.matrix = m; U(); capfit('l')
    # fingers: flex toward the palm behind the sheet
    pnw = (ta.matrix_world.to_quaternion().to_matrix() @ (Ra @ K.inverted()).col[2]).normalized()
    for chain in FING.values():
        for p, a in zip(chain, P['FLEX']):
            d = wdir(p); rot_bone(p, d.cross(pnw), a)
    for p, a in zip(THUMB, P['THUMB']):
        d = wdir(p); rot_bone(p, d.cross(pnw), a)
    return read
def keyarm(f):
    for p in ARM:
        p.rotation_mode = 'QUATERNION'; key(p, f, ('location', 'rotation_quaternion', 'scale'))
# guard keys so neighbouring shots keep their exact values
for g in (851, 955):
    at(g)
    for p in ARM: p.rotation_mode = 'QUATERNION'; key(p, g, ('location', 'rotation_quaternion', 'scale'))
frames = TEST or list(range(852, 955))
rec = {}
for f in (range(852, 955) if not TEST else TEST):
    at(f); pose(f); keyarm(f)
# ---- paper: re-attach at the reading pose f900
at(900)
F, R, Z = tframe(); hw_ = ta.matrix_world @ lh.matrix
thumb_tip = ta.matrix_world @ THUMB[2].tail; mid = ta.matrix_world @ FING['middle'][1].head; idx = ta.matrix_world @ FING['index'][1].head
eye = tp('head') + F * .12
Rh = (ta.matrix_world.to_quaternion().to_matrix() @ lh.matrix.to_3x3()) @ R0.inverted() @ A0     # world anatomical axes now (fd, ts, pn)
fdw, tsw, pnw = [Rh.col[i].normalized() for i in range(3)]
pinch = (thumb_tip + (idx + mid) * .5) * .5
camp = s.camera.matrix_world.translation
look = (eye - pinch).normalized().lerp((camp - pinch).normalized(), P['CAMW'])    # read by Titan, tilted a bit toward the lens so the gag reads
nrm = (look - fdw * look.dot(fdw)).normalized()                                  # sheet contains the finger direction
# sheet held at its lower edge: fingers run up behind it, thumb on the front, sheet extends along the fingers
ydir = fdw - nrm * fdw.dot(nrm); ydir.normalize()
xdir = ydir.cross(nrm); xdir.normalize()                                      # x = y cross z (right-handed with z = nrm)
H2 = .18; edge_in = P.get('EDGE', .07); xo = P.get('XOFF', .08)
# put the sheet midway between the thumb pad (front) and the frontmost finger point (back)
fpts = [ta.matrix_world @ p.tail for ch in FING.values() for p in ch[1:]] + [ta.matrix_world @ ch[1].head for ch in FING.values()]   # finger pads (middle/distal phalanges)
fmax = max((q - pinch).dot(nrm) for q in fpts); tside = (thumb_tip - pinch).dot(nrm)
mid_off = .5 * (fmax + tside)
pc = pinch + nrm * mid_off + ydir * (H2 - edge_in) + xdir * xo - nrm * .045 * (2 * xo / .50) ** 2
Mp = M((xdir, ydir, nrm)).transposed().to_4x4(); Mp.translation = pc
for cns in list(paper.constraints): paper.constraints.remove(cns)
paper.parent = None
paper.matrix_world = Mp
cc = paper.constraints.new('CHILD_OF'); cc.target = ta; cc.subtarget = lh.name; cc.inverse_matrix = hw_.inverted(); cc.name = 'R2 paper left-hand grip'
U()
# ---- checks: thumb on the front face, fingers on the back face, sheet facing the eyes
def side(p):
    return (p - pinch).dot(nrm) - mid_off
chk = {'gap_thumb_to_fingers_m': round(tside - fmax, 4), 'thumb_tip_side_m': round(side(thumb_tip), 4), 'index_tip_side_m': round(side(ta.matrix_world @ FING['index'][2].tail), 4),
       'middle_tip_side_m': round(side(ta.matrix_world @ FING['middle'][2].tail), 4),
       'wrist_angle_deg': round(math.degrees(wdir(ll).angle(fdw)), 1),
       'paper_center_z': round(pc.z, 3), 'head_z': round(tp('head').z, 3), 'eye_to_paper_m': round((eye - pc).length, 3),
       'paper_normal_to_eye_cos': round(Mp.col[2].xyz.dot((eye - pc).normalized()), 3)}
print('FIX1_CHECK', json.dumps(chk))
for ac in [ta.animation_data.action]:
    for fc in ac.fcurves:
        for k in fc.keyframe_points:
            if 851 <= k.co.x <= 955: k.interpolation = 'LINEAR'
s.frame_set(730); bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('FIX1_SEG2_DONE')
