import bpy
from mathutils import Vector as V
s=bpy.context.scene; a=bpy.data.objects['TITAN_RIG']
s.frame_set(s.frame_current)
print('FRAME',s.frame_current, 'anim', a.animation_data.action.name if a.animation_data and a.animation_data.action else None)
for n in ['pelvis_118_14','spine_05_99_31','neck_01_98_88','head_96_90','R_eye_89_110','L_eye_92_113','C_jaw_86_104','hand_r_61_63','hand_l_33_35','upperarm_r_67_61','foot_l_107_122','middle_03_r_45_71','thumb_03_r_57_82']:
    b=a.pose.bones[n]; print('BONE',n,tuple(round(x,3) for x in a.matrix_world@b.head),tuple(round(x,3) for x in a.matrix_world@b.tail))
for o in ['TITAN.face','TITAN.body','TITAN.left_bare_forearm']:
    ob=bpy.data.objects[o]; print('MATS',o,[m.name for m in ob.data.materials], [ (round(min(v[i] for v in [ob.matrix_world@V(c) for c in ob.bound_box]),2),round(max(v[i] for v in [ob.matrix_world@V(c) for c in ob.bound_box]),2)) for i in range(3)])
    print('VG',o,len(ob.vertex_groups))
for m in bpy.data.materials:
    if m.node_tree: print('NODES',m.name,[(n.type,n.name) for n in m.node_tree.nodes][:12])
print('ROOTLOC',tuple(bpy.data.objects['TITAN_ROOT'].location),tuple(bpy.data.objects['TITAN_ROOT'].scale), tuple(bpy.data.objects['TITAN_ROOT'].rotation_euler))
