import bpy, numpy as np, pathlib
from collections import defaultdict
W=pathlib.Path(__file__).resolve().parents[2]
bpy.ops.wm.open_mainfile(filepath=str(W/'TITAN_rigged.blend'))
a=bpy.data.objects['TITAN_RIG'];a.data.pose_position='REST'
o=bpy.data.objects['TITAN.body'];m=o.data
im=bpy.data.images['Material.001_baseColor.png']
arr=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(arr);arr=arr.reshape(im.size[1],im.size[0],4)
uv=m.uv_layers.active.data
regions=defaultdict(list)
for p in m.polygons:
 pos=o.matrix_world@p.center
 u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
 rgb=arr[int(v%1*(im.size[1]-1)),int(u%1*(im.size[0]-1)),:3]
 x,y,z=pos
 if 2.75<z<3.22 and .30<abs(x)<.90: k='shoulder'
 elif 2.2<z<2.95 and abs(x)<.38:k='chest'
 elif 2.25<z<2.85 and .60<abs(x)<.95:k='upperarm'
 elif 1.45<z<1.96 and x<-.78:k='hand'
 else:k='other'
 regions[k].append(rgb)
for k,r in regions.items():
 r=np.array(r);gold=(r[:,0]>r[:,1]*1.10)&(r[:,1]>r[:,2]*1.12)&(r[:,0]>.08)
 print(k,len(r),'gold',gold.sum(),'quantiles',np.round(np.quantile(r,[.1,.5,.9],axis=0),3).tolist())
 print('examples',np.round(r[np.linspace(0,len(r)-1,8,dtype=int)],3).tolist())
print('img',im.size[:],im.colorspace_settings.name)
# right component incl cuff from welded topology
p=list(range(len(m.vertices)));key={}
def find(i):
 while p[i]!=i:p[i]=p[p[i]];i=p[i]
 return i
def join(i,j):p[find(j)]=find(i)
for v in m.vertices:
 k=tuple(round(x,3) for x in v.co)
 if k in key:join(v.index,key[k])
 else:key[k]=v.index
for e in m.edges:join(*e.vertices)
comp=defaultdict(list)
for i in range(len(p)):comp[find(i)].append(i)
for vv in sorted(comp.values(),key=len,reverse=True):
 xyz=np.array([o.matrix_world@m.vertices[i].co for i in vv])
 print('COMP',len(vv),np.min(xyz,axis=0),np.max(xyz,axis=0))
