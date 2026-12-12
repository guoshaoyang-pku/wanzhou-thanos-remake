import bpy
s=bpy.context.scene; nt=s.node_tree
def iv(i):
    try:
        v=i.default_value; return tuple(round(x,3) for x in v) if hasattr(v,'__len__') else round(v,3)
    except Exception: return '?'
for n in nt.nodes:
    if n.name.startswith('EPIC_') and n.name not in ('EPIC_cdl','EPIC_in'): continue
    print('DUMP',n.name,n.type,getattr(n,'glare_type',''),[(i.name,iv(i),i.is_linked) for i in n.inputs][:8], [ (l.from_node.name) for i in n.inputs for l in i.links])
    if n.type=='GROUP':
        for m in n.node_tree.nodes: print('DUMP   ',m.name,m.type,[(i.name,iv(i)) for i in m.inputs if not i.is_linked][:6])
for m in ('SEG5 ring white','SEG5 ring blue-white','SEG5 energy pink vein'):
    mt=bpy.data.materials[m]; p=mt.node_tree.nodes['Principled BSDF']
    print('DUMP mat',m,iv(p.inputs['Base Color']),iv(p.inputs['Emission Color']),iv(p.inputs['Emission Strength']),p.inputs['Emission Color'].is_linked,[o.name for o in bpy.data.objects if o.type=='MESH' and mt.name in [x.name for x in o.data.materials if x]])
print('DUMP scenes',[x.name for x in bpy.data.scenes], s.camera.name)
