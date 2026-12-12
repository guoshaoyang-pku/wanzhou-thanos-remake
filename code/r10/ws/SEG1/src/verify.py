import bpy,math,json,hashlib,statistics,sys
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1];P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6';s=bpy.context.scene
O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT']
names=json.loads((W/'src/link_names.json').read_text());body=[O[n] for n in names['body_meshes'] if n!='Icosphere'];steel=[O['Line001_Sable_0'],O['Line003_Sable_0']]
build=json.loads((W/'witness/build.json').read_text());planned={x['f']:x for x in build['rows']}
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def geom(obs,mat=None,tri=False):
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in x.vertices) for x in m.loop_triangles if mat is None or m.polygons[x.polygon_index].material_index==mat)
 return (v,t,BVHTree.FromPolygons(v,t,all_triangles=True)) if tri else (v,BVHTree.FromPolygons(v,t,all_triangles=True))
def sole(side):
 e=O['TITAN.body'].evaluated_get(bpy.context.evaluated_depsgraph_get());p=[e.matrix_world@e.data.vertices[i].co for i in build['foot_ids'][side]]
 return min(q.z for q in p),sum(p,V())/len(p)
def pbox(cam,P):
 uv=[world_to_camera_view(s,cam,p) for p in P];uv=[p for p in uv if p.z>.025]
 if not uv:return [0,0,0,0]
 return [max(0,min(1,min(p.x for p in uv))),max(0,min(1,1-max(p.y for p in uv))),max(0,min(1,max(p.x for p in uv))),max(0,min(1,1-min(p.y for p in uv)))]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
at(332)
assert len(O)==56,(len(O),sorted(O))
assert .005<a.matrix_world.to_scale().x<.04,(a.matrix_world.to_scale()[:],r.scale[:])
assert all(o.data.library for o in O.values() if o.type=='MESH') and a.data.library
assert w.constraints[0].target==a
assert over_helmet_hidden if False else O['TITAN.helmet'].hide_render
targets=[]
for p in a.pose.bones:
 for c in p.constraints:
  for k in ('target','pole_target'):
   t=getattr(c,k,None)
   if t:targets.append(t==a)
drivers=[]
for fc in a.animation_data.drivers:
 for v in fc.driver.variables:
  for t in v.targets:
   if t.id:drivers.append(t.id==a)
assert all(targets) and all(drivers)
assert not any(o.type in ('CAMERA','LIGHT') for o in O.values())
markers=sorted((m.frame,m.camera.name) for m in s.timeline_markers if m.camera)
assert [x[0] for x in markers]==[332,363,405]
props=bpy.data.objects['SB_ELDREDA_PROP'];pmesh=bpy.data.objects['武器_mesh']
pmx={k:bpy.data.objects['SB_'+k.upper()] for k in ['dracaene','lindverne','eldreda']}
pa={k:next(o for o in v.children_recursive if o.type=='ARMATURE') for k,v in pmx.items()}
mesh={k:max([o for o in v.children_recursive if o.type=='MESH' and o.data.shape_keys],key=lambda o:len(o.data.vertices)) for k,v in pmx.items()}
axes={k:json.loads((P/'assets/sunbringer'/k/'axes.json').read_text())['axes'] for k in pmx}
def rest_arm(k):
 a=pa[k];angs=[]
 for side in 'LR':
  p=a.pose.bones[axes[k]['upper_arm.'+side]['bone']]
  angs.append(math.degrees(p.matrix_basis.to_quaternion().angle))
 return angs
