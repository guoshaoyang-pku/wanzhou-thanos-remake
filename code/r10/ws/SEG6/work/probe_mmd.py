import bpy
for o in bpy.data.objects:
    if o.type=='ARMATURE':
        n=[b.name for b in o.data.bones]; print('ARM',o.name,len(n)); print('B',[x for x in n if any(k in x for k in ['腕','ひじ','手首','指','頭','首','足','ひざ','センター','上半身','下半身','目','肩'])])
    if o.type=='MESH' and o.data.shape_keys: print('SK',o.name,[k.name for k in o.data.shape_keys.key_blocks][:80])
    if o.type=='MESH': print('M',o.name,o.hide_render,o.mmd_type if hasattr(o,'mmd_type') else '')
