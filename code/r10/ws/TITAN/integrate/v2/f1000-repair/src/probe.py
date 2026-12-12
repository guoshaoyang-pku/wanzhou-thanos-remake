import bpy,pathlib,collections,numpy as np,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
W=pathlib.Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(W/'baseline.blend'))
a=bpy.data.objects['TITAN_RIG'];o=bpy.data.objects['TITAN.body']
names=['TITAN.body','TITAN.shell.L','TITAN.shell.R','TITAN.shell.Chest','TITAN.shell.Abdomen','TITAN.cuff.L','TITAN.cuff.R','TITAN.left_bare_forearm']
def evaldata(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
 v=[ev.matrix_world@p.co for p in m.vertices];f=[tuple(p.vertices) for p in m.polygons];ev.to_mesh_clear();return v,f
def box(v):return [[round(min(p[i] for p in v),3),round(max(p[i] for p in v),3)] for i in range(3)]
print('ACTOR',a.matrix_world,'props',[(n,a[n]) for n in ('OverheadCorrective','TwoHandGrip','JawOpen')])
for n in names:
 ob=bpy.data.objects[n];v,f=evaldata(ob);m=ob.data
 edges=collections.Counter(tuple(sorted(e)) for p in m.polygons for e in p.edge_keys)
 bd={i for e,k in edges.items() if k==1 for i in e}
 print('OB',n,'verts',len(m.vertices),'polys',len(m.polygons),'boundary',len(bd),'pose bbox',box(v),'mat',[(m.name,sum(p.material_index==i for p in ob.data.polygons)) for i,m in enumerate(ob.data.materials)],'keys',list(ob.data.shape_keys.key_blocks.keys()) if ob.data.shape_keys else [])
vs={n:evaldata(bpy.data.objects[n]) for n in names};ts={n:BVHTree.FromPolygons(*v) for n,v in vs.items()}
for k in names[1:5]:
 print('OVERLAP',k,[(j,len(ts[k].overlap(ts[j]))) for j in names if j!=k])
# rest-space nearest mapping from shell to body; original local-space rig hierarchy same after weld.
a['OverheadCorrective']=0.;a.update_tag();a.data.pose_position='REST';bpy.context.view_layer.update()
R=evaldata(o)[0];kd=KDTree(len(R))
for i,p in enumerate(R):kd.insert(p,i)
kd.balance()
for n in names[1:5]:
 ob=bpy.data.objects[n];sol=next((m for m in ob.modifiers if m.type=='SOLIDIFY'),None)
 if sol:sol.show_viewport=False
 bpy.context.view_layer.update();p=evaldata(ob)[0];ds=np.array([kd.find(x)[2] for x in p])
 print('MAP',n,len(p),'distance mm',np.quantile(ds,[0,.25,.5,.75,.9,.99,1])*1000,'under50mm',int((ds<.05).sum()))
 if sol:sol.show_viewport=True
