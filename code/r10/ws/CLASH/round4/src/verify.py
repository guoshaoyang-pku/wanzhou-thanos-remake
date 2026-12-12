import bpy,json,math,statistics,hashlib
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
D=json.loads((W/'witness/bake.json').read_text());base=json.loads((W.parent/'round2/witness/geometry.json').read_text());source={r['f']:r for r in base['rows']}
names=json.loads((W/'witness/link_names.json').read_text());over={o.override_library.reference.name:o for o in s.objects if o.override_library}
assert all(n in over for n in ['TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP'])
root=over['TITAN_ROOT'];arm=over['TITAN_RIG'];sword=over['TITAN_SWORD_GRIP'];body=[over[n] for n in names['body_meshes'] if n!='Icosphere'];steels=[over[n] for n in ['Line001_Sable_0','Line003_Sable_0']];swobjs=[over[n] for n in names['sword_meshes']];cyl=over['Cylinder001_Empunadura_0']
assert root.override_library and arm.override_library and sword.override_library
assert arm.data.library and all(o.data.library for o in body+swobjs)
assert sword.constraints[0].target==arm
assert not any(o.library and o.name in names['names'] for o in s.objects)
assert not any(o.type in ('CAMERA','LIGHT') and o.override_library and o.override_library.reference.library==arm.override_library.reference.library for o in s.objects)
print('LINK_OK',len(over),'data_library',arm.data.library.filepath,flush=True)
hr=O['SB_ELDREDA'];ha=O['艾尔妲_arm'];hm=O['艾尔妲_mesh'];hw=O['武器_mesh'];hp=O['SB_ELDREDA_PROP']
tipidx=base['tip_index'];bake={r['f']:r for r in D['rows']};cp=V(D['contact_local'])
def bone(n):return next(p for p in arm.pose.bones if p.name==n or p.name.startswith(n+'_'))
def U():bpy.context.view_layer.update()
def setf(f):
 i=math.floor(f);s.frame_set(i,subframe=f-i);U()
def geo(objs,mat=None,tree=True):
 if not isinstance(objs,(list,tuple)):objs=[objs]
 v=[];t=[]
 for o in objs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;off=len(v)
  v.extend(e.matrix_world@x.co for x in m.vertices)
  if tree:
   m.calc_loop_triangles();t.extend(tuple(off+i for i in a.vertices) for a in m.loop_triangles if mat is None or m.polygons[a.polygon_index].material_index==mat)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True) if tree else None
def overlap(a,b):return len(a.overlap(b))
def uv(p):
 a=world_to_camera_view(s,s.camera,p);return [a.x,1-a.y,a.z]
def q(a,p):
 a=sorted(a);v=p*(len(a)-1);i=int(v);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(v-i)
def box(v):
 p=[uv(x) for x in v[::10]];p=[x for x in p if x[2]>.05]
 if not p:return None
 a=[q([x[k] for x in p],.005) for k in (0,1)];b=[q([x[k] for x in p],.995) for k in (0,1)]
 lo=[max(0,min(1,x)) for x in a];hi=[max(0,min(1,x)) for x in b]
 return {'bbox':lo+hi,'raw_bbox':a+b,'h':max(0,hi[1]-lo[1]) if hi[0]>lo[0] else 0,'u':(lo[0]+hi[0])/2,'v':(lo[1]+hi[1])/2}
def screen_angle(a,b):
 a=uv(a);b=uv(b);return math.degrees(math.atan2((b[1]-a[1])*540,(a[0]-b[0])*960))
titanfeet=D['foot_ids'];herofeet=base['foot_ids']
def foot(v,idx):
 p=[v[i] for i in idx];c=sum(p,V())/len(p);return {'gap':min(x.z for x in p),'xy':list(c.xy)}
# Rig native hand-group surface audit, with signed nearest normals (a penetration proxy).
hids={}
for side,n in [('r','TITAN.body'),('l','TITAN.left_bare_forearm')]:
 o=over[n];ids={};palm=[]
 for v in o.data.vertices:
  a=[(o.vertex_groups[x.group].name,x.weight) for x in v.groups]
  if sum(w for name,w in a if name.startswith('hand_'+side+'_') or 'metacarpal_'+side+'_' in name)>.6:palm.append(v.index)
  for digit in ['thumb','index','middle','ring','pinky']:
   if sum(w for name,w in a if name.startswith(digit+'_') and '_'+side+'_' in name)>.6:ids.setdefault(digit,[]).append(v.index)
 hids[side]=(o,palm,ids)
