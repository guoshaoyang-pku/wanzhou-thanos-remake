"""R5 QA.  Blender -b clash_R5.blend --python src/verify_r5.py -- out.json [fponly]
fponly: just write per-frame fingerprints (run on R4 too, then compare outside f588-701)."""
import bpy,json,math,sys,hashlib,array
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
W=Path(__file__).resolve().parents[1]
a=sys.argv[sys.argv.index('--')+1:];OUT=Path(a[0]);FPONLY=len(a)>1 and a[1]=='fponly'
s=bpy.context.scene;O=bpy.data.objects
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
ta=over['TITAN_RIG'];tr=over['TITAN_ROOT'];sw=over['TITAN_SWORD_GRIP']
hero=O['SB_ELDREDA'];ha=O['艾尔妲_arm'];hm=O['艾尔妲_mesh'];hp=O['SB_ELDREDA_PROP'];hw=O['武器_mesh']
def U():bpy.context.view_layer.update()
def setf(f):
 i=math.floor(f);s.frame_set(i,subframe=f-i);U()
# ---------------- fingerprint (A/B/D/E must equal R4)
DYN=[o for o in [hero,ha,hp,hw,O['CLASH/primary_right_grip_driver'],tr,ta,sw]+[o for o in s.objects if o.type in('CAMERA','LIGHT')]]
RAW=array.array('f')
def fp(f):
 setf(f);v=array.array('d');c=s.camera
 v.extend(x for r in c.matrix_world for x in r);v.append(c.data.lens)
 for o in DYN:
  v.extend(x for r in o.matrix_world for x in r);v.append(float(o.hide_render))
  if o.type=='ARMATURE':
   for b in o.pose.bones:v.extend(x for r in b.matrix for x in r)
  if o.type=='LIGHT':v.append(o.data.energy)
 RAW.extend(array.array('f',v));return c.name+':'+str(len(v))
fps={f:fp(f) for f in range(487,730)}
(OUT.parent/(OUT.stem+'_state.f32')).write_bytes(RAW.tobytes())
if FPONLY:
 OUT.write_text(json.dumps(fps,indent=0));print('FP_OK',flush=True);sys.exit(0)
G2=json.loads((W.parent/'round2/witness/geometry.json').read_text());BK=json.loads((W.parent/'round4/witness/bake.json').read_text())
names=json.loads((W.parent/'round4/witness/link_names.json').read_text())
tipidx=G2['tip_index'];CP=V(BK['contact_local']);SOCK={k:V(v) for k,v in G2['weapon_socket_local'].items()}
body=[over[n] for n in names['body_meshes'] if n!='Icosphere'];steels=[over[n] for n in ['Line001_Sable_0','Line003_Sable_0']];swobjs=[over[n] for n in names['sword_meshes']]
def geo(objs,mat=None,ids=None):
 if not isinstance(objs,(list,tuple)):objs=[objs]
 v=[];t=[]
 for o in objs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;off=len(v);v.extend(e.matrix_world@x.co for x in m.vertices)
  m.calc_loop_triangles();t.extend(tuple(off+i for i in q.vertices) for q in m.loop_triangles if (mat is None or m.polygons[q.polygon_index].material_index==mat) and (ids is None or all(i in ids for i in q.vertices)))
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def foot(v,idx):
 p=[v[i] for i in idx];return min(x.z for x in p),sum(p,V())/len(p)
