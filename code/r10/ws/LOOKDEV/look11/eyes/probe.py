import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0,'/data/r10render/look3/look6-4k60/config')
from wanzhou_sun import apply
s=bpy.context.scene;apply(s);s.frame_set(2522);cam=s.objects['S1 2492 determined face'];s.camera=cam
dg=bpy.context.evaluated_depsgraph_get();clip=cam.data.view_frame(scene=s)
corners=[v.copy() for v in clip];xmin,xmax=min(v.x for v in corners),max(v.x for v in corners);ymin,ymax=min(v.y for v in corners),max(v.y for v in corners)
origin=cam.matrix_world.translation
def ray(x,y):
    v=V((xmin+(x/3840)*(xmax-xmin),ymax-(y/2160)*(ymax-ymin),corners[0].z));return (cam.matrix_world@v-origin).normalized()
coords=[(x,y) for x in (2075,2100,2125,2150,2175,2200,2225,2250) for y in (830,845,857,870,882,900,920,970,989)]
results={str(k):[] for k in coords};materials={}
def vec(v):return [round(i,5) for i in v]
for o in s.objects:
    if o.type!='MESH' or o.hide_render:continue
    a=o.find_armature()
    if not a or 'TITAN' in a.name or '林德' not in a.name:continue
    ev=o.evaluated_get(dg);mesh=ev.data;m=ev.matrix_world;inv=m.inverted_safe()
    tree=BVHTree.FromObject(o,dg)
    for pt in coords:
        d=ray(*pt);direction=(inv.to_3x3()@d).normalized()
        so=inv@origin
        for depth in range(7):
            pos,normal,idx,dist=tree.ray_cast(so,direction)
            if idx is None:break
            poly=mesh.polygons[idx];mat=ev.material_slots[poly.material_index].material
            if mat:
                slot=mat.name;materials[slot]=mat
            else:slot='none'
            hit=m@pos
            uv=mesh.uv_layers.active
            if uv:
                from mathutils.geometry import barycentric_transform
                verts=[mesh.vertices[k].co for k in poly.vertices]
                tex=[V((*uv.data[k].uv,0)) for k in poly.loop_indices]
                uvpos=barycentric_transform(pos,*verts[:3],*tex[:3])
                uv0=vec(uvpos)[:2]
            else:uv0=None
            results[str(pt)].append([round((hit-origin).length,5),o.name,slot,idx,uv0])
            so=pos+direction*0.000001
materials2={}
for name,mat in materials.items():
    nt=mat.node_tree;nodes=[]
    if nt:
        for node in nt.nodes:
            r=[node.name,node.type]
            if node.type=='TEX_IMAGE':r+=[node.image.name if node.image else None,list(node.image.size) if node.image else None]
            if node.type=='GROUP':r+=[node.node_tree.name]
            nodes.append(r)
    materials2[name]=dict(nodes=nodes,diffuse=list(mat.diffuse_color))
for r in results.values():r.sort()
p=Path(__file__).parent
(p/'probe.json').write_text(json.dumps(dict(points=results,materials=materials2),ensure_ascii=False,indent=1))
