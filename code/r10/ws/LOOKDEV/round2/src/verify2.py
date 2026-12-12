# Blender -b IN.blend --python verify_untouched.py -- FRAME
# Applies A then B twice (idempotency) and checks: mesh topology, actions/keys, camera matrices, and
# that no non-character object/material changed. Prints VERIFY {...}.
import bpy, sys, os, json, hashlib
frame = int(sys.argv[sys.argv.index('--') + 1])
sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../src')))
import npr_heroines, epic_grade, epic_light
s = bpy.context.scene


def snap():
    h = hashlib.sha256(); topo = {}
    for me in bpy.data.meshes:
        if me.library: continue
        v = [0.0] * (len(me.vertices) * 3); me.vertices.foreach_get('co', v)
        lv = [0] * len(me.loops); me.loops.foreach_get('vertex_index', lv)
        topo[me.name] = hashlib.sha256((str(len(me.vertices)) + str(lv) + str([round(x, 5) for x in v])).encode()).hexdigest()[:12]
    acts = {}
    for a in bpy.data.actions:
        try: fcs = [fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        except Exception: fcs = list(a.fcurves)
        acts[a.name] = hashlib.sha256(str([(fc.data_path, fc.array_index, [tuple(k.co) for k in fc.keyframe_points]) for fc in fcs]).encode()).hexdigest()[:12]
    cams = {}
    for f in (s.frame_start, frame, s.frame_end):
        s.frame_set(f); cams[f] = (s.camera.name, [round(x, 6) for row in s.camera.matrix_world for x in row], round(s.camera.data.lens, 4))
    chars = {o.name for o in s.objects if npr_heroines.is_character_mesh(o)}
    others = {}
    for o in s.objects:
        if o.name in chars or o.name.startswith(('NPR_', 'EPIC_')): continue
        if o.type == 'CAMERA': others[o.name] = ('CAMERA', o.data.lens, o.data.shift_x, o.data.shift_y); continue
        others[o.name] = (o.type, [m.name for m in getattr(o.data, 'materials', [])] if o.type == 'MESH' else [], [m.type for m in o.modifiers])
    mats = {}
    for m in bpy.data.materials:
        if m.library or m.name.startswith(('NPR_', 'EPIC_')) or not m.use_nodes: continue
        mats[m.name] = hashlib.sha256(str(sorted((l.from_node.name, l.to_node.name, l.to_socket.identifier) for l in m.node_tree.links)).encode()).hexdigest()[:10]
    return dict(topo=topo, acts=acts, cams=cams, others=others, mats=mats, chars=sorted(chars))


a = snap()
r1 = npr_heroines.apply(s, calib_frames=[frame]); epic_light.apply(s, frames=[frame]); epic_grade.apply(s, calib_frames=[frame], ghosts=1.0)
n_nodes_1 = len(s.node_tree.nodes); n_mods_1 = {o: len(bpy.data.objects[o].modifiers) for o in a['chars']}
r2 = npr_heroines.apply(s, calib_frames=[frame]); epic_light.apply(s, frames=[frame]); epic_grade.apply(s, calib_frames=[frame], ghosts=1.0)
n_nodes_2 = len(s.node_tree.nodes); n_mods_2 = {o: len(bpy.data.objects[o].modifiers) for o in a['chars']}
b = snap()
changed_mats = sorted(k for k in a['mats'] if a['mats'][k] != b['mats'].get(k))
char_mats = set()
for o in a['chars']:
    char_mats |= {m.name for m in bpy.data.objects[o].data.materials if m}
res = dict(chars=a['chars'], topology_same=all(b['topo'].get(k) == v for k, v in a['topo'].items()), new_meshes=sorted(set(b['topo']) - set(a['topo'])), actions_same=a['acts'] == b['acts'], cameras_same=a['cams'] == b['cams'],
           non_char_objects_same=a['others'] == b['others'],
           changed_materials_outside_characters=[m for m in changed_mats if m not in char_mats],
           changed_character_materials=len([m for m in changed_mats if m in char_mats]),
           idempotent_comp_nodes=(n_nodes_1, n_nodes_2), idempotent_modifiers=n_mods_1 == n_mods_2,
           slots_after=[len(bpy.data.objects[o].data.materials) for o in a['chars']])
res['rim_after_two_runs'] = bpy.data.node_groups['NPR_CTRL'].nodes['Rim'].outputs[0].default_value; res['epic_objects'] = sorted(o.name for o in s.objects if o.name.startswith(('EPIC_', 'NPR_')))
print('VERIFY ' + json.dumps(res, ensure_ascii=False))
