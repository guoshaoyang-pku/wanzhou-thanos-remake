import bpy,pathlib,json,collections
from mathutils.bvhtree import BVHTree
W=pathlib.Path(__file__).resolve().parents[1]
for case in ('A1','rig','A4'):
 bpy.ops.wm.open_mainfile(filepath=str(W/'backup'/f'{case}.blend'))
 s=bpy.context.scene;s.frame_set(61 if case=='A1' else (50 if case=='A4' else 1));bpy.context.view_layer.update()
 print('CASE',case,'engine',s.render.engine,'spp',s.eevee.taa_render_samples,'lights',[(o.name,o.data.type,o.data.energy) for o in s.objects if o.type=='LIGHT'])
 ms={m for o in s.objects if o.type=='MESH' and o.name.startswith('TITAN.') for m in o.data.materials if m}
 for m in sorted(ms,key=lambda x:x.name):
  if m.name not in ('TITAN brushed bronze','Material.001','TITAN armor underlayer'):continue
  print('MAT',m.name)
  for n in m.node_tree.nodes:
   if n.type=='TEX_IMAGE':
    im=n.image; print('IMAGE',n.name,im.name,tuple(im.size),im.colorspace_settings.name,'packed',bool(im.packed_file),'interp',n.interpolation)
   if n.type=='BSDF_PRINCIPLED':
    for x in n.inputs:
     if x.is_linked:print('INPUT',x.name,x.links[0].from_node.name,x.links[0].from_socket.name)
     elif x.name in ('Metallic','Roughness','Specular IOR Level','Anisotropic','Base Color','Normal'):print('CONST',x.name,str(x.default_value))
   if n.type=='BUMP':print('BUMP',n.name,n.inputs['Strength'].default_value,n.inputs['Distance'].default_value)
   if n.type=='MATH':print('MATH',n.name,n.operation,[(i.name,i.default_value) for i in n.inputs if not i.is_linked])
  print('LINKS',[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])
 for o in s.objects:
  if o.name.startswith(('TITAN.shell.','TITAN.body','TITAN.cuff.')):
   print('OBJ',o.name,len(o.data.vertices),len(o.data.polygons),'materials',[(m.name,sum(f.material_index==i for f in o.data.polygons)) for i,m in enumerate(o.data.materials)],'mods',[(m.name,m.type) for m in o.modifiers])
 if case=='A1':
  def tree(o):
   e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];f=[tuple(p.vertices) for p in m.polygons];e.to_mesh_clear();return BVHTree.FromPolygons(v,f)
  body=tree(bpy.data.objects['TITAN.body'])
  for name in ('TITAN.shell.L','TITAN.shell.R','TITAN.shell.Chest','TITAN.shell.Abdomen'):
   t=tree(bpy.data.objects[name]);print('OVERLAP',name,len(t.overlap(body)))
