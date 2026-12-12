import bpy
s=bpy.context.scene
print('DUMP scene',s.name,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure,s.view_settings.gamma,s.view_settings.use_curve_mapping)
w=s.world; print('DUMP world',w and w.name)
if w and w.use_nodes:
    for n in w.node_tree.nodes:
        print('DUMP wn',n.name,n.type,[(i.name,tuple(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) for i in n.inputs if hasattr(i,'default_value') and not i.is_linked][:6])
for o in s.objects:
    if o.type=='LIGHT': print('DUMP light',o.name,o.data.type,round(o.data.energy,3),tuple(round(c,2) for c in o.data.color),getattr(o.data,'volume_factor',None))
for o in s.objects:
    if o.type=='MESH' and any(m and m.use_nodes and any(n.type in('PRINCIPLED_VOLUME','VOLUME_SCATTER','VOLUME_ABSORPTION') for n in m.node_tree.nodes) for m in o.data.materials): print('DUMP vol',o.name,o.hide_render)
for m in bpy.data.materials:
    if m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type=='EMISSION' or (n.type=='BSDF_PRINCIPLED' and not n.inputs['Emission Strength'].is_linked and n.inputs['Emission Strength'].default_value>0.5):
                print('DUMP emit',m.name,n.name,n.type, n.inputs['Strength'].default_value if n.type=='EMISSION' else n.inputs['Emission Strength'].default_value, m.users)
nt=s.node_tree
print('DUMP comp',[n.name for n in nt.nodes if not n.name.startswith('EPIC_')])
