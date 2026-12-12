"""Independent reload; audit visible native meshes, every integer frame of combat."""
import bpy,math,json,time
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view as uv
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;B=bpy.data.objects
la=B['林德薇恩_arm'];lm=B['林德薇恩_mesh'];lr=B['SB_LINDVERNE'];ta=B['TITAN_RIG'];tr=B['TITAN_ROOT'];ts=B['TITAN_SWORD_GRIP'];pr=B['SB_LINDVERNE_PROP'];pm=B['武器_mesh'];driver=B['SEG5/L wrist socket']
tc=[o for o in tr.children_recursive if o.type=='MESH' and not o.hide_render and o.name!='TITAN.helmet'];tw=[o for o in ts.children_recursive if o.type=='MESH'];tb=[o for o in tw if o.name.startswith('Line')]
assert tc and tw and tb
def geom(obs):
 vv=[];tri=[]
 dep=bpy.context.evaluated_depsgraph_get()
 for o in obs:
  ob=o.evaluated_get(dep);me=ob.to_mesh();off=len(vv);vv.extend(ob.matrix_world@v.co for v in me.vertices);me.calc_loop_triangles();tri.extend(tuple(off+i for i in t.vertices) for t in me.loop_triangles);ob.to_mesh_clear()
 return vv,tri,BVHTree.FromPolygons(vv,tri,all_triangles=True)
def farcount(g1,g2,grip=None):
 v,tri,bt=g1;pairs=bt.overlap(g2[2])
 if grip is None:return len(pairs)
 return sum(1 for i,j in pairs if (sum((v[k] for k in tri[i]),V())/3-grip).length>.105)
def min_dist(p,g):
 r=g[2].find_nearest(p)
 return None if r[0] is None else r[3]
def head(a):return sum((a.matrix_world@a.pose.bones[k].head for k in ('左目','右目')),V())*.5
def tpose_arm(a):
 # shoulder-to-elbow vector normalized against world horizontal; if both
 # upper arms near horizontal and extend in opposite lateral directions relative root, flag.
 r=a.parent.matrix_world.to_quaternion().inverted()
 d=[]
 for n in ['左腕','右腕']:
  p=a.pose.bones[n];d.append(r@(a.matrix_world.to_3x3()@(p.tail-p.head)).normalized())
 return bool(all(abs(x.z)<.20 and abs(x.x)>.83 for x in d) and d[0].x*d[1].x<0)
def bound(v,c):
 p=[uv(s,c,x) for x in v];p=[x for x in p if x.z>0]
 if not p:return None
 xs=[x.x for x in p];ys=[1-x.y for x in p];return [max(0,min(1,min(xs))),max(0,min(1,min(ys))),max(0,min(1,max(xs))),max(0,min(1,max(ys)))]
s.frame_set(2556);bpy.context.view_layer.update()
tip=min((pr.matrix_world.inverted()@pm.matrix_world@v.co for v in pm.data.vertices),key=lambda p:p.x)
cams=sorted((m.frame,m.camera) for m in s.timeline_markers if m.camera);cuts=[2492,2536,2605,2685,2799,2888,2919,2980];assert [f for f,c in cams]==cuts[:-1]
rows=[];started=time.monotonic();keys=[2516,2556,2640,2744,2852,2904,2940];occ={}
for f in range(2492,2980):
 s.frame_set(f);s.camera=next(c for n,c in reversed(cams) if n<=f);bpy.context.view_layer.update()
 actors=[a for a,m in [(la,lm),(B['德蕾琪娜_arm'],B['德蕾琪娜_mesh']),(B['艾尔妲_arm'],B['艾尔妲_mesh'])] if not m.hide_render]
 row={'f':f,'cam':s.camera.name,'hero_tpose':any(tpose_arm(a) for a in actors),'hero_visible_meshes':len(actors)}
 if 2536<=f<=2798:
  gH=geom([lm]);gT=geom(tc);gW=geom([pm]);gB=geom(tb);gAll=geom(tw)
  h=la.matrix_world@la.pose.bones['右手首'].head;th=ta.matrix_world@next(p for p in ta.pose.bones if p.name.startswith('hand_r_')).head
  t=pr.matrix_world@tip
  row.update({'grip_error_m':(driver.matrix_world.translation-h).length,'hero_sword_own_non_grip_pairs':farcount(gW,gH,h),'hero_sword_titan_pairs':farcount(gW,gT),'titan_blade_own_pairs':farcount(gB,gT),'titan_sword_own_non_grip_pairs':farcount(gAll,gT,th),'titan_blade_hero_pairs':farcount(gB,gH),'sword_sword_pairs':farcount(gW,gAll),'hero_titan_pairs':farcount(gH,gT),'tip_to_target_m':min_dist(t,gB if f<2685 else gT),'hero_min_z':min(x.z for x in gH[0]),'titan_min_z':min(x.z for x in gT[0])})
  if f in keys:
   occ[f]={'hero':bound(gH[0],s.camera),'titan':bound(gT[0],s.camera),'hero_sword':bound(gW[0],s.camera)}
 if f in keys and f not in occ:
  if f==2852:
   g=geom([o for j in range(2) for o in B['SEG5 teaser foot '+str(j)].children_recursive if o.type=='MESH']);occ[f]={'feet':bound(g[0],s.camera)}
  elif f in [2516,2904,2940]:
   g=geom([lm if f<2919 else B['艾尔妲_mesh']]);occ[f]={'hero':bound(g[0],s.camera)}
 rows.append(row)
 if f%30==0:
  (O/'geometry-progress.json').write_text(json.dumps({'last':f,'rows':rows},indent=2));print('QA',f,round(time.monotonic()-started,1),flush=True)
combat=[r for r in rows if 'tip_to_target_m' in r];contact=[r for r in combat if 2545<=r['f']]
metrics={'frames':len(rows),'combat_frames':len(combat),'contact_frames':len(contact),'camera_marker_match':all(r['cam']==next(c.name for n,c in reversed(cams) if n<=r['f']) for r in rows),'tpose_frames':sum(r['hero_tpose'] for r in rows),'contact_le_5cm':sum(r['tip_to_target_m']<=.05 for r in contact),'contact_max_m':max(r['tip_to_target_m'] for r in contact),'grip_max_m':max(r['grip_error_m'] for r in combat),'pair_nonzero_frames':{k:sum(r[k]>0 for r in combat) for k in combat[0] if k.endswith('_pairs')},'occ_projection_clipped_not_occlusion_aware':occ,'library':[(x.name,x.filepath) for x in bpy.data.libraries],'titan_override_count':sum(o.override_library is not None and o.override_library.reference.name.startswith(('TITAN','Line','Box','Cylinder')) for o in s.objects),'elapsed_s':time.monotonic()-started}
(O/'geometry.json').write_text(json.dumps({'summary':metrics,'rows':rows},indent=2));print('QA_SUMMARY',json.dumps(metrics,ensure_ascii=False),flush=True)
