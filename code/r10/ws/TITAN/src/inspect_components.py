import bpy, pathlib, collections
W=pathlib.Path(__file__).resolve().parent.parent
for n in ('character','character_inner'):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(W/'assets'/n/'scene.gltf'))
 bpy.context.view_layer.update()
 print('VERSION',n)
 for o in bpy.data.objects:
  if o.type!='MESH' or not o.vertex_groups: continue
  m=o.data; print('MESH',o.name,len(m.vertices),'matrix',list(map(list,o.matrix_world)),'mats',[a.name for a in m.materials])
  pos=[o.matrix_world@v.co for v in m.vertices]
  p=list(range(len(pos)))
  def root(i):
   while p[i]!=i: p[i]=p[p[i]];i=p[i]
   return i
  def union(i,j): p[root(j)]=root(i)
  cache={}
  for i,v in enumerate(pos):
   k=tuple(round(x,4) for x in v)
   if k in cache:union(i,cache[k])
   else:cache[k]=i
  for e in m.edges:union(*e.vertices)
  cs=collections.defaultdict(list)
  for i in range(len(pos)):cs[root(i)].append(i)
  allw=collections.Counter()
  for vv in sorted(cs.values(),key=len,reverse=True):
   weights=collections.Counter()
   for i in vv:
    for g in m.vertices[i].groups:
     weights[o.vertex_groups[g.group].name]+=g.weight
   allw.update(weights)
   if len(vv)>=30:
    print('COMP',len(vv),'bbox',[(round(min(pos[i][k] for i in vv),3),round(max(pos[i][k] for i in vv),3)) for k in range(3)],'weights',[(k,round(v,1)) for k,v in weights.most_common(4)])
  print('FACEWEIGHTS',[(k,round(v,2)) for k,v in allw.items() if any(t in k.lower() for t in ('lip','eye','jaw','teeth','brow','cheek')) and v>.1])
 for a in bpy.data.objects:
  if a.type=='ARMATURE':
   print('RIG',len(a.data.bones),'pose delta',max((p.matrix_basis.translation.length+abs(p.matrix_basis.to_quaternion().angle)) for p in a.pose.bones),'actions',list(bpy.data.actions.keys()))