def gripcheck(cyltree,side):
 o,palm,ids=hids[side];v,_=geo(o,tree=False)
 def stats(ii):
  d=[];neg=[]
  for i in ii:
   p,n,idx,r=cyltree.find_nearest(v[i])
   if p is not None:
    d.append(r);neg.append(min(0,(v[i]-p).dot(n)))
  if not d:return None
  return {'min':min(d),'within_10mm':sum(x<=.010 for x in d),'negative_depth_proxy':-min(neg)}
 return {'palm':stats(palm),'digits':{k:stats(ii) for k,ii in ids.items()}}
rows=[]
fs=sorted(set(range(487,730))|{603+i/4 for i in range(45)})
for f in fs:
 setf(f);hv,ht=geo(hw,0);tip=hv[tipidx];sv,st=geo(steels);bv,bt=geo(body)
 real,whole=geo(swobjs);gp,gt=geo(cyl)
 g=st.find_nearest(tip);actual=sword.matrix_world@cp
 row={'f':f,'camera':s.camera.name,'tip':list(tip),'blade_gap_m':g[3],'contact_point':list(actual),'tip_to_authored_contact_m':(tip-actual).length,'blade_overlap_pairs':overlap(ht,st),'hero_weapon_vs_titan_all_sword_pairs':overlap(ht,whole),
 'titan_own_steel_body_pairs':overlap(st,bt),'titan_sword_min_z':min(x.z for x in real),'titan_body_min_z':min(x.z for x in bv),
 'titan_root':list(root.matrix_world.translation),'hero_root':list(hr.matrix_world.translation),
 'light_W':O['R10 collision local blue'].data.energy,
 'titan_huv':box(bv),'titan_world_height':max(x.z for x in bv)-min(x.z for x in bv),
 'blade_angle_deg':screen_angle(sword.matrix_world@V((0,1.8,0)),sword.matrix_world@V((0,-1.8,0))),
 'blade_tip_uv':uv(tip),'titan_steel_contact_uv':uv(actual),'two_hand':float(arm['TwoHandGrip']),
 'ik_residual':{k:(arm.matrix_world@bone('foot_'+k).head-arm.matrix_world@bone('CTRL_Foot_IK.'+k.upper()).head).length for k in 'lr'}}
 # Cross-actor collisions at every sample including out-of-frame early shots.
 hb,hbt=geo(hm)
 row['hero_body_vs_titan_body_pairs']=overlap(hbt,bt)
 row['hero_weapon_vs_titan_body_pairs']=overlap(ht,bt)
 row['hero_body_vs_titan_sword_pairs']=overlap(hbt,whole)
 row['hero_body_vs_titan_steel_pairs']=overlap(hbt,st)
 if int(f)==f:
  v,_=geo(over['TITAN.body'],tree=False);row['feet_titan']={}
  for k in 'lr':
   row['feet_titan'][k]={**foot(v,titanfeet[k]),'stance':bake[f]['feet'][k]['stance']}
  row['feet_hero']={k:{**foot(hb,herofeet[k]),'stance':source[f]['feet'][k]['stance']} for k in 'LR'}
  row['hero_grip']={};row['hero_wrist_chain']={}
  for k,hn,en in [('L','左手首','左ひじ'),('R','右手首','右ひじ')]:
   h=ha.pose.bones[hn];e=ha.pose.bones[en]
   row['hero_grip'][k]=(ha.matrix_world@(h.head+.35*(h.tail-h.head))-hp.matrix_world@V(base['weapon_socket_local'][k])).length
   row['hero_wrist_chain'][k]=(ha.matrix_world@h.head-ha.matrix_world@e.tail).length
  # Actual native grip mesh nearest surface at every integer frame.
  row['titan_grip_surface']={k:gripcheck(gt,k) for k in 'rl'}
  row['hero_projection']=box(hb)
 rows.append(row)
 if f in [487,559,588,595,603,607,609,625,665,666,685,729]:
  print('CHECK',f,'gap',round(row['blade_gap_m']*1000,3),'bladepairs',row['blade_overlap_pairs'],'cross',[row[k] for k in ['hero_weapon_vs_titan_all_sword_pairs','hero_body_vs_titan_body_pairs','hero_weapon_vs_titan_body_pairs','hero_body_vs_titan_sword_pairs']],'ownsteel',row['titan_own_steel_body_pairs'],'h',row['titan_huv']['h'] if row['titan_huv'] else None,flush=True)
