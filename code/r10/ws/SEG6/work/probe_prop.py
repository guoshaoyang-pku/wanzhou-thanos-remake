import bpy,numpy as np
from mathutils import Vector as V
for o in bpy.data.objects:
    print('O',o.name,o.type,o.parent.name if o.parent else '',[round(x,3) for x in o.matrix_world.translation],o.hide_render, o.hide_get() if o.name in bpy.context.view_layer.objects else '-')
    if o.type=='MESH' and o.data.vertices:
        P=np.array([o.matrix_world@v.co for v in o.data.vertices])
        mn,mx=P.min(0),P.max(0); c=P-P.mean(0); u,s,vt=np.linalg.svd(c[::max(1,len(c)//4000)],full_matrices=False)
        ax=vt[0]; t=c@ax
        h=np.histogram(t,12)[0]
        print('  M',len(P),'min',mn.round(3),'max',mx.round(3),'axis',ax.round(3),'len',round(t.max()-t.min(),3),'hist',h.tolist(), 'mean',P.mean(0).round(3))
