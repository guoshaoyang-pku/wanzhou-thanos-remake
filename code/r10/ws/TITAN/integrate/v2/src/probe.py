import bpy,pathlib,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
W=pathlib.Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(W.parent/'A4_titan.blend'))
s=bpy.context.scene;c=s.camera;a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
for o in bpy.data.objects:
 if o.name.startswith('TITAN.') or o.parent==sw:
  if o.type=='MESH':
   if o.parent==sw:
    print('SWORD',o.name,[(round(min(v.co[i] for v in o.data.vertices),3),round(max(v.co[i] for v in o.data.vertices),3)) for i in range(3)],'matrix',tuple(o.matrix_local.translation))
   else:print('MESH',o.name,[m.name if m else None for m in o.data.materials])
for m in set(m for o in bpy.data.objects if o.name.startswith('TITAN.') and o.type=='MESH' for m in o.data.materials if m):
 print('MAT',m.name)
 for n in m.node_tree.nodes:
  if n.type=='BSDF_PRINCIPLED':
   print('BSDF',[(k.name,list(k.default_value) if k.type in ('RGBA','VECTOR') else k.default_value if k.type=='VALUE' else '-',k.is_linked) for k in n.inputs if k.name in ('Base Color','Metallic','Roughness','Specular IOR Level','Anisotropic','Subsurface Weight','Subsurface Radius','Subsurface Scale')])
  elif n.type in ('MIX_RGB','MATH','HUE_SAT','RGB','TEX_IMAGE'):print('NODE',n.name,n.type,[(p.name,list(p.default_value) if p.type=='RGBA' else p.default_value if p.type=='VALUE' else '-') for p in n.inputs if not p.is_linked])
for f in (35,42,50,71,103):
 s.frame_set(f);bpy.context.view_layer.update()
 def uv(p):
  v=world_to_camera_view(s,c,p);return (round(v.x,3),round(1-v.y,3))
 q=sw.matrix_world
 print('POSE',f,'root',tuple(root.scale),tuple(root.location),'cam',tuple(c.matrix_world.translation),'grip',uv(q.translation),'tip+',uv(q@Vector((0,1.95,0))),'tip-',uv(q@Vector((0,-1.95,0))),'swordaxes',[[round(x,3) for x in q.to_3x3().col[i].normalized()] for i in range(3)])
 for n in ('upperarm_r','hand_r','head'):
  b=next(x for x in a.pose.bones if x.name.startswith(n+'_'));print(n,uv(a.matrix_world@b.head),tuple(round(x,2) for x in b.head))
