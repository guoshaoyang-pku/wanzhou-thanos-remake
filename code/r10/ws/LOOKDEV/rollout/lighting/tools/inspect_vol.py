import bpy
s = bpy.context.scene
def dump(nt, tag):
    for n in nt.nodes:
        vals = {}
        for i, inp in enumerate(n.inputs):
            if inp.is_linked or not hasattr(inp, 'default_value'): continue
            v = inp.default_value
            vals[f'{i}:{inp.name}'] = tuple(round(x, 4) for x in v) if hasattr(v, '__len__') else round(v, 5) if isinstance(v, float) else v
        extra = ''
        if n.type == 'VALTORGB':
            extra = ' ramp=' + str([(round(e.position, 3), tuple(round(c, 3) for c in e.color)) for e in n.color_ramp.elements])
        if n.type == 'VALUE': extra = f' value={n.outputs[0].default_value:.4f}'
        links = [f'{l.from_node.name}->{l.to_socket.name}' for l in nt.links if l.to_node == n]
        print(f'INS {tag} [{n.type}] {n.name!r} {vals}{extra} <- {links}')
    an = nt.animation_data
    if an and an.action:
        try: fcs = [fc for l in an.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
        except Exception: fcs = list(an.action.fcurves)
        for fc in fcs: print(f'INS {tag} ANIM {fc.data_path} keys={[(round(k.co[0]), round(k.co[1], 3)) for k in fc.keyframe_points][:12]}')
for o in s.objects:
    if o.type == 'MESH' and not o.hide_render and ('dust' in o.name.lower() or 'aerial' in o.name.lower()):
        print('INS OBJ', o.name, [m.name for m in o.data.materials])
        for m in o.data.materials: dump(m.node_tree, 'MAT ' + m.name)
dump(s.world.node_tree, 'WORLD ' + s.world.name)
