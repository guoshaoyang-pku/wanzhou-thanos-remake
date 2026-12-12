"""Measure blade clearance against the actual armoured body and the blocking weapon."""
import bpy,json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s=bpy.context.scene
output=Path(sys.argv[-1]);rows={}
dg=bpy.context.evaluated_depsgraph_get()
sword=s.objects['武器_mesh.002']
armour=[o for o in s.objects['TITAN_ROOT'].children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name]
blade=[o for o in s.objects['TITAN_SWORD_GRIP'].children_recursive if o.type=='MESH' and ('Sable' in o.name or 'Cobertor' in o.name)]
def world(o):
 e=o.evaluated_get(dg);v=np.empty(len(e.data.vertices)*3,np.float32);e.data.vertices.foreach_get('co',v);m=np.asarray(e.matrix_world)
 return v.reshape(-1,3)@m[:3,:3].T+m[:3,3],e.data
def tree(objs):
 vs=[];faces=[]
 for o in objs:
  points,data=world(o);start=len(vs);vs.extend(points.tolist())
  faces.extend([[v+start for v in p.vertices] for p in data.polygons])
 return BVHTree.FromPolygons(vs,faces)
def check(a,b,vertices):
 n=len(a.overlap(b))
 dst=[]
 for v in vertices[::max(1,len(vertices)//1100)]:
  p,d,i,t=b.find_nearest(v);dst.append((t,p[:],list(v)))
 return [n,*min(dst,key=lambda x:x[0])]
if '--new' in sys.argv:
 sys.path.insert(0,str(Path(__file__).parent))
 import recoil
 recoil.apply(s)
for t in range(4348,4461):
 s.frame_set(t//2,subframe=(t%2)/2)
 a=tree([sword]);vs,_=world(sword)
 rows[t]=[check(a,tree(armour),vs),check(a,tree(blade),vs)]
output.write_text(json.dumps(rows))
