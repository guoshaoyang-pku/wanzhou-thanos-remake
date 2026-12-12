"""FIX1-2  SEG4 C00 (f1883-1922): Thanos raises the double blade overhead and spins it like a propeller, then holds it upright.
Blender -b IN.blend --disable-autoexec --python-exit-code 1 --python fix_seg4_sword.py -- OUT.blend [key=value ...]
Works on SEG4/round3/SEG4-r3.blend (layout) and on merge/seg4_envfx/seg4_envfx.blend (env+FX); on the FX version it also
replaces the flat lavender 'FX4 thanos blade skin' with a crystal shader (white core, violet-pink body, bright facet edges).
Phases (only frames FA..1922 of shot C00 are re-keyed; every other frame is pinned to its recorded value (pinkeys.py)):
  A FA..FB   right arm rises overhead (forward of the face), sword still in the fist, ends upright, broad face to camera
  B FB..FC   fist opens to a flat palm facing camera; sword slides 0.11 m off the palm (no hand/sword overlap)
  C FC..FD   sword spins in the palm plane about the palm normal (= toward camera, tilted TILT deg), wrist follows +-WOB deg
  D FD..1922 fingers close back around the grip, sword upright ("then the sword stands up")
The sword stays Child-Of hand_r; its own keys are set so the constraint result equals the wanted world matrix."""
import bpy, sys, math, json
from mathutils import Vector as V, Matrix as M, Quaternion as Q
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
P = dict(AZ=.20, LEAN=.30, PR=.5, PZ=.3, PF=.2, FA=1894, FB=1903, FC=1905, FD=1919, FE=1921, REV=1.0, TILT=20.0, WOB=10.0, OFF=.28, UPZ=.75, UPF=.55, UPR=.60)
for a in argv[1:]:
    k, v = a.split('='); P[k] = float(v) if '.' in v else int(v)
s = bpy.context.scene; O = bpy.data.objects
def U(): bpy.context.view_layer.update()
def at(f): s.frame_set(f); U()
def smooth(x): x = max(0., min(1., x)); return x * x * (3 - 2 * x)
sw = O['TITAN_SWORD_GRIP']; ta = O['TITAN_RIG']; root = O['TITAN_ROOT']
def tb(n): return next(p for p in ta.pose.bones if p.name == n or p.name.startswith(n + '_'))
cns = next(c for c in sw.constraints if c.type == 'CHILD_OF')
hr = tb('hand_r'); assert cns.subtarget == hr.name
ru, rl = tb('upperarm_r'), tb('lowerarm_r')
FING = [tb(f'{k}_0{i}_r') for k in ('index', 'middle', 'ring', 'pinky') for i in (1, 2, 3)] + [tb(f'{k}_metacarpal_r') for k in ('index', 'middle', 'ring', 'pinky')]
THUMB = [tb(f'thumb_0{i}_r') for i in (1, 2, 3)]
ARM = [ru, rl, hr] + FING + THUMB + ([tb('CTRL_Armor.R')] if any(p.name.startswith('CTRL_Armor.R') for p in ta.pose.bones) else [])
assert all(p.rotation_mode == 'QUATERNION' for p in ARM), [p.name for p in ARM if p.rotation_mode != 'QUATERNION']
assert sw.rotation_mode == 'QUATERNION'

# --- helpers (same IK as SEG2/src/build.py)
def direct(p, ch, d):
    v = ta.matrix_world.to_3x3().inverted() @ V(d); o = ch.head - p.head
    q = o.normalized().rotation_difference(v.normalized()); p.matrix = M.Translation(p.head) @ q.to_matrix().to_4x4() @ M.Translation(-p.head) @ p.matrix; U()
def joint(p, g, L1, L2, pole):
    v = g - p; n = v.normalized(); d = max(abs(L1 - L2) + .001, min(v.length, L1 + L2 - .001)); v = V(pole) - p; v -= n * v.dot(n)
    x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); y = math.sqrt(max(0, L1 * L1 - x * x)); return p + n * x + v.normalized() * y, p + n * d
def arm_to(goal, pole):
    p = ta.matrix_world @ ru.head; q = ta.matrix_world @ rl.head; r = ta.matrix_world @ hr.head; el, end = joint(p, V(goal), (q - p).length, (r - q).length, pole)
    direct(ru, rl, el - p); direct(rl, hr, end - ta.matrix_world @ rl.head); return (ta.matrix_world @ hr.head - V(goal)).length
