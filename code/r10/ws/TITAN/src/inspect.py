import bpy, json, pathlib
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parent.parent
bpy.ops.wm.read_factory_settings(use_empty=True)
for n in ('character','sword'):
 before=set(bpy.data.objects)
 bpy.ops.import_scene.gltf(filepath=str(W/'assets'/n/'scene.gltf'))
 objs=set(bpy.data.objects)-before
 for o in sorted(objs,key=lambda x:x.name):
  if o.type=='ARMATURE':
   print('ARM',o.name,'matrix',list(map(list,o.matrix_world)))
   for b in o.data.bones:
    print('B',b.name,b.parent.name if b.parent else '-',tuple(round(v,4) for v in o.matrix_world@b.head_local),tuple(round(v,4) for v in o.matrix_world@b.tail_local))
  if o.type=='MESH':
   pts=[o.matrix_world@v.co for v in o.data.vertices]
   print('M',o.name,len(pts),'bbox',[(round(min(v[k] for v in pts),4),round(max(v[k] for v in pts),4)) for k in range(3)],'mats',[m.name for m in o.data.materials],'groups',len(o.vertex_groups),'keys',list(o.data.shape_keys.key_blocks.keys()) if o.data.shape_keys else [])
 print('END',n,flush=True)
