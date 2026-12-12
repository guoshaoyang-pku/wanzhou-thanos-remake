import bpy
s=bpy.context.scene; a=s.objects['FATHER_RIG']; b=s.objects['FATHER.body']
gi={g.name:g.index for g in b.vertex_groups}
for f in (3060,3300):
    s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); e=b.evaluated_get(dg); me=e.to_mesh()
    for gn in ('hand_r_61_63','lowerarm_r_64_62','hand_l_33_35'):
        ids=[v.index for v in b.data.vertices if any(g.group==gi[gn] and g.weight>.5 for g in v.groups)]
        if not ids: print(f,gn,'none'); continue
        c=sum(((e.matrix_world@me.vertices[i].co) for i in ids), __import__('mathutils').Vector())/len(ids)
        bh=a.matrix_world@a.pose.bones[gn].head
        print(f,gn,len(ids),'meshc',[round(x,2) for x in c],'bone',[round(x,2) for x in bh])
    e.to_mesh_clear()
