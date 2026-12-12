import bpy,math,json,statistics,hashlib
from pathlib import Path
from mathutils import Vector as V,Matrix as M
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
D=json.loads((W/'witness/bake.json').read_text());bake={r['f']:r for r in D['rows']};over={o.override_library.reference.name:o for o in s.objects if o.override_library}
a=over['TITAN_RIG'];r=over['TITAN_ROOT'];sw=over['TITAN_SWORD_GRIP'];tm=over['TITAN.body']
body=[o for o in r.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render];sword=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render];steel=[o for o in sword if 'Sable' in o.name or 'Cobertor' in o.name]
h=O['SB_LINDVERNE'];ha=O['林德薇恩_arm'];hm=O['林德薇恩_mesh'];hw=O['武器_mesh.001'];hp=O['SB_LINDVERNE_PROP'];dm=O['德蕾琪娜_mesh'];dr=O['SB_DRACAENE'];da=O['德蕾琪娜_arm']
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
hb={k:ha.pose.bones[v['bone']] for k,v in json.loads((P/'lindverne/axes.json').read_text())['axes'].items()};db={k:da.pose.bones[v['bone']] for k,v in json.loads((P/'dracaene/axes.json').read_text())['axes'].items()}
def tb(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def U():bpy.context.view_layer.update()
def geom(obs,tree=True):
 if not isinstance(obs,(list,tuple)):obs=[obs]
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.data;off=len(v);v.extend(e.matrix_world@p.co for p in me.vertices)
  if tree:
   me.calc_loop_triangles();t.extend(tuple(off+i for i in q.vertices) for q in me.loop_triangles)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True) if tree else None
def bbox(v):
 p=[world_to_camera_view(s,s.camera,q) for q in v[::8]];p=[(q.x,1-q.y) for q in p if q.z>.04]
 if not p:return None
 def q(x,frac):
  t=sorted(x);return t[int(frac*(len(t)-1))]
 lo=[q([x[k] for x in p],.005) for k in (0,1)];hi=[q([x[k] for x in p],.995) for k in (0,1)]
 x=[max(0,min(1,v)) for v in lo];y=[max(0,min(1,v)) for v in hi]
 if y[0]<=x[0] or y[1]<=x[1]:return {'bbox':x+y,'h':0,'w':0,'u':(x[0]+y[0])/2,'v':(x[1]+y[1])/2,'raw_bbox':lo+hi}
 return {'bbox':x+y,'h':y[1]-x[1],'w':y[0]-x[0],'u':(x[0]+y[0])/2,'v':(x[1]+y[1])/2,'raw_bbox':lo+hi}
def feet(v,ids):
 return {k:{'gap':min(v[i].z for i in ii),'xy':list((sum((v[i] for i in ii),V())/len(ii)).xy)} for k,ii in ids.items()}
def ov(a,b):return len(a.overlap(b))
def tp(n):return a.matrix_world@tb(n).head
def abduction(ar,u,e):
 w=ar.matrix_world@u.head;x=ar.matrix_world@e.head;v=(x-w).normalized();return math.degrees(math.acos(max(-1,min(1,v.dot(V((0,0,-1)))))))
def hand_spread(ar,b):
 return max(abduction(ar,b['upper_arm.'+k],b['forearm.'+k]) for k in 'LR')
