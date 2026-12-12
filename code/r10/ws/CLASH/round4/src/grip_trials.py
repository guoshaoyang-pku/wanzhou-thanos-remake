import bpy,math,json,statistics
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
from pathlib import Path
W=Path.cwd();s=bpy.context.scene;O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT'];body=O['TITAN.body'];left=O['TITAN.left_bare_forearm'];cuff=O['TITAN.cuff.R'];steel=[O['Line001_Sable_0'],O['Line003_Sable_0']]
def U():bpy.context.view_layer.update()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def at(f):s.frame_set(math.floor(f),subframe=f%1);U()
ctrl=bone('CTRL_Grip_L')
def hand_ids(o,side):
 g={g.index:g.name for g in o.vertex_groups}
 return {v.index for v in o.data.vertices if sum(w.weight for w in v.groups if '_'+side+'_' in g[w.group] and any(g[w.group].startswith(k+'_') for k in ('hand','index','middle','ring','pinky','thumb')))>.60}
ri=hand_ids(body,'r');li=hand_ids(left,'l')
def tree(obs,ids=None):
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in t.vertices) for t in m.loop_triangles if ids is None or all(i in ids for i in t.vertices))
 return BVHTree.FromPolygons(v,t,all_triangles=True)
def palm_min(side,gt):
 o=left if side=='l' else body;g={q.index:q.name for q in o.vertex_groups}
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());ids=[v.index for v in o.data.vertices if sum(w.weight for w in v.groups if g[w.group].startswith('hand_'+side+'_') or 'metacarpal_'+side+'_' in g[w.group])>.6]
 return min(gt.find_nearest(e.matrix_world@e.data.vertices[i].co)[3] for i in ids)
res={}
for f in [559,588,607,625,665,685,701]:
 at(f);mat=ctrl.matrix.copy();S=w.matrix_world.copy();inv=a.matrix_world.inverted();st=tree(steel);gt=tree([O['Cylinder001_Empunadura_0']]);rt=tree([body],ri);rows=[]
 # transform the left controller around the actual sword shaft: grip stays
 # on same physical cylinder when changing angular orientation.
 for axial in [-.10,-.07,-.045,0,.04,.08,.12,.18,.30,.42]:
  for deg in [-150,-120,-90,-60,-30,0,30,60,90,120,150,180]:
   ctrl.matrix=mat;U()
   T=M.Translation(V((0,axial,0)))@Q((0,1,0),math.radians(deg)).to_matrix().to_4x4()
   ctrl.matrix=inv@S@T@S.inverted()@a.matrix_world@mat;U()
   lt=tree([left],li);hands=len(rt.overlap(lt));selfp=len(st.overlap(tree([left])))
   pm=palm_min('l',gt);ik=(a.matrix_world@bone('hand_l').head-a.matrix_world@ctrl.head).length
   score=hands+3*selfp+10000*max(0,pm-.010)+5000*ik+abs(deg)*.025+abs(axial)*40
   rows.append({'a':axial,'deg':deg,'hh':hands,'own':selfp,'pm':pm,'ik':ik,'score':score})
 rows.sort(key=lambda x:x['score']);res[f]=rows[:15]
 print('GRIP_TRIAL',f,rows[:6],flush=True)
(W/'witness/grip_trials.json').write_text(json.dumps(res,indent=2))

