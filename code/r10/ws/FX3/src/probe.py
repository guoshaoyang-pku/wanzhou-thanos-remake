import bpy, json
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as w2c
s = bpy.context.scene
O = bpy.data.objects
def uv(p):
    c = w2c(s, s.camera, V(p)); return [round(c.x, 3), round(1 - c.y, 3), round(c.z, 2)]
def bone(arm, name):
    a = O[arm]; return a.matrix_world @ a.pose.bones[name].head
EP = O['SEG3_Eprop_武器_mesh.001']; LP = O['SEG3_Lprop_武器_mesh.001']
def ext(o):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh()
    vs = [o.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear(); return vs
for f in [1384, 1392, 1394, 1398, 1402, 1406, 1409, 1412, 1464, 1465, 1466, 1570, 1573, 1575, 1578, 1583, 1584, 1586, 1590, 1595, 1596, 1599, 1603, 1610, 1617, 1630, 1644, 1647, 1660, 1690, 1720, 1750, 1762, 1770, 1782, 1800, 1837, 1842, 1846, 1850, 1860]:
    s.frame_set(f)
    cam = s.camera; mw = cam.matrix_world
    d = {'cam': cam.name, 'loc': [round(x, 2) for x in mw.translation], 'fwd': [round(x, 2) for x in (mw.to_3x3() @ V((0, 0, -1)))],
         'right': [round(x, 2) for x in (mw.to_3x3() @ V((1, 0, 0)))], 'lens': round(cam.data.lens, 1)}
    T = O['TITAN_ROOT'].matrix_world.translation; d['titan'] = [round(x, 2) for x in T]; d['titan_uv'] = uv(T + V((0, 0, 1.5)))
    try:
        h = bone('TITAN_RIG', 'head'); d['thead_uv'] = uv(h); d['thead'] = [round(x, 2) for x in h]
    except Exception as e: d['err'] = str(e)
    imp = O['SEG3 actual impact point'].matrix_world.translation; d['impact'] = [round(x, 3) for x in imp]; d['impact_uv'] = uv(imp)
    ev = ext(EP); zs = sorted(ev, key=lambda p: p.z)
    eb = O['SEG3_E_艾尔妲_arm']; hand = eb.matrix_world @ eb.pose.bones['右手首'].head
    d['E_hand'] = [round(x, 2) for x in hand]; d['E_hand_uv'] = uv(hand)
    lv = ext(LP); c = sum(lv, V()) / len(lv); d['L_w_center'] = [round(x, 2) for x in c]; d['L_uv'] = uv(c)
    M = O['SEG3 giant star spear']; d['magic'] = [round(x, 2) for x in M.matrix_world.translation]; d['magic_hide'] = M.hide_render
    d['magic_axis'] = [round(x, 2) for x in (M.matrix_world.to_3x3() @ V((0, 0, -1))).normalized()]; d['magic_uv'] = uv(M.matrix_world @ V((0, 0, -1.3)))
    for n in ['SEG3 spatial shock ring 0', 'SEG3 spatial shock ring 1']:
        o = O[n]; d[n[-6:]] = [[round(x, 2) for x in o.matrix_world.translation], round(o.scale.x, 2), o.hide_render, uv(o.matrix_world.translation)]
    print('PROBE', f, json.dumps(d, ensure_ascii=False))
# spear local bbox
M = O['SEG3 giant star spear']; zs = [v.co.z for v in M.data.vertices]; xs = [v.co.x for v in M.data.vertices]; ys = [v.co.y for v in M.data.vertices]
print('MAGIC_BBOX', min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), len(M.data.vertices), [m.name for m in M.data.materials], tuple(M.scale))
EPm = O['SEG3_Eprop_武器_mesh.001']; print('EPROP_mats', [m.name for m in EPm.data.materials], len(EPm.data.vertices))
