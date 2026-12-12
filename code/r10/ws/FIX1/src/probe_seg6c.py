import bpy
O = bpy.data.objects
for pa, ca, root in [('武器_arm.001', '艾尔妲_arm', 'SB_ELDREDA_PROP'), ('武器_arm', '德蕾琪娜_arm', 'SB_DRACAENE_PROP'), ('武器_arm.002', '林德薇恩_arm', 'SB_LINDVERNE_PROP')]:
    a = O[pa]; r = O[root]
    print('PA', pa, 'parent', a.parent.name, 'local', tuple(a.matrix_local.translation), [b.name for b in a.data.bones][:80])
    M = r.matrix_world.inverted() @ a.matrix_world
    for b in a.data.bones:
        if any(k in b.name for k in ('右手首', 'Prop', '右ひじ', '全ての親', 'センター', 'Wp')):
            print('   B', b.name, 'head(prop)', tuple(round(x, 3) for x in (M @ b.head_local)), 'tail', tuple(round(x, 3) for x in (M @ b.tail_local)), 'parent', b.parent and b.parent.name)
    c = O[ca]; cr = c.parent
    Mc = cr.matrix_world.inverted() @ c.matrix_world
    for n in ('右手首', '右ひじ', '右腕', '右中指１'):
        b = c.data.bones.get(n)
        if b: print('   C', ca, n, 'rest head(root)', tuple(round(x, 3) for x in (Mc @ b.head_local)))
    vg = O[[m for m in [o.name for o in a.children] if True][0]].vertex_groups if a.children else None
    print('   VG', [g.name for g in vg][:30] if vg else None)
