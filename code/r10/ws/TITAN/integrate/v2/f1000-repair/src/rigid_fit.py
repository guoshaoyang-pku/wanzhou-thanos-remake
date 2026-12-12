from pathlib import Path
W=Path(__file__).resolve().parents[1]
src=(W/'src/plate_fit.py').read_text().split("out={'baseline_overlap'")[0].replace("render('baseline')","pass")
exec(compile(src,str(W/'src/plate_fit.py'),'exec'))
from mathutils import Matrix,Quaternion
def rigid_target(name,v,gain,offset):
 X,Y=v['X'],v['Y'];w=np.ones(len(X))
 for _ in range(4):
  cx=np.average(X,axis=0,weights=w);cy=np.average(Y,axis=0,weights=w)
  U,s,V=np.linalg.svd(((X-cx)*w[:,None]).T@(Y-cy))
  R=V.T@U.T
  if np.linalg.det(R)<0:V[-1]*=-1;R=V.T@U.T
  t=cy-R@cx
  err=np.linalg.norm(X@R.T+t-Y,axis=1);w=np.minimum(1,.14/np.maximum(err,1e-6))
 q=Matrix(R.tolist()).to_quaternion();Q=np.array(Quaternion((1.,0,0,0)).slerp(q,gain).to_matrix())
 dest=cx+(cy-cx)*gain
 # translate in mean mapped body outward direction, not scale or bend plate.
 outward=Pn[v['ids']].mean(axis=0);outward/=max(np.linalg.norm(outward),1e-8)
 target=(X-cx)@Q.T+dest+outward*offset
 return target
def put(name,target):
 v=base[name];ob=v['obj'];k=v['key'];B=v['B']
 d=np.einsum('nij,nj->ni',v['Ji'],target-v['Z'])
 k.data.foreach_set('co',np.asarray(B+d,np.float32).reshape(-1));ob.data.shape_keys.update_tag();ob.data.update();update()
def stats(name,target):
 v=base[name];ob=v['obj'];X=v['X'];final=data(ob)[0];E=np.array([e.vertices[:] for e in ob.data.edges]);dx=np.linalg.norm(X[E[:,0]]-X[E[:,1]],axis=1);dy=np.linalg.norm(final[E[:,0]]-final[E[:,1]],axis=1);valid=dx>.002
 return {'max_disp_m':float(np.linalg.norm(final-X,axis=1).max()),'edge_p99':float(np.quantile(dy[valid]/dx[valid],.99)),'edges_gt2':int((dy[valid]>2*dx[valid]).sum()),'target_fit_p50_m':float(np.median(np.linalg.norm(final-v['Y'],axis=1)))}
out={'baseline_overlap':baseov,'variants':{}}
for tag,gain,offset in [('C',.7,.025),('D',1,.035)]:
 for sol in solids.values():sol.show_viewport=False
 update()
 targets={name:rigid_target(name,v,gain,offset) for name,v in base.items()}
 for name,target in targets.items():put(name,target)
 st={name:stats(name,target) for name,target in targets.items()}
 for sol in solids.values():sol.show_viewport=True
 update();ov=overlaps();out['variants'][tag]={'fit':st,'overlap':ov}
 print('RIGID',tag,json.dumps(out['variants'][tag]),flush=True)
 render('variant_'+tag)
 # save both independent candidates with driver toggle; remove driver before next iteration.
 for name,v in base.items():
  k=v['key'];f=k.driver_add('value');dr=f.driver;dr.type='SCRIPTED';var=dr.variables.new();var.name='v';var.type='SINGLE_PROP';var.targets[0].id=a;var.targets[0].data_path='["OverheadPlateFit"]';dr.expression='v'
 a.update_tag();update()
 bpy.ops.wm.save_as_mainfile(filepath=str(W/f'plate_candidate_{tag}.blend'),compress=True)
 for name,v in base.items():v['key'].driver_remove('value');v['key'].value=1.
 update()
(W/'qa/rigid_fit.json').write_text(json.dumps(out,indent=2))
print('RIGID_DONE',flush=True)
