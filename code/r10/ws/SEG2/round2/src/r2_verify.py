"""Reopen SEG2-r2.blend and measure every frame 730-989: cuts (marker camera), Titan own blade/body,
cross-character intersections, contacts, projected subject boxes, arm angles (T-pose guard).
Blender -b SEG2-r2.blend --python src/r2_verify.py"""
import bpy, math, json
import numpy as np
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
R2 = Path(__file__).resolve().parents[1]; SEG = R2.parent
s = bpy.context.scene; O = bpy.data.objects
D = json.loads((SEG / 'witness/bake.json').read_text())
ov = {o.override_library.reference.name: o for o in s.objects if o.override_library}
a = ov['TITAN_RIG']; r = ov['TITAN_ROOT']; sw = ov['TITAN_SWORD_GRIP']
body = [o for o in r.children_recursive if o.type == 'MESH' and o.name.startswith('TITAN.') and not o.hide_render]
sword = [o for o in sw.children_recursive if o.type == 'MESH' and not o.hide_render]; steel = [o for o in sword if 'Sable' in o.name or 'Cobertor' in o.name]
hm = O['林德薇恩_mesh']; hw = O['武器_mesh.001']; hp = O['SB_LINDVERNE_PROP']; dm = O['德蕾琪娜_mesh']; da = O['德蕾琪娜_arm']; ha = O['林德薇恩_arm']; paper = O['R2 paper']
P = Path.home() / 'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
hb = {k: ha.pose.bones[v['bone']] for k, v in json.loads((P / 'lindverne/axes.json').read_text())['axes'].items()}
db = {k: da.pose.bones[v['bone']] for k, v in json.loads((P / 'dracaene/axes.json').read_text())['axes'].items()}
def tb(n): return next(p for p in a.pose.bones if p.name == n or p.name.startswith(n + '_'))
dg = lambda: bpy.context.evaluated_depsgraph_get()
def pts(o):
    e = o.evaluated_get(dg()); n = len(e.data.vertices); co = np.empty(n * 3, np.float32); e.data.vertices.foreach_get('co', co)
    mw = np.array(e.matrix_world); c = co.reshape(-1, 3); return c @ mw[:3, :3].T + mw[:3, 3]
def tree(obs):
    if not isinstance(obs, (list, tuple)): obs = [obs]
    v = []; t = []
    for o in obs:
        e = o.evaluated_get(dg()); m = e.data; m.calc_loop_triangles(); off = len(v); v.extend(e.matrix_world @ p.co for p in m.vertices); t.extend(tuple(off + i for i in q.vertices) for q in m.loop_triangles)
    return v, BVHTree.FromPolygons(v, t, all_triangles=True)
