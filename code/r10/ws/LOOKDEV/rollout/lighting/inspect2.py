import bpy
def dump(o):
  for m in o.data.materials:
    if not m or not m.node_tree: continue
    print(' MAT',o.name,'->',m.name)
    for n in m.node_tree.nodes:
      vals=[]
      for i in n.inputs:
        if i.is_linked or not hasattr(i,'default_value'): continue
        v=i.default_value
        try: v=tuple(round(x,3) for x in v)
        except TypeError: v=round(v,4) if isinstance(v,float) else v
        vals.append((i.name,v))
      print('   N',n.type,repr(n.name),vals[:8])
for nm in ['ENV14 distant feathered dust air','ENV14 warm light bank','ENV14 storm sky at y85','ENV14 dark rising smoke 0','TITAN.shell.Chest','TITAN.face','EPIC_fog_box']:
  o=bpy.data.objects.get(nm); dump(o)
for nm in ['ENV14 large gold rim','ENV14 high soft left edge','ENV14 directional sun from upper left','ENV14 muted camera-side bounce','EPIC_backsun']:
  o=bpy.data.objects[nm]; print('L',nm,tuple(round(x,2) for x in o.location),tuple(round(x,2) for x in o.rotation_euler), getattr(o.data,'size',None), o.data.animation_data is not None)
c=bpy.context.scene.camera; print('CAM',c.name,tuple(round(x,2) for x in c.location), c.data.lens)
