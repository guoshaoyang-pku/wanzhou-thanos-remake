import bpy,json,collections,hashlib,struct
from pathlib import Path
o=bpy.data.objects['德蕾琪娜_mesh'];m=o.data
print('MESH',o.name,len(m.vertices),len(m.polygons),'UV',[(x.name,x.active,x.active_render,len(x.data)) for x in m.uv_layers])
for i,mat in enumerate(m.materials):
 if not mat.use_nodes:continue
 tex=next((n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None)
 if not tex:continue
 uv=m.uv_layers.active.data;ps=[p for p in m.polygons if p.material_index==i]
 img=tex.image;w,h=img.size
 vals=[]
 for p in ps[::max(1,len(ps)//100)]:
  for q in p.loop_indices[:1]:
   u,v=uv[q].uv
   x=int(u%1*w);y=int(v%1*h)
   if w and h:
    a=img.pixels[4*(y*w+x):4*(y*w+x)+4];vals.append(a[:3])
 print(i,mat.name,tex.name,img.name,len(ps),'uvColor',tuple(round(sum(a[k] for a in vals)/max(1,len(vals)),3) for k in range(3)),'texInputs',[(l.from_node.name,l.from_socket.name,l.to_socket.name) for l in tex.inputs[0].links])

