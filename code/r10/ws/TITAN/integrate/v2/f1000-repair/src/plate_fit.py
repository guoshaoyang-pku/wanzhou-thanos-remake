import bpy,pathlib,math,json,numpy as np,collections
from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
W=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(W/'baseline.blend'));bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;a=bpy.data.objects['TITAN_RIG'];body=bpy.data.objects['TITAN.body'];sword=bpy.data.objects['TITAN_SWORD_GRIP']
def update():bpy.context.view_layer.update()
# Same revised material on this isolated pose; no light/camera modifications.
src=(W.parent/'src/revise.py').read_text()
exec(src[src.index('def replace_input('):src.index('mat=material()')])
materials=material()
names=['TITAN.shell.L','TITAN.shell.R','TITAN.shell.Chest','TITAN.shell.Abdomen']
def data(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh();M=np.array(ev.matrix_world);N=np.linalg.inv(M[:3,:3]).T
 v=np.array([p.co[:] for p in m.vertices])@M[:3,:3].T+M[:3,3]
 n=np.array([p.normal[:] for p in m.vertices])@N.T;n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
 f=[tuple(p.vertices) for p in m.polygons];ev.to_mesh_clear();return v,n,f
def tree(o):
 v,n,f=data(o);return BVHTree.FromPolygons([Vector(x) for x in v],f)
def render(name):
 b=next(p for p in a.pose.bones if p.name.startswith('spine_04_'));center=a.matrix_world@b.head
 old=sc.camera
 for label,off,lens in [('front',(1,-3.8,.38),53),('side',(3,-2.3,.15),50),('back',(.3,3.5,.35),52)]:
  cam=bpy.data.objects.new('QA_'+label,bpy.data.cameras.new('QA_'+label));sc.collection.objects.link(cam);cam.location=center+Vector(off);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;sc.camera=cam
  sc.render.filepath=str(W/'renders'/f'{name}_{label}.png');bpy.ops.render.render(write_still=True)
  sc.camera=old;bpy.data.objects.remove(cam,do_unlink=True)
 sc.render.filepath=str(W/'renders'/f'{name}_full.png');bpy.ops.render.render(write_still=True)
def overlaps():
 ts={n:tree(bpy.data.objects[n]) for n in [*names,'TITAN.body','TITAN.cuff.R','TITAN.cuff.L']}
 return {n:{j:len(ts[n].overlap(ts[j])) for j in ts if j!=n} for n in names}
def uvsets(ob):
 m=ob.data;uv=m.uv_layers.active.data;sets=[set() for v in m.vertices]
 for p in m.polygons:
  for i in p.loop_indices:
   u=uv[i].uv;sets[m.loops[i].vertex_index].add((round(u.x,5),round(u.y,5)))
 return sets
def boundary_weight(ob):
 m=ob.data;edges=collections.Counter(tuple(sorted(e)) for p in m.polygons for e in p.edge_keys)
 bd={i for e,k in edges.items() if k==1 for i in e}
 adj=[set() for _ in m.vertices]
 for e in m.edges:i,j=e.vertices;adj[i].add(j);adj[j].add(i)
 dist=np.full(len(m.vertices),99);front=set(bd)
 for i in range(12):
  for j in front:dist[j]=i
  front={k for j in front for k in adj[j] if dist[k]==99}
 return dist,adj
render('baseline')
baseov=overlaps()
# Obtain rest geometry and original plate/underlayer correspondence without the prior pose-space corrective.
a['OverheadCorrective']=0.;a.update_tag();a.data.pose_position='REST';update()
R,Rn,_=data(body);kd=KDTree(len(R))
for i,v in enumerate(R):kd.insert(Vector(v),i)
kd.balance()
uvb=uvsets(body);index=collections.defaultdict(set)
for i,uv in enumerate(uvb):
 for k in uv:index[k].add(i)
cor={};solids={}
for name in names:
 ob=bpy.data.objects[name];sol=next(m for m in ob.modifiers if m.type=='SOLIDIFY');sol.show_viewport=False;solids[name]=sol;update()
 S,Sn,_=data(ob);us=uvsets(ob);ids=[];dist=[];num=0
 for i,x in enumerate(S):
  matches=set().union(*(index[k] for k in us[i])) if us[i] else set()
  if matches:
   ix=min(matches,key=lambda j:np.linalg.norm(R[j]-x));num+=1
  else:ix=kd.find(Vector(x))[1]
  if np.linalg.norm(R[ix]-x)>.055:ix=kd.find(Vector(x))[1]
  ids.append(ix);dist.append(np.linalg.norm(R[ix]-x))
 cor[name]={'S':S,'Sn':Sn,'ids':np.array(ids),'dist':np.array(dist),'uvmatched':num}
 print('MATCH',name,'UV',num,'unique',len(set(ids)),'max_mm',max(dist)*1000,flush=True)
a.data.pose_position='POSE';a['OverheadCorrective']=1.;a.update_tag();update()
P,Pn,_=data(body)
# Corrected body is continuous; project shell skin-facing boundary to its matching surface
# keeping at least the actual 8mm solidify thickness outside the body.
a['OverheadPlateFit']=1.;a.id_properties_ui('OverheadPlateFit').update(min=0,max=1);a.update_tag();update()
base={}
for name in names:
 ob=bpy.data.objects[name];S=cor[name]['S'];ix=cor[name]['ids'];D=cor[name]['dist'];X,_,_=data(ob);n=len(X)
 # match to the source UV vertex, using the evaluated normal. Original gap is restored, bounded 16–32 mm.
 normal=Pn[ix].copy();delta=S-R[ix]
 # orient using original outward normal to ensure offset lies outside in rest frame.
 direction=np.sum(delta*Rn[ix],axis=1)
 sign=np.where(direction<-.004,-1.,1.)
 # Negative rest offsets arise at boundary nearest neighbors; do not push through the body.
 distance=np.clip(D+.004,.016,.032)
 # Add a few mm for top shoulder shells to preserve intended layering.
 if name.endswith(('.L','.R')):distance+=.004
 Y=P[ix]+normal*distance[:,None]
 rings,adj=boundary_weight(ob)
 # smooth target one ring with very weak Laplacian, preserving texture shape and shell boundaries
 for _ in range(2):
  YY=Y.copy()
  for j,nei in enumerate(adj):
   if nei and rings[j]>0:YY[j]=Y[j]*.88+np.mean(Y[list(nei)],axis=0)*.12
  Y=YY
 # shape-key Jacobian maps arbitrary posed target to rest coords; rigid armature only.
 b=ob.shape_key_add(name='Basis',from_mix=False)
 key=ob.shape_key_add(name='Overhead plate seam',from_mix=False);key.value=1.
 B=np.empty(len(b.data)*3,np.float32);b.data.foreach_get('co',B);B=B.reshape(-1,3).astype(float)
 def put(d):
  key.data.foreach_set('co',np.asarray(B+d,np.float32).reshape(-1));ob.data.shape_keys.update_tag();ob.data.update();update()
 put(np.zeros_like(B));Z=data(ob)[0];J=[]
 for axis in range(3):
  z=np.zeros_like(B);z[:,axis]=.3;put(z);J.append((data(ob)[0]-Z)/.3)
 J=np.stack(J,axis=2);Ji=np.linalg.pinv(J,rcond=1e-5)
 base[name]={'obj':ob,'key':key,'B':B,'X':X,'Y':Y,'Ji':Ji,'Z':Z,'rings':rings,'ids':ix}
def fit_variant(gain,inner):
 reports={}
 for name,v in base.items():
  ob=v['obj'];k=v['key'];B=v['B'];X=v['X'];Y=v['Y'];rings=v['rings'];ix=v['ids']
  # Boundary follows surface; center remains mostly rigid in A, surface-conforming in B.
  w=inner+(gain-inner)*np.exp(-rings/1.8)
  if name.endswith(('.Chest','.Abdomen')):w=inner+(gain-inner)*np.exp(-rings/2.6)
  target=X+(Y-X)*w[:,None]
  d=np.einsum('nij,nj->ni',v['Ji'],target-v['Z'])
  k.data.foreach_set('co',np.asarray(B+d,np.float32).reshape(-1));ob.data.shape_keys.update_tag();ob.data.update();update()
  final=data(ob)[0];E=np.array([e.vertices[:] for e in ob.data.edges]);dx=np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1);dy=np.linalg.norm(final[E[:,0]]-final[E[:,1]],axis=1);valid=dx>.002
  reports[name]={'mapped':int(len(ix)),'uvmatched':cor[name]['uvmatched'],'max_displacement_m':float(np.linalg.norm(final-X,axis=1).max()),'edge_p99':float(np.quantile(dy[valid]/dx[valid],.99)),'edges_gt2':int((dy[valid]>2*dx[valid]).sum()),'max_fit_error_m':float(np.linalg.norm(final-target,axis=1).max())}
 return reports
out={'baseline_overlap':baseov,'variants':{}}
for name,gain,inner in [('A',.98,.46),('B',1.,.84)]:
 for sol in solids.values():sol.show_viewport=False
 update()
 reports=fit_variant(gain,inner)
 for sol in solids.values():sol.show_viewport=True
 update();ov=overlaps()
 out['variants'][name]={'fit':reports,'overlap':ov}
 print('VARIANT',name,json.dumps(out['variants'][name]),flush=True)
 render('variant_'+name)
# Save B as separate provisional candidate. Exact original plate shape retained at driver 0.
for n,v in base.items():
 k=v['key'];f=k.driver_add('value');dr=f.driver;dr.type='SCRIPTED';var=dr.variables.new();var.name='v';var.type='SINGLE_PROP';var.targets[0].id=a;var.targets[0].data_path='["OverheadPlateFit"]';dr.expression='v'
a.update_tag();update()
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(W/'plate_candidate_B.blend'),compress=True)
(W/'qa/plate_fit.json').write_text(json.dumps(out,indent=2))
print('PLATE_DONE',flush=True)
