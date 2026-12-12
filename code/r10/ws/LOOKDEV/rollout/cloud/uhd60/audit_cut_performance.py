import bpy,json
s=bpy.context.scene
names=['德蕾琪娜_mesh','林德薇恩_mesh','武器_mesh.001','SB_LINDVERNE','SEG2 LIND sword right grip driver']
out={}
for t in [851,851.5,852,852.5,953.5,954,954.5,955,955.5]:
 s.frame_set(int(t),subframe=t-int(t));bpy.context.view_layer.update()
 row={}
 for name in names:
  ob=s.objects[name]
  row[name]={'render':not ob.hide_render,'pos':[round(v,3) for v in ob.matrix_world.translation],'scale':round(ob.matrix_world.to_scale().x,3)}
 out[t]=row
print('CUT_REVIEW',json.dumps(out),flush=True)
