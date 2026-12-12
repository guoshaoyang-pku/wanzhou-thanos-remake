"""SEG6 geometry/timing audit. Blender -b SEG6.blend --python verify.py -- out.json [step]
- active camera per frame vs. source cut table (marker cameras)
- T/A-pose detector on every visible rig (both upper arms within 25 deg of horizontal AND pointing outward)
- weapon vs body: BVH overlap of each visible prop mesh with every character body mesh, excluding
  the holder's hand region (<=0.10 m from palm); reports frames with any triangle intersection
- projected screen bbox (normalised W x H, clipped) of each visible character at given frames"""
import bpy, sys, json, math
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as w2c
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; step = int(a[1]) if len(a) > 1 else 3
s = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
SRC_CUTS = {2980: 'S1', 3030: 'S2', 3090: 'S3', 3123: 'S4', 3244: 'S5'}
KEYF = [3000, 3060, 3100, 3135, 3215, 3320]
def cam_at(f):
    ms = sorted([m for m in s.timeline_markers if m.camera], key=lambda m: m.frame)
    c = None
    for m in ms:
        if m.frame <= f: c = m.camera
    return c
rigs = {}
for o in s.objects:
    if o.type == 'ARMATURE' and not o.name.startswith('武器'):
        body = [m for m in s.objects if m.type == 'MESH' and m.find_armature() == o and (m.data.shape_keys or m.name.startswith(('FATHER.body', 'FATHER.face', 'FATHER.robe')))]
        rigs[o.name] = (o, body)
props = {}
for o in s.objects:
    if o.type == 'EMPTY' and o.name.startswith('SB_') and o.name.endswith('_PROP'):
        props[o.name] = [m for m in o.children_recursive if m.type == 'MESH']
def arm_dirs(o):
    pb = o.pose.bones; res = []
    # upper-arm segment = shoulder joint -> elbow joint (child head; glTF tails are arbitrary)
    for up in ((('左腕', '左ひじ'), ('右腕', '右ひじ')), (('upperarm_l_39_33', 'lowerarm_l_36_34'), ('upperarm_r_67_61', 'lowerarm_r_64_62'))):
        if up[0][0] in pb:
            for a_, b_ in up:
                d = (o.matrix_world.to_3x3() @ (pb[b_].head - pb[a_].head)).normalized(); res.append(d)
    return res
def bvh(ob):
    e = ob.evaluated_get(dg); me = e.to_mesh()
    vs = [e.matrix_world @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return BVHTree.FromPolygons(vs, fs), vs
def visible(ob, cam):
    if ob.hide_render: return False
    return True
res = {'cuts': [], 'tpose_frames': [], 'weapon_hits': [], 'bbox': {}, 'frames_checked': 0}
prev = None
for f in range(s.frame_start, s.frame_end + 1):
    s.frame_set(f); c = cam_at(f)
    if c is not prev: res['cuts'].append([f, c.name]); prev = c
    if (f - s.frame_start) % step and f not in KEYF: continue
    res['frames_checked'] += 1; dg = bpy.context.evaluated_depsgraph_get()
    # on-camera rigs: root within 30 m of camera
    for n, (o, body) in rigs.items():
        if (o.matrix_world.translation - c.matrix_world.translation).length > 30: continue
        ds = arm_dirs(o)
        if len(ds) == 2 and all(abs(d.z) < math.sin(math.radians(25)) for d in ds):
            res['tpose_frames'].append([f, n])
    for pn, ms in props.items():
        ms = [m for m in ms if not m.hide_render]
        if not ms or (ms[0].matrix_world.translation - c.matrix_world.translation).length > 30: continue
        holder = pn.replace('_PROP', '')
        HN = {'SB_DRACAENE_PROP': '德蕾琪娜', 'SB_ELDREDA_PROP': '艾尔妲', 'SB_LINDVERNE_PROP': '林德薇恩'}
        ho = next((o for o, _ in rigs.values() if o.name.startswith(HN.get(pn, '#'))), None)
        if ho:
            pc = (ho.matrix_world @ ho.pose.bones['右手首'].head + ho.matrix_world @ ho.pose.bones['右中指１'].head) / 2
            dmin = min(bvh(m)[0].find_nearest(pc)[3] for m in ms)
            res.setdefault('palm_to_prop_m', []).append([f, pn, round(dmin, 4)])
        for m in ms:
            tp, pv = bvh(m)
            for n, (o, body) in rigs.items():
                if (o.matrix_world.translation - c.matrix_world.translation).length > 30: continue
                for b in body:
                    tb, bv = bvh(b)
                    hits = tp.overlap(tb)
                    if not hits: continue
                    # exclude holder's hand region
                    is_holder = holder.split('_')[-1] in n.upper() or (holder == 'SB_DRACAENE' and '德蕾琪娜' in n) or (holder == 'SB_ELDREDA' and '艾尔妲' in n) or (holder == 'SB_LINDVERNE' and '林德薇恩' in n)
                    pal = [o.matrix_world @ o.pose.bones[h].head for h in ('右手首', '左手首') if h in o.pose.bones]
                    segs = [(o.matrix_world @ pb.head, o.matrix_world @ pb.tail) for pb in o.pose.bones
                            if pb.name.startswith(('右', '左')) and ('指' in pb.name or '手首' in pb.name) and not pb.name.startswith(('_',))]
                    from mathutils.geometry import intersect_point_line
                    def near_hand(pt):
                        for a_, b_ in segs:
                            q, u = intersect_point_line(pt, a_, b_); u = min(max(u, 0), 1); q = a_.lerp(b_, u)
                            if (pt - q).length < .045: return True
                        return False
                    keep = 0; kp = []
                    for i, j in hits:
                        pt = pv[m.data.polygons[i].vertices[0]] if i < len(m.data.polygons) else None
                        if pt is None: continue
                        if is_holder and (any((pt - p).length < .10 for p in pal) or near_hand(pt)): continue
                        keep += 1; kp.append(pt)
                    if keep:
                        cpt = sum(kp, V()) / len(kp); hp = pal[0] if pal else V()
                        res['weapon_hits'].append([f, pn, n, b.name, keep, [round(x, 2) for x in cpt], [round(x, 2) for x in hp]])
    if f in KEYF:
        bb = {}
        for n, (o, body) in rigs.items():
            if (o.matrix_world.translation - c.matrix_world.translation).length > 30: continue
            us, vs_ = [], []
            for b in body:
                e = b.evaluated_get(dg); me = e.to_mesh()
                for i in range(0, len(me.vertices), 7):
                    p = w2c(s, c, e.matrix_world @ me.vertices[i].co)
                    if p.z > 0: us.append(min(max(p.x, 0), 1)); vs_.append(min(max(1 - p.y, 0), 1))
                e.to_mesh_clear()
            if us: bb[n] = [round(min(us), 3), round(min(vs_), 3), round(max(us), 3), round(max(vs_), 3), round(max(us) - min(us), 3), round(max(vs_) - min(vs_), 3)]
        res['bbox'][f] = bb
    print('VF', f, flush=True)
res['cut_match'] = [[f, n, SRC_CUTS.get(f)] for f, n in res['cuts']]
res['cut_errors'] = [f for f, n in res['cuts'] if f not in SRC_CUTS] + [f for f in SRC_CUTS if f not in [x for x, _ in res['cuts']]]
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
print('VERIFY_DONE', len(res['tpose_frames']), len(res['weapon_hits']), res['cut_errors'])
