import bpy,pathlib,json,math,numpy as np
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
W=pathlib.Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(W/'baseline.blend'));bpy.context.preferences.filepaths.save_version=0
a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sword=bpy.data.objects['TITAN_SWORD_GRIP'];sc=bpy.context.scene
body=bpy.data.objects['TITAN.body'];left=bpy.data.objects['TITAN.left_bare_forearm']
def update():bpy.context.view_layer.update()
def arr(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();x=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',x);e.to_mesh_clear()
 M=np.array(e.matrix_world);return x.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def tree(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();pts=[e.matrix_world@v.co for v in m.vertices];pol=[tuple(p.vertices) for p in m.polygons];e.to_mesh_clear();return BVHTree.FromPolygons(pts,pol)
gt=tree(next(o for o in sword.children_recursive if o.name.startswith('Cylinder001')))
def groupids(o,side,kind,minw=.60):
 g={x.index:x.name for x in o.vertex_groups}
 def match(n):
  if ('_'+side+'_') not in n:return False
  if kind=='palm':return n.startswith('hand_') or 'metacarpal_' in n
  return n.startswith(kind+'_') and 'metacarpal' not in n
 return np.array([v.index for v in o.data.vertices if sum(x.weight for x in v.groups if match(g[x.group]))>minw],dtype=int)
def distances(x,ids):
 hits=[(Vector(x[i]),gt.find_nearest(Vector(x[i]))) for i in ids]
 return np.array([h[3] for p,h in hits]),np.array([(p-h[0]).dot(h[1]) for p,h in hits])
def grip(o,side):
 x=arr(o);res={}
 for name in ('palm','index','middle','ring','pinky','thumb'):
  ids=groupids(o,side,name);d,s=distances(x,ids)
  res[name]={'n':len(ids),'min_m':float(d.min()),'within_1cm':int((d<=.01).sum()),'negative_gt3mm':int((s<-.003).sum()),'negative_max_m':float(max(0,-s.min()))}
 return res
def bones(prefix):return [p for p in a.pose.bones if p.name.startswith(prefix)]
def bone(prefix):return next(p for p in a.pose.bones if p.name.startswith(prefix+'_'))
# Evaluate exact baseline with same mesh and pose.
baseline={'r':grip(body,'r'),'l':grip(left,'l')}
print('BASE_THUMB',baseline['l']['thumb'],flush=True)
# Full weighted-vertex optimization, including lower-influence thumb base. No sub-sampling.
def solve_thumb(o,side):
 ids=groupids(o,side,'thumb',.25);strict=groupids(o,side,'thumb',.60)
 ps=[bone('thumb_%02d_%s'%(i,side)) for i in (1,2,3)]
 initial=[p.rotation_quaternion.copy() for p in ps]
 def score():
  x=arr(o);d,sg=distances(x,ids);dn=np.maximum(0,-sg-.0008)
  st,ss=distances(x,strict)
  ext=np.sort(st[ss>=-.0008])[:10];contact=np.mean(ext**2) if len(ext) else .0025
  penalty=sum(p.rotation_quaternion.rotation_difference(q).angle**2 for p,q in zip(ps,initial))
  # prioritize max penetration over pad proximity while softly limiting rotational excursion
  return float(15*np.mean(dn**2)+9*dn.max()**2+2*contact+.000004*penalty)
 best=score()
 for epoch in range(2):
  for step in (30,20,12,7,4,2,1,.5):
   for p in ps:
    q=p.rotation_quaternion.copy();bq=q.copy();bc=best
    for ax in ((1,0,0),(0,1,0),(0,0,1)):
     for sign in (-1,1):
      cand=q@Quaternion(ax,math.radians(step*sign));p.rotation_quaternion=cand;update()
      cost=score()
      if cost<bc:bc=cost;bq=cand.copy()
    p.rotation_quaternion=bq;update();best=bc
 print('THUMB_SOLVE',side,'objective',best,'max angle changes',[round(math.degrees(p.rotation_quaternion.rotation_difference(q).angle),1) for p,q in zip(ps,initial)],flush=True)
 return [float(math.degrees(p.rotation_quaternion.rotation_difference(q).angle)) for p,q in zip(ps,initial)]
angles={'l':solve_thumb(left,'l'),'r':solve_thumb(body,'r')}
thumb_after={'r':grip(body,'r'),'l':grip(left,'l')};print('THUMB_AFTER',thumb_after['l']['thumb'],flush=True)
# Pose-space strain repair limited to actual shoulder/armpit and wrist transition. Store corrective in rest-space shape key.
def edge_stats(x,R,E,region):
 dr=np.linalg.norm(R[E[:,0]]-R[E[:,1]],axis=1);dx=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1);valid=dr>.002
 local=valid&region;rat=dx[local]/dr[local]
 return {'total_valid':int(valid.sum()),'local_edges':int(local.sum()),'local_p99':float(np.quantile(rat,.99)),'local_gt2':int((rat>2).sum()),'local_gt2_growth_gt5cm':int(((dx[local]>2*dr[local])&(dx[local]-dr[local]>.05)).sum()),'global_gt2':int(((dx>2*dr)&valid).sum()),'global_gt2_growth_gt5cm':int(((dx>2*dr)&(dx-dr>.05)&valid).sum())}
def relax(o,X,R,E,kind):
 n=len(X);u,v=E[:,0],E[:,1];dr=np.linalg.norm(R[u]-R[v],axis=1);dx=np.linalg.norm(X[u]-X[v],axis=1);z=R[:,2]-root.location.z;mid=(z[u]+z[v])/2
 if kind=='shoulder':
  allowed=(z>2.13)&(z<3.42)&(np.abs(R[:,0])<1.12);region=(mid>2.27)&(mid<3.27);cap=.13
 else:
  allowed=(z>1.72)&(z<2.22);region=(mid>1.74)&(mid<2.13);cap=.075
  # keep grip/contact pads fixed; only permit wrist-transition samples and low finger influences.
  g={x.index:x.name for x in o.vertex_groups}
  for i,vert in enumerate(o.data.vertices):
   if sum(x.weight for x in vert.groups if any(g[x.group].startswith(k+'_') for k in ('thumb','index','middle','ring','pinky')) and 'metacarpal' not in g[x.group])>.60:allowed[i]=False
 seed=(dr>.002)&(dx>1.6*dr)&(dx-dr>.012)&region
 mob=np.zeros(n);front=set(E[seed].reshape(-1).tolist());front={i for i in front if allowed[i]}
 adj=[set() for _ in range(n)]
 for i,j in E:adj[i].add(j);adj[j].add(i)
 seen=set()
 for w in (1.,.95,.82,.60,.37,.18):
  for i in front:mob[i]=w
  seen|=front;front={j for i in front for j in adj[i] if allowed[j] and j not in seen}
 moving=mob>0
 active=(moving[u]|moving[v])&(dr>.002)
 uu,vv=u[active],v[active];dd=dr[active]
 # position-based edge constraints, both endpoints weighted by mobility; soft anchor and capped displacement.
 Y=X.copy();den=mob[uu]+mob[vv]
 for it in range(180):
  delta=Y[vv]-Y[uu];L=np.linalg.norm(delta,axis=1);target=np.clip(L,.72*dd,1.35*dd);corr=delta*((L-target)/np.maximum(L,1e-8)/np.maximum(den,1e-8))[:,None]
  accum=np.zeros_like(Y);count=np.zeros(n)
  np.add.at(accum,uu,corr*mob[uu,None]);np.add.at(accum,vv,-corr*mob[vv,None]);np.add.at(count,uu,1);np.add.at(count,vv,1)
  Y+=.88*accum/np.maximum(count[:,None],1)
  Y[moving]+=.007*(X[moving]-Y[moving])
  D=Y-X;L2=np.linalg.norm(D,axis=1);Y=X+D*np.minimum(1,cap/np.maximum(L2,1e-8))[:,None]
  Y[~moving]=X[~moving]
 return Y,region,int(moving.sum())
def corrective(o,kind):
 # Rest and after-thumb poses evaluated with original stack; rest lengths held fixed for fair QA.
 X=arr(o);a.data.pose_position='REST';update();R=arr(o);a.data.pose_position='POSE';update()
 E=np.array([e.vertices[:] for e in o.data.edges],dtype=int)
 Y,reg,active=relax(o,X,R,E,kind)
 st0=edge_stats(X,R,E,reg);target=edge_stats(Y,R,E,reg)
 print('RELAX_TARGET',kind,active,st0,target,'max disp',np.linalg.norm(Y-X,axis=1).max(),flush=True)
 # Keep original corrective smooth at zero only while overhead shape key enabled.
 cs=next((m for m in o.modifiers if m.type=='CORRECTIVE_SMOOTH'),None);oldfac=cs.factor if cs else 0
 if cs:cs.factor=0
 update()
 base=o.shape_key_add(name='Basis',from_mix=False) if o.data.shape_keys is None else o.data.shape_keys.key_blocks[0]
 key=o.shape_key_add(name='Overhead seam corrective',from_mix=False);key.value=1
 b=np.empty(len(base.data)*3,np.float32);base.data.foreach_get('co',b);b=b.reshape(-1,3).astype(float)
 def set_delta(d):
  key.data.foreach_set('co',np.asarray(b+d,dtype=np.float32).reshape(-1));o.data.shape_keys.update_tag();o.data.update();update()
 zeros=np.zeros_like(b);set_delta(zeros);Z=arr(o)
 # Numerical per-vertex skinning Jacobian: armature-only deformation is independent per vertex.
 J=[]
 for axis in range(3):
  delta=zeros.copy();delta[:,axis]=.30;set_delta(delta);J.append((arr(o)-Z)/.30)
 J=np.stack(J,axis=2)
 d=np.einsum('nij,nj->ni',np.linalg.pinv(J,rcond=1e-5),Y-Z)
 set_delta(d)
 for _ in range(2):
  err=Y-arr(o);d+=np.einsum('nij,nj->ni',np.linalg.pinv(J,rcond=1e-5),err);set_delta(d)
 final=arr(o);st1=edge_stats(final,R,E,reg);error=float(np.linalg.norm(final-Y,axis=1).max())
 # property-driven, original shape and original CS retained at zero; user can rollback without altering source rig.
 f=key.driver_add('value');dr=f.driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=a;v.targets[0].data_path='["OverheadCorrective"]';dr.expression='v'
 if cs:
  f=cs.driver_add('factor');dr=f.driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=a;v.targets[0].data_path='["OverheadCorrective"]';dr.expression=f'{oldfac:.9f}*(1-v)'
 a.update_tag();update()
 print('CORRECTIVE',kind,'error',error,'final',st1,flush=True)
 return {'before':st0,'target':target,'after':st1,'active_vertices':active,'max_target_displacement_m':float(np.linalg.norm(Y-X,axis=1).max()),'max_fit_error_m':error}
a['OverheadCorrective']=1.0;a.id_properties_ui('OverheadCorrective').update(min=0,max=1);a.update_tag();update()
stats={'shoulder':corrective(body,'shoulder'),'wrist':corrective(left,'wrist')}
final={'r':grip(body,'r'),'l':grip(left,'l')}
print('FINAL_THUMB',final['l']['thumb'],'PALM',final['l']['palm'],flush=True)
# Same cameras for baseline and final; actual 960x540 renders.
def render(name,center=None,off=None,lens=55):
 if center is None:sc.camera=maincam
 else:
  cam=bpy.data.objects.new('QA_'+name,bpy.data.cameras.new('QA_'+name));sc.collection.objects.link(cam);cam.location=center+off;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;sc.camera=cam
 sc.render.filepath=str(W/'renders'/f'{name}.png');bpy.ops.render.render(write_still=True)
maincam=sc.camera
center=a.matrix_world@bone('spine_04').head
render('f1000_full')
render('f1000_shoulder_front',center,Vector((1,-3.8,.38)),53)
render('f1000_shoulder_side',center,Vector((3,-2.3,.15)),50)
g=sword.matrix_world.translation
render('f1000_both_grip_front',g,Vector((0,-1.55,.45)),62)
render('f1000_both_grip_reverse',g,Vector((.3,1.6,.35)),62)
sc.camera=maincam
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(W/'f1000_candidate.blend'),compress=True)
(W/'qa/repair.json').write_text(json.dumps({'baseline_grip':baseline,'after_thumb_grip':thumb_after,'final_grip':final,'thumb_angles_deg':angles,'strain':stats},indent=2))
print('REPAIR_DONE',flush=True)