ints=[r for r in rows if int(r['f'])==r['f']];cs=[r for r in rows if 607<=r['f']<=609];contact=next(r for r in rows if r['f']==607)
summary={'n_integer':len(ints),'n_subframes':len(rows)-len(ints),'contact':contact,
 'contact_window_max_gap_m':max(r['blade_gap_m'] for r in cs),
 'hitstop_hero_tip_drift_m':max(math.dist(r['tip'],contact['tip']) for r in cs),
 'hitstop_titan_contact_drift_m':max(math.dist(r['contact_point'],contact['contact_point']) for r in cs),
 'linked_asset':arm.data.library.filepath,'override_count':len(over),'all_body_and_sword_mesh_data_linked':True,'two_hand_values':[min(r['two_hand'] for r in rows),max(r['two_hand'] for r in rows)],
 'hero_tip_max_delta_vs_R2_m':max(math.dist(r['tip'],source[r['f']]['tip']) for r in ints),
 'hero_tip_max_delta_vs_R2_combat_m':max(math.dist(r['tip'],source[r['f']]['tip']) for r in ints if r['f']>=588),
 'hero_root_max_delta_vs_R2_m':max(math.dist(r['hero_root'],source[r['f']]['hero_root']) for r in ints),
 'cuts':[r['f'] for i,r in enumerate(ints) if i and r['camera']!=ints[i-1]['camera']],
 'boss_height_f729':ints[-1]['titan_huv']['h'],
 'boss_height_world_f729':ints[-1]['titan_world_height'],
 'pre_contact_min_gap_m':min(r['blade_gap_m'] for r in ints if r['f']<607),
 'precontact_light_max_W':max(r['light_W'] for r in ints if r['f']<607),
 'min_titan_body_z':min(r['titan_body_min_z'] for r in rows),
 'min_sword_z':min(r['titan_sword_min_z'] for r in rows)}
for k in ['blade_overlap_pairs','hero_weapon_vs_titan_all_sword_pairs','hero_body_vs_titan_body_pairs','hero_weapon_vs_titan_body_pairs','hero_body_vs_titan_sword_pairs','hero_body_vs_titan_steel_pairs','titan_own_steel_body_pairs']:
 summary[k]={'max':max(r[k] for r in rows),'nonzero_count':sum(r[k]>0 for r in rows),'frames':[r['f'] for r in rows if r[k]]}
for name,sides in [('titan','lr'),('hero','LR')]:
 for k in sides:
  p=[r for r in ints if r['feet_'+name][k]['stance']];a=[r['feet_'+name][k]['gap'] for r in p]
  steps=[math.dist(r['feet_'+name][k]['xy'],n['feet_'+name][k]['xy']) for r,n in zip(p,p[1:]) if n['f']==r['f']+1]
  summary[name+'_'+k]={'stance_n':len(p),'min_gap_m':min(a),'max_gap_m':max(a),'negative':sum(g<0 for g in a),'max_step_m':max(steps,default=0)}
  if name=='hero':
   summary[name+'_'+k]['max_active_grip_m']=max(r['hero_grip'][k] for r in ints if k=='R' or source[r['f']].get('left_grip_influence',1)>=.999)
   summary[name+'_'+k]['max_chain_m']=max(r['hero_wrist_chain'][k] for r in ints)
  else:
   summary[name+'_'+k]['max_ik_residual_m']=max(r['ik_residual'][k] for r in rows)
   active=[r for r in ints if k=='r' or r['two_hand']>=.999]
   summary[name+'_'+k]['active_grip_frames']=len(active)
   summary[name+'_'+k]['max_palm_min_surface_m']=max(r['titan_grip_surface'][k]['palm']['min'] for r in active)
   summary[name+'_'+k]['max_thumb_penetration_proxy_m']=max(r['titan_grip_surface'][k]['digits']['thumb']['negative_depth_proxy'] for r in active)
   summary[name+'_'+k]['grip_frames_under_10mm']=sum(r['titan_grip_surface'][k]['palm']['min']<.010 for r in active)
summary['f607_projection']=contact['titan_huv'];summary['f607_angle_deg']=contact['blade_angle_deg']
(W/'witness/verify.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2))
print(json.dumps({k:v for k,v in summary.items() if k!='contact'},indent=2),flush=True)