rows=[];pin=[];last={}
for f in range(332,487):
 at(f);rec={'f':f,'camera':s.camera.name,'lens':s.camera.data.lens,'camera_z_m':s.camera.matrix_world.translation.z}
 assert rec['camera']==markers[0 if f<363 else 1 if f<405 else 2][1]
 if f<405:
  assert .005<a.matrix_world.to_scale().x<.04
  assert not O['TITAN.body'].hide_render and all(o.hide_render for o in mesh.values()),(f,O['TITAN.body'].hide_render,[o.hide_render for o in mesh.values()])
  sv,st=geom(steel);bv,bt=geom(body)
  rec['steel_body_pairs']=len(st.overlap(bt));rec['steel_lowest_z']=min(v.z for v in sv);rec['titan_projection']=pbox(s.camera,bv[::8]);rec['feet']={}
  for side in 'lr':
   g,c=sole(side);p=planned[f]['feet'][side];rec['feet'][side]={'z':g,'xy':list(c.xy),'stance':p['stance'],'anchor':p['anchor']}
   prev=last.get(side)
   if p['stance'] and prev is not None and prev['stance'] and prev['anchor']==p['anchor']:pin.append(math.dist(prev['xy'],list(c.xy)))
   last[side]=rec['feet'][side]
  rec['arms_deg']=[math.degrees(bone('upperarm_'+side).matrix_basis.to_quaternion().angle) for side in 'lr']
  rec['rest_pose_flag']=all(min(x,360-x)<5 for x in rec['arms_deg'])
  rec['grip_constraint_target']=w.constraints[0].target==a
 else:
  assert all(not mesh[k].hide_render for k in ['dracaene','lindverne']) and mesh['eldreda'].hide_render and pmesh.hide_render and O['TITAN.body'].hide_render,(f,O['TITAN.body'].hide_render)
  rec['pmx']={}
  for k,o in mesh.items():
   vv,tt=geom([o]);ar=rest_arm(k);rec['pmx'][k]={'projection':pbox(s.camera,vv[::8]),'arms_deg':ar,'rest_pose_flag':all(min(x,360-x)<5 for x in ar),'mouth_sum':sum(float(o.data.shape_keys.key_blocks[n].value) for n in 'あいうえお' if n in o.data.shape_keys.key_blocks)}
  pv,ps,pt=geom([pmesh],0,True)
  # Test the blade material against all 3 native deforming bodies. The shaft
  # and grip contact intentionally excluded from this metric and separately noted.
  rec['pole_blade_body_pairs']={};rec['pole_outside_palm_pairs']={};rec['pole_pair_max_palm_dist_m']={}
  ph=pa['eldreda'].pose.bones[axes['eldreda']['hand.R']['bone']]
  palm=pa['eldreda'].matrix_world@(ph.head+(ph.tail-ph.head)*.39)
  rec['prop_grip_error_m']=(props.matrix_world@V((.824,0,1.3682))-palm).length
  for k,o in mesh.items():
   bv,bs,bt=geom([o],tri=True);hits=pt.overlap(bt)
   ds=[max((sum((pv[z] for z in ps[i]),V())/3-palm).length,(sum((bv[z] for z in bs[j]),V())/3-palm).length) for i,j in hits]
   rec['pole_blade_body_pairs'][k]=len(hits)
   rec['pole_outside_palm_pairs'][k]=sum(d>.12 for d in ds)
   rec['pole_pair_max_palm_dist_m'][k]=max(ds,default=0)
 rows.append(rec)
 if f%15==2:print('VERIFY',f,rec['camera'],rec.get('steel_body_pairs'),rec.get('pole_blade_body_pairs'),flush=True)
boss=[x for x in rows if x['f']<405];girls=[x for x in rows if x['f']>=405]
ft=[p for x in boss for p in x['feet'].values()]
summary={'frames':len(rows),'markers':markers,'override_count':len(O),'armature_scale':list(a.matrix_world.to_scale()),'bone_count':len(a.pose.bones),'native_targets':len(targets),'driver_targets':len(drivers),'source_sha_match':{k:sha(Path(k))==v for k,v in build['input_sha256'].items()},
 'titan_steel_collision_frames':sum(x['steel_body_pairs']>0 for x in boss),'titan_steel_max_pairs':max(x['steel_body_pairs'] for x in boss),'steel_ground_min_z':min(x['steel_lowest_z'] for x in boss),
 'titan_support_samples':sum(p['stance'] for p in ft),'titan_support_gap_minmax':[min(p['z'] for p in ft if p['stance']),max(p['z'] for p in ft if p['stance'])],'titan_max_support_drift_m':max(pin),'titan_foot_penetration_samples':sum(p['z']<-.005 for p in ft),
 'titan_rest_pose_flags':sum(x['rest_pose_flag'] for x in boss),'pmx_rest_pose_flags':sum(v['rest_pose_flag'] for x in girls for v in x['pmx'].values()),
 'pole_blade_collision_frames':sum(any(v>0 for v in x['pole_blade_body_pairs'].values()) for x in girls),'pole_blade_max_pairs':max(sum(x['pole_blade_body_pairs'].values()) for x in girls),'prop_grip_error_max_m':max(x['prop_grip_error_m'] for x in girls),
 'pole_outside_palm_collision_frames':sum(any(v>0 for v in x['pole_outside_palm_pairs'].values()) for x in girls),'pole_pair_max_palm_dist_m':max(v for x in girls for v in x['pole_pair_max_palm_dist_m'].values()),'eldreda_off_camera':True,'body_linked':True,'armature_linked':True,'input_images_movie_or_sequence':[(i.name,i.source) for i in bpy.data.images if i.source in ('MOVIE','SEQUENCE')],'rows':rows}
(W/'witness/verify.json').write_text(json.dumps(summary,indent=2))
print('SUMMARY',json.dumps({k:v for k,v in summary.items() if k!='rows'}),flush=True)

