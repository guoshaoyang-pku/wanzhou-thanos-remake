import bpy,mathutils
from mathutils import Vector
s=bpy.context.scene
print('RANGE',s.frame_start,s.frame_end,s.camera.name,s.world.name if s.world else None,s.view_settings.view_transform,s.eevee.shadow_ray_count)
print('MARKERS',[(m.frame,m.camera.name if m.camera else None) for m in sorted(s.timeline_markers,key=lambda m:m.frame)])
for c in s.collection.children_recursive: print('COL',c.name,len(c.objects),c.hide_render)
skip=('SUNBRINGER','R3 linked')
for o in sorted(s.objects,key=lambda o:o.name):
  cols=[c.name for c in o.users_collection]
  if any(any(k in c for k in skip) for c in cols): continue
  if o.library or o.override_library: continue
  if o.type in('MESH','LIGHT','CURVE') or o.type=='CAMERA':
    bb=[o.matrix_world@Vector(c) for c in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation]
    print('OBJ',o.type,repr(o.name),'hr',o.hide_render,'anim',bool(o.animation_data and o.animation_data.action),cols[:1],[round(min(v[i] for v in bb),1) for i in range(3)],[round(max(v[i] for v in bb),1) for i in range(3)],(o.data.type,o.data.energy) if o.type=='LIGHT' else '',[m.name for m in o.data.materials][:2] if o.type=='MESH' else '', o.data.users if o.data else '')
if s.node_tree:
  for n in s.node_tree.nodes: print('COMP',n.name,n.bl_idname,[l.from_node.name for i in n.inputs for l in i.links])
def ray(u,v):
  cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
  return tuple(round(x,2) for x in (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized())
ms=sorted([m.frame for m in s.timeline_markers if m.camera])+[s.frame_end+1]
for a,b in zip(ms,ms[1:]):
  for f in (a,(a+b)//2,b-1):
    s.frame_set(f);c=s.camera;print('CAM',f,c.name,tuple(round(x,2) for x in c.matrix_world.translation),round(c.data.lens,1),c.data.clip_end,'C',ray(.5,.5),'TL',ray(0,1),'TR',ray(1,1))
