import bpy
s = bpy.context.scene
vs = s.view_settings
print('INS view', vs.view_transform, vs.look, vs.exposure, vs.gamma, 'eevee vol', getattr(s.eevee, 'volumetric_end', None))
w = s.world
if w and w.node_tree:
    for n in w.node_tree.nodes:
        vals = {i.name: (tuple(i.default_value) if hasattr(i.default_value, '__len__') else i.default_value)
                for i in n.inputs if hasattr(i, 'default_value') and not i.is_linked}
        print('INS world', n.type, n.name, vals)
for o in s.objects:
    if o.type == 'LIGHT':
        d = o.data
        print('INS light', o.name, d.type, round(d.energy, 3), tuple(round(c, 2) for c in d.color), 'hide', o.hide_render,
              'animated', bool(d.animation_data and d.animation_data.action))
    elif o.type == 'MESH' and not o.hide_render:
        for m in o.data.materials:
            if m and m.node_tree and any(n.type in ('PRINCIPLED_VOLUME', 'VOLUME_SCATTER', 'VOLUME_ABSORPTION') for n in m.node_tree.nodes):
                print('INS volume', o.name, m.name, tuple(round(x, 1) for x in o.dimensions))
nt = s.node_tree
if nt:
    print('INS comp', [(n.type, n.name) for n in nt.nodes if not n.name.startswith('EPIC_')])
