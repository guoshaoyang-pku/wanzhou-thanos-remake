import bpy,collections
from pathlib import Path
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/eldreda'
with bpy.data.libraries.load(str(P/'prop.blend'),link=False) as (a,b):b.collections=['SUNBRINGER_ELDREDA_PROP']
bpy.context.scene.collection.children.link(b.collections[0]);bpy.context.view_layer.update()
m=bpy.data.objects['武器_mesh'];a=bpy.data.objects['武器_arm'];g={x.index:x.name for x in m.vertex_groups};vs=m.data.vertices
for j,mat in enumerate(m.data.materials):
 ids=set(i for p in m.data.polygons if p.material_index==j for i in p.vertices)
 print('MAT',j,mat.name,'bounds',[(min(vs[k].co[i] for k in ids),max(vs[k].co[i] for k in ids)) for i in range(3)],'n',len(ids))
for zlo,zhi in [(0,.15),(.15,.97),(.97,1.35),(1.35,1.75),(1.75,2.2),(2.2,2.5)]:
 ids=[v for v in vs if zlo<=v.co.z<zhi and abs(v.co.x-.824)<.15];c=collections.Counter()
 for v in ids:
  for w in v.groups:c[g[w.group]]+=w.weight
 print(zlo,zhi,len(ids),c.most_common(9))