def capfit():
    if not any(p.name.startswith('CTRL_Armor.R') for p in ta.pose.bones): return
    p = tb('CTRL_Armor.R'); c = tb('clavicle_r'); u = ru
    dc = (c.matrix.to_3x3() @ c.bone.matrix_local.to_3x3().inverted()).to_quaternion(); du = (u.matrix.to_3x3() @ u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
    q = dc.slerp(du, .42); p.matrix = M.Translation(u.head) @ q.to_matrix().to_4x4() @ M.Translation(-p.bone.head_local) @ p.bone.matrix_local; U()
# --- anatomical frame of the rest right hand: fd fingers, ts thumb side, pn palm normal (out of the palm)
R0 = hr.bone.matrix_local.to_3x3()
mid1 = tb('middle_01_r')
fd0 = (mid1.bone.head_local - hr.bone.head_local).normalized()
ts0 = THUMB[0].bone.head_local - hr.bone.head_local; ts0 = (ts0 - fd0 * ts0.dot(fd0)).normalized()
pn0 = ts0.cross(fd0)  # right hand
A0 = M((fd0, ts0, pn0)).transposed(); K = A0.inverted() @ R0
def hand_world_rot(): return ta.matrix_world.to_quaternion().to_matrix() @ hr.matrix.to_3x3().normalized()
def set_hand_rot(Rw):
    m = (ta.matrix_world.to_quaternion().to_matrix().inverted() @ Rw).to_4x4(); m.translation = hr.head; hr.matrix = m; U()
def anat(fd, pn):
    fd = fd.normalized(); pn = (pn - fd * pn.dot(fd)).normalized(); ts = fd.cross(pn)   # right hand: pn = ts x fd -> ts = fd x pn
    return M((fd, ts, pn)).transposed()
def palm_center(): return (ta.matrix_world @ hr.head).lerp(ta.matrix_world @ mid1.head, .55)
# --- record original state over the window
FA, FB, FC, FD, FE = P['FA'], P['FB'], P['FC'], P['FD'], P['FE']; FEND = 1922
orig = {}
for f in range(FA - 1, FEND + 2):
    at(f)
    orig[f] = dict(elbow=(ta.matrix_world @ rl.head).copy(), sw=sw.matrix_world.copy(), hand=(ta.matrix_world @ hr.matrix).copy(), basis={p.name: (p.location.copy(), p.rotation_quaternion.copy() if p.rotation_mode == 'QUATERNION' else p.rotation_euler.to_quaternion(), p.scale.copy()) for p in ARM},
                   swb=(sw.location.copy(), sw.rotation_quaternion.copy(), sw.scale.copy()))
at(FA); Krel = orig[FA]['hand'].inverted() @ orig[FA]['sw']            # sword relative to hand in the original fist grip
SWS = orig[FA]['sw'].to_scale().x
# --- pin every frame outside FA..FEND (see pinkeys.py)
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pinkeys.py')).read())
CH = channels_of(ARM + [sw])
OUTSIDE = [f for f in range(s.frame_start, s.frame_end + 1) if not FA <= f <= FEND]
REC = record(CH, OUTSIDE)
def key_all(f):
    for p in ARM:
        for prop in ('location', 'rotation_quaternion', 'scale'): p.keyframe_insert(prop, frame=f)
    for prop in ('location', 'rotation_quaternion', 'scale'): sw.keyframe_insert(prop, frame=f)
# --- targets (Thanos facing taken at the end of the shot, as in the tuned/collision-checked version)
at(FEND + 1)
F = root.matrix_world.to_quaternion() @ V((0, -1, 0)); Z = V((0, 0, 1)); Rt = F.cross(Z).normalized()  # Thanos right (screen left)
L1 = (tb('lowerarm_r').bone.head_local - ru.bone.head_local).length * ta.matrix_world.to_scale().x
L2 = (hr.bone.head_local - tb('lowerarm_r').bone.head_local).length * ta.matrix_world.to_scale().x
reach = L1 + L2
def spin_axis(f):
    cam = s.camera.matrix_world.translation
    a = (cam - palm_center()); a.z = 0; a.normalize(); a = (a + Z * P['AZ']).normalized()      # horizontal toward camera, lean back AZ (lower blade forward of the body)
    return Q(Z, math.radians(P['TILT'])) @ a
def theta(f):
    # trapezoid angular velocity FC..FD: 2-frame ramps, REV turns total (ends upright: REV multiple of .5)
    T = FD - FC; r = 2.0; x = f - FC
    if x <= 0: return 0.0
    if x >= T: return 2 * math.pi * P['REV']
    vmax = 1.0 / (T - r)
    if x < r: u = .5 * vmax * x * x / r
    elif x > T - r: y = T - x; u = 1 - .5 * vmax * y * y / r
    else: u = .5 * vmax * r + vmax * (x - r)
    return 2 * math.pi * P['REV'] * u
log = []
for f in range(FA, FEND + 1):
    at(f)
    for p in ARM:   # start from the original pose of this frame
        l, q, sc = orig[f]['basis'][p.name]; p.rotation_mode = 'QUATERNION'; p.location = l; p.rotation_quaternion = q; p.scale = sc
    U()
    sh = ta.matrix_world @ ru.head
    up = smooth((f - FA) / (FB - FA))
    h0 = orig[f]['hand'].translation
    hup = sh + (Z * P['UPZ'] + F * P['UPF'] + Rt * P['UPR']).normalized() * reach * .93
    goal = h0.lerp(hup, up)
    if up > 0: arm_to(goal, orig[f]['elbow'] + (Rt * P['PR'] - Z * P['PZ'] - F * P['PF']) * up)
    axis = spin_axis(f)
    # hand orientation targets
    fa = (ta.matrix_world.to_3x3() @ (hr.head - rl.head)).normalized()                                   # forearm direction (world)
    sword_up = anat(Z, axis)                                                                 # placeholder frame
    # fist hold: sword upright with its broad face (grip local X) toward camera -> hand = Wsword @ Krel^-1
    upv = Z - Rt * P['LEAN']
    Sx = axis; Sy = (upv - axis * upv.dot(axis)).normalized(); Sz = Sx.cross(Sy)
    S_up = M((Sx, Sy, Sz)).transposed()
    H_fist = S_up @ Krel.to_3x3().normalized().inverted()
    H_orig = orig[f]['hand'].to_3x3().normalized()
    open_w = smooth((f - FB) / (FC - FB)) * (1 - smooth((f - FD) / (FE - FD)))              # 0 fist .. 1 open palm
    H_palm = anat(fa.lerp(Z, .5), axis) @ K                                                  # fingers up along the forearm, palm to camera
    wob = math.radians(P['WOB']) * math.sin(theta(f) * 2) * open_w
    H_palm = Q(axis, wob).to_matrix() @ H_palm
    Hq = H_orig.to_quaternion().slerp(H_fist.to_quaternion(), up)
    Hq = Hq.slerp(H_palm.to_quaternion(), open_w)
    set_hand_rot(Hq.to_matrix()); capfit()
    # fingers: blend fist (original keyed curl) -> rest (open) by open_w
    for p in FING + THUMB:
        q0 = orig[f]['basis'][p.name][1]; p.rotation_quaternion = q0.slerp(Q(), open_w * .85)
    U()
    hand_w = ta.matrix_world @ hr.matrix
    # sword world matrix
    W_fist = hand_w @ Krel
    if open_w > 0:
        c = palm_center() + axis * P['OFF']
        Rspin = Q(axis, theta(f)).to_matrix()
        Sx = axis; Sy = Rspin @ (Z - axis * Z.dot(axis)).normalized(); Sz = Sx.cross(Sy)
        W_palm = M((Sx, Sy, Sz)).transposed().to_4x4() @ M.Scale(SWS, 4); W_palm.translation = c
        loc = W_fist.translation.lerp(W_palm.translation, open_w)
        rq = W_fist.to_quaternion().slerp(W_palm.to_quaternion(), open_w)
        Wd = rq.to_matrix().to_4x4() @ M.Scale(SWS, 4); Wd.translation = loc
    else:
        Wd = W_fist
    # basis so that Child-Of(hand) gives Wd
    PM = ta.matrix_world @ hr.matrix
    B = (PM @ cns.inverse_matrix).inverted() @ Wd
    l, r, sc = B.decompose(); sw.rotation_mode = 'QUATERNION'; sw.location = l; sw.rotation_quaternion = r; sw.scale = sc
    U()
    err = (sw.matrix_world.translation - Wd.translation).length
    key_all(f)
    log.append(dict(f=f, up=round(up, 3), open=round(open_w, 3), theta_deg=round(math.degrees(theta(f)), 1), sword_err_mm=round(err * 1000, 2)))
restore(CH, REC, OUTSIDE)
print('FIX1_SEG4_LOG', json.dumps(log))
# ----------------------------------------------------------------- crystal blade shader (FX version only)
m = bpy.data.materials.get('FX4 thanos blade skin')
if m is not None:
    nt = m.node_tree; I = nt.nodes['I']                      # keep the animated intensity node (0 -> 1 -> 1.2 ...)
    for n in list(nt.nodes):
        if n != I: nt.nodes.remove(n)
    N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord')
    # distance from the blade's centre line: blade width runs along object Z (local |z| up to ~0.27), thickness X
    sep = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    az = N('ShaderNodeMath'); az.operation = 'ABSOLUTE'; L(sep.outputs['Z'], az.inputs[0])
    wz = N('ShaderNodeMapRange'); wz.inputs['From Min'].default_value = .0; wz.inputs['From Max'].default_value = .17; L(az.outputs[0], wz.inputs['Value'])
    # facets: voronoi cells along the blade -> crystal planes
    vor = N('ShaderNodeTexVoronoi'); vor.feature = 'F1'; vor.inputs['Scale'].default_value = 9.0
    L(tc.outputs['Object'], vor.inputs['Vector'])
    fac = N('ShaderNodeMapRange'); fac.inputs['From Min'].default_value = 0; fac.inputs['From Max'].default_value = 1; fac.inputs['To Min'].default_value = .78; fac.inputs['To Max'].default_value = 1.15
    sepc = N('ShaderNodeSeparateColor'); L(vor.outputs['Color'], sepc.inputs[0]); L(sepc.outputs[0], fac.inputs['Value'])
    ramp = N('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'EASE'
    cr.elements[0].position = 0.0; cr.elements[0].color = (1.0, .96, 1.0, 1)          # white core
    cr.elements[1].position = 1.0; cr.elements[1].color = (.22, .0, .85, 1)          # violet at the edges
    e = cr.elements.new(.12); e.color = (1.0, .42, .88, 1)                              # pink
    e = cr.elements.new(.36); e.color = (.92, .03, .70, 1)                              # magenta
    e = cr.elements.new(.68); e.color = (.50, .0, .95, 1)                              # violet
    L(wz.outputs[0], ramp.inputs['Fac'])
    lw = N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .25
    rim = N('ShaderNodeMath'); rim.operation = 'POWER'; L(lw.outputs['Fresnel'], rim.inputs[0]); rim.inputs[1].default_value = 2.5
    rimc = N('ShaderNodeMix'); rimc.data_type = 'RGBA'; rimc.blend_type = 'ADD'
    L(rim.outputs[0], rimc.inputs['Factor']); L(ramp.outputs['Color'], rimc.inputs[6]); rimc.inputs[7].default_value = (1.0, .55, 1.0, 1)
    core = N('ShaderNodeMath'); core.operation = 'MULTIPLY'; L(I.outputs[0], core.inputs[0]); core.inputs[1].default_value = 2.0
    core2 = N('ShaderNodeMath'); core2.operation = 'MULTIPLY'; L(core.outputs[0], core2.inputs[0]); L(fac.outputs[0], core2.inputs[1])
    # white core burns brighter than the coloured body (feeds the compositor glare)
    cb = N('ShaderNodeMapRange'); cb.inputs['From Min'].default_value = 0; cb.inputs['From Max'].default_value = .5; cb.inputs['To Min'].default_value = 3.0; cb.inputs['To Max'].default_value = .9
    L(wz.outputs[0], cb.inputs['Value'])
    st = N('ShaderNodeMath'); st.operation = 'MULTIPLY'; L(core2.outputs[0], st.inputs[0]); L(cb.outputs[0], st.inputs[1])
    em = N('ShaderNodeEmission'); L(rimc.outputs[2], em.inputs['Color']); L(st.outputs[0], em.inputs['Strength'])
    out = N('ShaderNodeOutputMaterial'); L(em.outputs[0], out.inputs['Surface'])
    m['fix1'] = 'crystal blade shader FIX1 2026-12-10'
    print('FIX1_CRYSTAL_OK')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('FIX1_SEG4_DONE')