def box(obs, step=7):
    c = s.camera; arr = np.concatenate([pts(o)[::step] for o in obs])
    p = [world_to_camera_view(s, c, V(x)) for x in arr]; p = [(q.x, 1 - q.y) for q in p if q.z > .03]
    if not p: return None
    xs = np.clip(np.array([q[0] for q in p]), 0, 1); ys = np.clip(np.array([q[1] for q in p]), 0, 1)
    x0, x1 = np.quantile(xs, [.005, .995]); y0, y1 = np.quantile(ys, [.005, .995])
    if x1 - x0 < .002 or y1 - y0 < .002: return None
    return [round(float(x), 4) for x in ((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0)]
def abd(ar, u, e):
    w = ar.matrix_world @ u.head; x = ar.matrix_world @ e.head; v = (x - w).normalized(); return math.degrees(math.acos(max(-1, min(1, v.dot(V((0, 0, -1)))))))
markers = sorted((m.frame, m.camera.name) for m in s.timeline_markers if m.camera)
rows = []
for f in range(730, 990):
    s.frame_set(f); bpy.context.view_layer.update()
    bv, bt = tree(body); sv, st = tree(steel); wv, wt = tree(sword)
    row = {'f': f, 'cam': s.camera.name, 'lens': round(s.camera.data.lens, 2), 'own': len(st.overlap(bt)), 'titan_box': box(body + sword), 'titan_arm_deg': [round(abd(a, tb('upperarm_' + k), tb('lowerarm_' + k)), 1) for k in 'lr']}
    em = bpy.data.materials['Sable R2'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value; row['glow'] = round(em, 2)
    if not hm.hide_render:
        hv_, ht = tree(hm); xv, xt = tree(hw); tip = xv[D['tip_index']]
        row.update({'hero_box': box([hm, hw]), 'gap_tip_titan_steel': round(st.find_nearest(tip)[3], 4), 'hero_vs_titan': len(ht.overlap(bt)), 'hero_sword_vs_titan_body': len(xt.overlap(bt)),
                    'hero_body_vs_titan_sword': len(ht.overlap(wt)), 'sword_vs_sword': len(xt.overlap(wt)), 'hero_arm_deg': [round(abd(ha, hb['upper_arm.' + k], hb['forearm.' + k]), 1) for k in 'LR'], 'hero_min_z': round(min(p.z for p in hv_), 4)})
    if not dm.hide_render:
        dv, dt = tree(dm); row.update({'drac_box': box([dm]), 'drac_vs_titan': len(dt.overlap(bt)), 'drac_vs_titan_sword': len(dt.overlap(wt)), 'drac_arm_deg': [round(abd(da, db['upper_arm.' + k], db['forearm.' + k]), 1) for k in 'LR'],
                    'drac_face_dot_cam': round(((s.camera.matrix_world.translation - O['SB_DRACAENE'].matrix_world.translation).normalized()).dot(O['SB_DRACAENE'].matrix_world.to_quaternion() @ V((0, -1, 0))), 3)})
    if not paper.hide_render:
        pv, pt = tree(paper); hl = a.matrix_world @ tb('hand_l').head; row.update({'paper_box': box([paper], 1), 'paper_hand_dist': round(min((V(x) - hl).length for x in pv), 4), 'paper_vs_titan_body_pairs': len(pt.overlap(bt))})
    row['titan_min_z'] = round(min(p.z for p in bv), 4)
    rows.append(row)
    if f % 15 == 0: print('QA', f, row['cam'], 'own', row['own'], 'glow', row['glow'], flush=True)
SH = [('S20', 730, 761), ('S21', 761, 779), ('S22', 779, 796), ('S23', 796, 836), ('S24', 836, 852), ('S25', 852, 955), ('B00', 955, 990)]
summ = {'markers': markers, 'cuts_observed': [x['f'] for i, x in enumerate(rows) if i and x['cam'] != rows[i - 1]['cam']]}
for n, a0, b0 in SH:
    q = [x for x in rows if a0 <= x['f'] < b0]; own = [x['f'] for x in q if x['own'] > 0]
    summ[n] = {'frames': len(q), 'own_frames': len(own), 'own_pct': round(100 * len(own) / len(q), 1), 'own_list': own}
    for k in ['hero_vs_titan', 'hero_sword_vs_titan_body', 'hero_body_vs_titan_sword', 'sword_vs_sword', 'drac_vs_titan', 'drac_vs_titan_sword']:
        summ[n][k] = [x['f'] for x in q if x.get(k, 0) > 0]
    arms = [d for x in q for key in ('titan_arm_deg', 'hero_arm_deg', 'drac_arm_deg') for d in x.get(key, [])]
    summ[n]['max_arm_abduction_deg'] = max(arms) if arms else None
summ['contacts'] = {f: rows[f - 730].get('gap_tip_titan_steel') for f in D['contacts'] + [843]}
(R2 / 'witness/verify_r2.json').write_text(json.dumps({'summary': summ, 'rows': rows}, indent=1))
print('SUMMARY', json.dumps(summ), flush=True)
