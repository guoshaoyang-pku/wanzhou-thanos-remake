import bpy, pathlib, json
from collections import Counter,defaultdict
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parents[2]
bpy.ops.wm.open_mainfile(filepath=str(W/'TITAN_rigged.blend'))
a=bpy.data.objects['TITAN_RIG']
o=bpy.data.objects['TITAN.body']; h=bpy.data.objects['TITAN.gauntlet']
a.data.pose_position='REST';bpy.context.view_layer.update()
print('arm world',a.matrix_world,'mesh',o.matrix_world)
for p in a.data.bones:
 if any(t in p.name.lower() for t in ('hand_','index_','middle_','ring_','pinky_','thumb_','weapon_','clavicle_','upperarm_','lowerarm_','spine_','pelvis','thigh_','calf_','foot_','neck_','head_')):
  print(p.name,'head',tuple(round(x,3) for x in p.head_local),'tail',tuple(round(x,3) for x in p.tail_local),'parent',p.parent.name if p.parent else '-')
for obj in [o,h]:
 print('mesh',obj.name,'materials',[m.name for m in obj.data.materials])
 for m in obj.data.materials:
  print('MAT',m.name,[(n.name,n.type,getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes])
 c=defaultdict(list)
 for v in obj.data.vertices:
  if v.groups:
   g=max(v.groups,key=lambda x:x.weight);c[obj.vertex_groups[g.group].name].append(obj.matrix_world@v.co)
 for n,l in sorted(c.items()):
  if any(t in n for t in ('hand_','index_','middle_','ring_','pinky_','thumb_','weapon_','clavicle_','upperarm_','lowerarm_')):
   print(obj.name,n,len(l), 'bounds', tuple(round(min(v[i] for v in l),3) for i in range(3)),tuple(round(max(v[i] for v in l),3) for i in range(3)))
for obj in bpy.data.objects:
 if obj.type=='MESH' and obj.parent and obj.parent.name=='TITAN_SWORD_GRIP':
  vs=[v.co for v in obj.data.vertices]
  print('sword',obj.name,len(vs),tuple(round(min(v[i] for v in vs),4) for i in range(3)),tuple(round(max(v[i] for v in vs),4) for i in range(3)))