TF=BK['foot_ids'];HF=G2['foot_ids']
gi=hw.vertex_groups[G2['blade_group']].index
BLADE={v.index for v in hw.data.vertices if any(g.group==gi and g.weight>.5 for g in v.groups)}
_h=hm.data;_h.calc_loop_triangles();HTRI=[tuple(q.vertices) for q in _h.loop_triangles]
_m=hw.data;_m.calc_loop_triangles();WTRI=[tuple(q.vertices) for q in _m.loop_triangles]
rows=[]
fs=sorted(set(range(586,704))|{603+i/4 for i in range(20)})
for f in fs:
 setf(f);hv,ht=geo(hw,0);tip=hv[tipidx];sv,st=geo(steels);bv,bt=geo(body);whole=geo(swobjs)[1];hb,hbt=geo(hm)
 g=st.find_nearest(tip)
 # spear vs own body, excluding 10 cm around both hand sockets (palm/shaft contact)
 wv,wt_all=geo(hw);sock=[hp.matrix_world@SOCK[k] for k in 'RL'];_,headt=geo(hw,ids=BLADE)
 shaft_far=0
 for i,j in wt_all.overlap(hbt):
  c=sum((hb[k] for k in HTRI[j]),V())/3      # body triangles are small: locate the overlap on the body side
  if min((c-q).length for q in sock)>.12:shaft_far+=1
 r={'f':f,'camera':s.camera.name,'tip':list(tip),'blade_gap_m':g[3],'tip_to_contact_m':(tip-sw.matrix_world@CP).length,
  'spear_blade_vs_steel':len(ht.overlap(st)),'spear_vs_titan_sword':len(ht.overlap(whole)),'spear_vs_titan_body':len(ht.overlap(bt)),
  'hero_body_vs_titan_sword':len(hbt.overlap(whole)),'hero_body_vs_titan_body':len(hbt.overlap(bt)),'titan_steel_vs_own_body':len(st.overlap(bt)),
  'spearhead_vs_hero_body':len(headt.overlap(hbt)),'spear_shaft_vs_hero_body_outside_grips':shaft_far,'titan_root':list(tr.matrix_world.translation),'hero_root':list(hero.matrix_world.translation),
  'sword_min_z':min(x.z for x in sv)}
 if f==int(f):
  tv,_=geo(over['TITAN.body']);r['feet_titan']={k:foot(tv,TF[k]) for k in 'lr'};r['feet_hero']={k:foot(hb,HF[k]) for k in 'LR'}
  r['feet_titan']={k:{'gap':x[0],'xy':list(x[1].xy)} for k,x in r['feet_titan'].items()};r['feet_hero']={k:{'gap':x[0],'xy':list(x[1].xy)} for k,x in r['feet_hero'].items()}
  # rest-pose (T/A-pose) detector: upper arms within 8 deg of rest and spine at rest
  def dev(arm,bn):
   b=arm.pose.bones[bn];return math.degrees((b.matrix.to_3x3()@V((0,1,0))).angle(b.bone.matrix_local.to_3x3()@V((0,1,0))))
  tbn=lambda n:next(p.name for p in ta.pose.bones if p.name.startswith(n+'_'))
  r['rest_dev_deg']={'hero_armR':dev(ha,'右腕'),'hero_armL':dev(ha,'左腕'),'titan_armR':dev(ta,tbn('upperarm_r')),'titan_armL':dev(ta,tbn('upperarm_l'))}
  r['hero_wrist_chain_m']={k:(ha.matrix_world@ha.pose.bones[k+'手首'].head-ha.matrix_world@ha.pose.bones[k+'ひじ'].tail).length for k in '右左'}
 rows.append(r)
 if f in (588,597,603,606,607,608,620,640,665,680,701):print('CHK',f,{k:(round(v,4) if isinstance(v,float) else v) for k,v in r.items() if k in ('blade_gap_m','spear_blade_vs_steel','spear_vs_titan_sword','spear_vs_titan_body','hero_body_vs_titan_sword','hero_body_vs_titan_body','titan_steel_vs_own_body','spearhead_vs_hero_body','spear_shaft_vs_hero_body_outside_grips')},flush=True)
C=[r for r in rows if 588<=r['f']<=701];CI=[r for r in C if r['f']==int(r['f'])]
summ={}
for k in ['spear_blade_vs_steel','spear_vs_titan_sword','spear_vs_titan_body','hero_body_vs_titan_sword','hero_body_vs_titan_body','titan_steel_vs_own_body','spearhead_vs_hero_body','spear_shaft_vs_hero_body_outside_grips']:
 summ[k]={'max':max(r[k] for r in C),'frames':[r['f'] for r in C if r[k]]}
bind=[r for r in CI if 607<=r['f']<=665]
summ['contact_f607_gap_m']=next(r['blade_gap_m'] for r in CI if r['f']==607)
summ['bind_max_gap_m']=max(r['blade_gap_m'] for r in bind)
summ['bind_tip_to_authored_contact_max_m']=max(r['tip_to_contact_m'] for r in bind)
summ['precontact_min_gap_m']=min(r['blade_gap_m'] for r in rows if r['f']<607)
summ['sword_min_z']=min(r['sword_min_z'] for r in C)
cams=[(r['f'],r['camera']) for r in rows if r['f']==int(r['f'])];summ['cuts']=[f for (f,c),(g,d) in zip(cams[1:],cams) if c!=d]
# feet: stance = gap<1cm; slip = xy drift between consecutive stance frames
def feet(name,sides):
 out={}
 for k in sides:
  st=[(r['f'],r['feet_'+name][k]) for r in CI if r['feet_'+name][k]['gap']<.010]
  slip=[math.dist(a['xy'],b['xy']) for (f1,a),(f2,b) in zip(st,st[1:]) if f2==f1+1]
  out[k]={'stance_frames':len(st),'min_gap_m':min(r['feet_'+name][k]['gap'] for r in CI),'max_stance_slip_m':max(slip,default=0)}
 return out
summ['feet_hero']=feet('hero','LR');summ['feet_titan']=feet('titan','lr')
summ['rest_pose_min_dev_deg']={k:min(r['rest_dev_deg'][k] for r in CI) for k in CI[0]['rest_dev_deg']}
summ['hero_wrist_chain_max_m']={k:max(r['hero_wrist_chain_m'][k] for r in CI) for k in '右左'}
def spd(key,a,b):
 r1=next(r for r in CI if r['f']==a);r2=next(r for r in CI if r['f']==b);return math.dist(r1[key],r2[key])/((b-a)/30)
summ['speeds_m_s']={'hero_588_597':spd('hero_root',588,597),'hero_597_606':spd('hero_root',597,606),'titan_588_606':spd('titan_root',588,606),'hero_666_701':spd('hero_root',666,701),'titan_666_701':spd('titan_root',666,701)}
summ['fingerprints']=fps
OUT.write_text(json.dumps({'summary':summ,'rows':rows},indent=1,default=list))
print(json.dumps({k:v for k,v in summ.items() if k!='fingerprints'},indent=1,default=list),flush=True)