# Don't count hidden actors as cross collision. All visible body/sword actual native meshes.
rows=[]
for f in range(730,991):
 s.frame_set(f);U();bv,bt=geom(body);sv,st=geom(steel);wv,wt=geom(sword);hv=not hm.hide_render;dv=not dm.hide_render
 tv,_=geom(tm,False);ft=feet(tv,D['titan_sole_ids'])
 row={'f':f,'shot':s.camera.name,'titan_box':bbox(bv),'titan_sword_box':bbox(wv),'titan_root':list(r.matrix_world.translation),'sword_center':list(sw.matrix_world.translation),'sword_matrix':[list(x) for x in sw.matrix_world],'camera_matrix':[list(x) for x in s.camera.matrix_world],'lens':s.camera.data.lens,
 'titan_own_steel_pairs':ov(st,bt),'titan_min_z':min(p.z for p in bv),'titan_sword_min_z':min(p.z for p in wv),'titan_feet':ft,'titan_twohand':a['TwoHandGrip'],'titan_right_arm_angle':abduction(a,tb('upperarm_r'),tb('lowerarm_r')),'titan_left_arm_angle':abduction(a,tb('upperarm_l'),tb('lowerarm_l')),'hero_visible':hv,'dracaene_visible':dv}
 if f<990:
  for k,x in ft.items():x['stance']=bake[f]['titan_feet'][k]['stance']
 else:
  for k,x in ft.items():x['stance']=None
 if hv:
  hpv,hbt=geom(hm);wp,wbt=geom(hw);tip=wp[D['tip_index']];gap=st.find_nearest(tip)[3];ft=feet(hpv,D['hero_sole_ids'])
  for k,x in ft.items():x['stance']=bake.get(f,{}).get('hero_feet',{}).get(k,{}).get('stance')
  socket=hp.matrix_world@V(D['socket']);p=hb['hand.R'];palm=ha.matrix_world@(p.head+.35*(p.tail-p.head))
  em=hw.evaluated_get(bpy.context.evaluated_depsgraph_get()).data;em.calc_loop_triangles();tris=[tuple(t.vertices) for t in em.loop_triangles];inv=hp.matrix_world.inverted();loc=[inv@q for q in wp];blade_ids={i for i,t in enumerate(tris) if all(loc[j].x<-.28 for j in t)};far_ids={i for i,t in enumerate(tris) if ((wp[t[0]]+wp[t[1]]+wp[t[2]])/3-socket).length>.13};pairs=wbt.overlap(hbt);row['hero_blade_self']=sum(i in blade_ids for i,j in pairs);row['hero_outside_grip']=sum(i in far_ids for i,j in pairs)
  row.update({'hero_box':bbox(hpv),'hero_sword_box':bbox(wp),'hero_root':list(h.matrix_world.translation),'hero_sole':ft,'hero_arm_angles':{k:abduction(ha,hb['upper_arm.'+k],hb['forearm.'+k]) for k in 'LR'},'hero_tip':list(tip),'gap_m':gap,'hero_grip_m':(socket-palm).length,'hero_wrist_chain_m':(ha.matrix_world@p.head-ha.matrix_world@hb['forearm.R'].tail).length,
    'hero_vs_titan_body':ov(hbt,bt),'hero_sword_vs_titan_body':ov(wbt,bt),'hero_body_vs_titan_sword':ov(hbt,wt),'sword_vs_sword':ov(wbt,wt),'hero_sword_self':ov(wbt,hbt),'hero_min_z':min(p.z for p in hpv),'hero_sword_min_z':min(p.z for p in wp)})
 if dv:
  p,bb=geom(dm);row.update({'dracaene_box':bbox(p),'dracaene_body_vs_titan':ov(bb,bt),'dracaene_body_vs_titan_sword':ov(bb,wt),'dracaene_arm_angles':{k:abduction(da,db['upper_arm.'+k],db['forearm.'+k]) for k in 'LR'},'dracaene_min_z':min(v.z for v in p)})
 rows.append(row)
 if f%20==10 or f in D['contacts'] or f in [761,779,796,836,852,955,989,990]:print('QA',f,'shot',row['shot'],'gap',row.get('gap_m'),'own',row['titan_own_steel_pairs'],'cross',[row.get(k) for k in ('hero_vs_titan_body','hero_sword_vs_titan_body','hero_body_vs_titan_sword','sword_vs_sword')],'titan_z',row['titan_min_z'],'hero_z',row.get('hero_min_z'),flush=True)
v=rows[:-1];c=next(x for x in v if x['f']==743)
sumry={'n':len(v),'cuts':[x['f'] for i,x in enumerate(v) if i and x['shot']!=v[i-1]['shot']],'contact_gaps':{str(f):v[f-730]['gap_m'] for f in D['contacts']},'override_count':len(over),'bone_count':len(a.pose.bones),'all_meshes_linked':all(o.data.library for o in body+sword),'sword_childof_target':sw.constraints[0].target==a,'titan_min_z':min(x['titan_min_z'] for x in v),'titan_sword_min_z':min(x['titan_sword_min_z'] for x in v),'hero_grip_max_m':max(x.get('hero_grip_m',0) for x in v),'hero_chain_max_m':max(x.get('hero_wrist_chain_m',0) for x in v)}
for k in ['titan_own_steel_pairs','hero_vs_titan_body','hero_sword_vs_titan_body','hero_body_vs_titan_sword','sword_vs_sword','hero_sword_self','hero_blade_self','hero_outside_grip','dracaene_body_vs_titan','dracaene_body_vs_titan_sword']:
 q=[x for x in v if x.get(k,0)>0];sumry[k]={'n':len(q),'max':max((x[k] for x in q),default=0),'frames':[x['f'] for x in q]}
for label,sides in [('titan_feet','lr'),('hero_sole','LR')]:
 for k in sides:
  q=[x for x in v if x.get(label,{}).get(k,{}).get('stance')]
  if not q:continue
  z=[x[label][k]['gap'] for x in q];steps=[math.dist(x[label][k]['xy'],y[label][k]['xy']) for x,y in zip(q,q[1:]) if y['f']==x['f']+1];sumry[label+'_'+k]={'n':len(q),'min':min(z),'max':max(z),'negative':sum(x<0 for x in z),'max_step':max(steps,default=0)}
# f990 source matrix equality, and seam f989 -> f990 velocity. Use actual original native f990/991 matrices.
sh=json.loads((W/'witness/shield_start.json').read_text());q=rows[-1];p=rows[-2];orig=sh['990']
def md(a,b):return max(abs(x-y) for A,B in zip(a,b) for x,y in zip(A,B))
sumry['boundary990']={'root_translation_m':math.dist(q['titan_root'],orig['root']['location']),'sword_matrix_max_abs':md(q['sword_matrix'],orig['sword']['matrix']),'camera_matrix_max_abs':md(q['camera_matrix'],orig['camera']['matrix']),'lens_delta':q['lens']-orig['lens'],'incoming_root_delta':list(V(q['titan_root'])-V(p['titan_root'])),'outgoing_root_delta':list(V(sh['991']['root']['location'])-V(orig['root']['location'])),'incoming_sword_center_step_m':math.dist(q['sword_center'],p['sword_center'])}
(W/'witness/verify.json').write_text(json.dumps({'summary':sumry,'rows':rows},indent=2));print('SUMMARY',json.dumps(sumry,ensure_ascii=False),flush=True)

