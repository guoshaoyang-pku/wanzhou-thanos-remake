import bpy
s=bpy.context.scene
for o in s.objects:
    if o.name.startswith('FATHER.') and o.type=='MESH':
        print('M',o.name,[ (m.type, m.object.name if getattr(m,'object',None) else None, m.object.library is not None if getattr(m,'object',None) else None) for m in o.modifiers], o.parent.name if o.parent else None, o.hide_render)
b=s.objects.get('FATHER.body')
for f in (3060,3300):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); e=b.evaluated_get(dg); me=e.to_mesh()
    xs=[ (e.matrix_world@v.co) for v in me.vertices]
    print('F',f,'maxz',round(max(p.z for p in xs),2),'minx',round(min(p.x for p in xs),2), 'miny', round(min(p.y for p in xs),2)); e.to_mesh_clear()
