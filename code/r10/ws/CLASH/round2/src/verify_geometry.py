import bpy,json,math,statistics,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects;G=json.loads((W/'witness/geometry.json').read_text())
rig=O['艾尔妲_arm'];hero=O['SB_ELDREDA'];weapon=O['武器_mesh'];prop=O['SB_ELDREDA_PROP'];sword=O['PLACEHOLDER sword rig'];mh=O['艾尔妲_mesh'];blade_idx=G['tip_index'];blades=[O['PLACEHOLDER sword steel '+k] for k in ('positive','negative')]
body=[O['PLACEHOLDER '+k] for k in ['torso','pelvis','head','upper L','upper R','fore L','fore R','hand L','hand R','thigh L','thigh R','shin L','shin R','planted boot L','planted boot R']]
def at(f):
 n=math.floor(f);s.frame_set(n,subframe=f-n);bpy.context.view_layer.update()
def geometry(o,mat=None):
 q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());q.data.calc_loop_triangles();v=[q.matrix_world@v.co for v in q.data.vertices];p=[tuple(t.vertices) for t in q.data.loop_triangles if mat is None or q.data.polygons[t.polygon_index].material_index==mat]
 return v,BVHTree.FromPolygons(v,p,all_triangles=True)
def count(a,bs):return sum(len(a.overlap(b)) for b in bs)
rows=[];body_rows=[]
for f in sorted(set(range(487,730))|{603+i/4 for i in range(45)}):
 at(f);v,a=geometry(weapon,0);tip=v[blade_idx];bb=[geometry(o) for o in blades];d=min(z[1].find_nearest(tip)[3] for z in bb)
 hands={k:(O['PLACEHOLDER hand '+k].matrix_world.translation-(sword.matrix_world@Vector((0,0,.11*(1 if k=='L' else -1))))).length for k in 'LR'}
 boots={k:O['PLACEHOLDER planted boot '+k].matrix_world.translation.copy() for k in 'LR'}
 row={'f':f,'camera':s.camera.name,'tip':list(tip),'blade_gap_m':d,'blade_overlap_pairs':count(a,[z[1] for z in bb]),'proxy_sword_min_z':min(p.z for z,_ in bb for p in z),'proxy_hands_gap_m':hands,'proxy_boots':{k:list(p) for k,p in boots.items()},'hero_root':list(hero.matrix_world.translation),'boss_root':list(O['PLACEHOLDER Thanos body root'].matrix_world.translation),'light_W':O['R10 collision local blue'].data.energy}
 # body intersection check in full C sequence at all integer frames, and +/-5 samples at quarter frames
 if f>=588:
  hv,ht=geometry(mh);bt=[geometry(o)[1] for o in body]
  row['hero_body_vs_proxy_body_pairs']=count(ht,bt)
  row['hero_body_vs_proxy_steel_pairs']=count(ht,[z[1] for z in bb])
  # own hand/proxy hand collisions excluded from proxy weapon versus hero prop (must not be hit)
  row['hero_weapon_vs_proxy_body_pairs']=count(a,bt)
 rows.append(row)
 if f in [487,563,588,607,671,729]:
  cam=s.camera;uv=world_to_camera_view(s,cam,tip);print('CANARY',f,cam.name,round(d*1000,3),row['blade_overlap_pairs'],[round(uv.x,3),round(1-uv.y,3)],flush=True)
integers=[x for x in rows if int(x['f'])==x['f']];cs=[x for x in rows if 607<=x['f']<=609];rr=[x for x in integers if x['f']>=588]
def maxval(key,rs=rows):return max((r[key],r['f']) for r in rs if key in r)
contact=next(x for x in rows if x['f']==607)
meta={'n_integer':len(integers),'n_subframe':len(rows)-len(integers),'contact':contact,'max_blade_overlap_integer':maxval('blade_overlap_pairs',integers),'max_blade_overlap_sampled':maxval('blade_overlap_pairs'),'min_sword_z':min((x['proxy_sword_min_z'],x['f']) for x in rows),'max_proxy_grip_m':max((max(x['proxy_hands_gap_m'].values()),x['f']) for x in integers),'hitstop_tip_drift_m':max(math.dist(x['tip'],contact['tip']) for x in cs),'max_hero_vs_proxy_body_pairs':maxval('hero_body_vs_proxy_body_pairs',rr),'max_hero_body_vs_sword_pairs':maxval('hero_body_vs_proxy_steel_pairs',rr),'max_hero_weapon_vs_proxy_body_pairs':maxval('hero_weapon_vs_proxy_body_pairs',rr),'body_intersection_frames':{k:[x['f'] for x in rr if x[k]>0] for k in ['hero_body_vs_proxy_body_pairs','hero_body_vs_proxy_steel_pairs','hero_weapon_vs_proxy_body_pairs']},'blade_intersection_frames':[x['f'] for x in rows if x['blade_overlap_pairs']]}
for k in 'LR':
 g=[x for x in G['rows'] if x['feet'][k]['stance']]
 meta['hero_'+k]={'stance_n':len(g),'min_gap_m':min(x['feet'][k]['gap_m'] for x in g),'max_gap_m':max(x['feet'][k]['gap_m'] for x in g),'max_adjacent_stance_slide_m':max(math.dist(x['feet'][k]['xy'],y['feet'][k]['xy']) for x,y in zip(g,g[1:]) if y['f']==x['f']+1),'max_hand_grip_m':max(x['hand_socket_m'][k] for x in G['rows'] if k=='R' or x.get('left_grip_influence',1)>=.999),'max_wrist_chain_m':max(x['wrist_chain_gap_m'][k] for x in G['rows'])}
 boots=[x for x in integers if abs(x['proxy_boots'][k][2]-.09)<1e-6]
 meta['proxy_'+k]={'stance_n':len(boots),'max_adjacent_stance_slide_m':max(math.dist(x['proxy_boots'][k][:2],y['proxy_boots'][k][:2]) for x,y in zip(boots,boots[1:]) if y['f']==x['f']+1)}
meta['min_blade_forward_dot_combat']=min(x['blade_forward_dot'] for x in G['rows'] if x['f']>=588)
base=json.loads((W.parent/'witness/independent_geometry.json').read_text())['rows']; b={x['f']:x for x in base}; c=[x for x in rows if x['f']>=588 and x['f'] in b]
meta['combat_invariance']={k:max(math.dist(x[k],b[x['f']][k]) for x in c) for k in ['tip','hero_root','boss_root']}
meta['camera_cuts']=[x['f'] for i,x in enumerate(integers) if i and x['camera']!=integers[i-1]['camera']]
meta['incoming_mps_606_607']={'hero_tip_x':(contact['tip'][0]-next(x for x in rows if x['f']==606)['tip'][0])*30,'proxy_root_x':(contact['boss_root'][0]-next(x for x in rows if x['f']==606)['boss_root'][0])*30}
meta['precontact_min_gap_m']=min(x['blade_gap_m'] for x in integers if x['f']<607)
meta['prelight_max_w']=max(x['light_W'] for x in integers if x['f']<607)
meta['constraint_graph']={k:[{'type':c.type,'target':c.target.name if getattr(c,'target',None) else None,'influence':c.influence} for c in O[k].constraints] for k in ['SB_ELDREDA_PROP','CLASH/hand_socket_L','CLASH/hand_socket_R']}
(W/'witness/independent_geometry.json').write_text(json.dumps({'summary':meta,'rows':rows},indent=2));print(json.dumps(meta,indent=2),flush=True)

