"""Read-only geometry evaluation of every scene frame; report triangle overlap and sampled surface distance.
Body/prop sets contain the visible, evaluated meshes only. Grip zones intentionally excluded
from own-weapon checks (not from other pairs). No geometry mutation or rendering."""
import bpy,json,math,time
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1];S=bpy.context.scene;O=bpy.data.objects
T=O['TITAN_ROOT'];tw=O['TITAN_SWORD_GRIP']
roots={'T':T,'D':O['SB_DRACAENE'],'E':O['SB_ELDREDA'],'L':O['SB_LINDVERNE']}
props={'T':tw,'D':O['SB_DRACAENE_PROP'],'E':O['SB_ELDREDA_PROP'],'L':O['SB_LINDVERNE_PROP']}
bodies={'T':[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name],
        'D':[O['德蕾琪娜_mesh']],'E':[O['艾尔妲_mesh']],'L':[O['林德薇恩_mesh']]}
weapons={k:[o for o in p.children_recursive if o.type=='MESH' and (k=='T' or '武器_mesh' in o.name)] for k,p in props.items()}
# Reference frame and rough manual UV dimensions, not segmentation ground truth.
shots=json.loads((W.parent/'src/shots.json').read_text())
def geom(obs,dg):
 vs=[];fs=[];off=0
 for o in obs:
  if o.hide_render:continue
  ev=o.evaluated_get(dg);me=ev.data;me.calc_loop_triangles()
  v=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
  mat=np.array(ev.matrix_world);v=np.einsum('ij,kj->ik',v,mat[:3,:3])+mat[:3,3];assert np.isfinite(v).all(),o.name
  tri=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tri)
  if len(v) and len(tri):vs.append(v);fs.append(tri.reshape(-1,3)+off);off+=len(v)
 if not vs:return None
 v=np.concatenate(vs);t=np.concatenate(fs);return [v,t,v.min(0),v.max(0),None]
def tree(g):
 if g[4] is None:g[4]=BVHTree.FromPolygons(g[0].tolist(),g[1].tolist(),all_triangles=True)
 return g[4]
def overlap(a,b):
 if a is None or b is None or np.any(a[3]<b[2]) or np.any(b[3]<a[2]):return 0
 return len(tree(a).overlap(tree(b)))
def distance(a,b):
 if a is None or b is None:return None
 # Vertex-to-triangle in both directions is an upper bound on true surface distance.
 # Crossings separately identified by BVH overlap.
 return min(min(tree(b).find_nearest(Vector(v))[3] for v in a[0]),min(tree(a).find_nearest(Vector(v))[3] for v in b[0]))
def own_weapon(k,g):
 if g is None:return None
 if k=='T':return g
 # Exclude intentional attachment neighbourhood; retain the remaining prop triangles.
 p=props[k]
 local={'D':(0,.047,-.62870985),'E':(.824,0,1.3682),'L':(0,0,0)}[k]
 grip=np.array(p.matrix_world@Vector(local));v,t=g[0],g[1]
 tt=t[np.linalg.norm(v[t].mean(1)-grip,axis=1)>.16]
 if len(tt)==0:return None
 return [v,tt,v.min(0),v.max(0),None]
def uv(g):
 if g is None:return None
 # Use actual projected mesh vertices, clip bounding box to picture. Not occlusion mask.
 vs=g[0];cam=S.camera
 c=world_to_camera_view(S,cam,Vector(vs[0]))
 # Use world->camera projection matrix, same render aspect ratio.
 dg=bpy.context.evaluated_depsgraph_get()
 m=np.array(cam.calc_matrix_camera(dg,x=S.render.resolution_x,y=S.render.resolution_y)@cam.matrix_world.inverted())
 n=np.einsum('ij,kj->ik',vs,m[:,:3])+m[:,3];assert np.isfinite(n).all();good=n[:,3]>1e-5
 if not np.any(good):return None
 xy=n[good,:2]/n[good,3,None];xy=xy*.5+.5;xy[:,1]=1-xy[:,1]
 lo=xy.min(0);hi=xy.max(0);clo=np.clip(lo,0,1);chi=np.clip(hi,0,1)
 return {'raw':[lo.tolist(),hi.tolist()],'clipped_uvwh':[((clo+chi)/2).tolist(),(chi-clo).tolist()]}
rows=[];start=time.monotonic()
for f in range(S.frame_start,S.frame_end+1):
 S.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 sh=next(q for q in shots if q['a']<=f<q['b']);active=[k for k,o in roots.items() if not o.hide_render]
 bg={k:geom(bodies[k],dg) for k in active};wg={k:geom(weapons[k],dg) for k in active}
 pairs={};bb={}
 for i,k in enumerate(active):
  own=geom([o for o in weapons[k] if 'Sable' in o.name or 'Cobertor' in o.name],dg) if k=='T' else own_weapon(k,wg[k])
  pairs[k+'_own_blade']=overlap(bg[k],own)
  for l in active[i+1:]:
   pairs[k+'body_'+l+'weapon']=overlap(bg[k],wg[l])
   pairs[l+'body_'+k+'weapon']=overlap(bg[l],wg[k])
   pairs[k+'weapon_'+l+'weapon']=overlap(wg[k],wg[l])
   bb[k+'body_'+l+'body']=overlap(bg[k],bg[l])
 row={'f':f,'shot':sh['id'],'camera':S.camera.name,'visible':active,'triangle_pairs':pairs,'body_pairs':bb}
 if f in sh['keys'] or f==sh['a'] or f==sh['b']-1:
  row['projected_body']={k:uv(bg[k]) for k in active}
  row['projected_weapon']={k:uv(wg[k]) for k in active}
 if f in [2244,2261] and 'T' in wg and 'L' in wg:
  row['contact_upper_bound_m']=distance(wg['T'],wg['L'])
 if f in [2332,2342,2375] and 'T' in bg and 'D' in wg:
  row['contact_upper_bound_m']=distance(bg['T'],wg['D'])
 rows.append(row)
 if f%30==0:print('QA',f,round(time.monotonic()-start,1),flush=True)
 # periodic write local checkpoint, explicit count; partial evidence remains usable.
 if f%30==0 or f==S.frame_end:
  (W/'geometry_qa.json').write_text(json.dumps({'done':len(rows),'total':609,'rows':rows},ensure_ascii=False,indent=1))
print('QA_DONE',len(rows),time.monotonic()-start,flush=True)
