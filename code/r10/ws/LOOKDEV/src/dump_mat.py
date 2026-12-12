import bpy,sys
names=sys.argv[sys.argv.index('--')+1].split(',')
for nm in names:
    m=bpy.data.materials.get(nm)
    if not m: print('NOMAT',nm); continue
    print('=== MAT',nm,'users',m.users,m.blend_method,getattr(m,'surface_render_method',None),'backface',m.use_backface_culling)
    for n in m.node_tree.nodes:
        extra=''
        if n.type=='GROUP': extra=n.node_tree.name+' inputs:'+str([(i.name, (tuple(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value) if hasattr(i,'default_value') and not i.is_linked else 'L') for i in n.inputs])
        if n.type=='TEX_IMAGE': extra=(n.image.name if n.image else None, n.image.filepath if n.image else '', n.interpolation)
        print('  N',n.type,n.name,extra)
    for l in m.node_tree.links: print('  L',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
g=bpy.data.node_groups.get('MMDShaderDev')
if g:
    print('GROUP MMDShaderDev nodes',[(n.type,n.name) for n in g.nodes])
    for l in g.links: print('  GL',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
print('GROUPS',[x.name for x in bpy.data.node_groups])
