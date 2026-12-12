import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
W=Path.cwd();s=bpy.context.scene;OO=bpy.data.objects
O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT']
names=json.loads((W/'witness/link_names.json').read_text());body=[O[n] for n in names['body_meshes'] if n!='Icosphere'];steel=[O['Line001_Sable_0'],O['Line003_Sable_0']];allsteel=[O[n] for n in names['sword_meshes']]
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def geom(obs,mat=None):
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in x.vertices) for x in m.loop_triangles if mat is None or m.polygons[x.polygon_index].material_index==mat)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def setdir(p,ch,d):
 old=ch.head-p.head;q=old.normalized().rotation_difference(V(d).normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
u,l,h=[bone(x+'_r') for x in ('upperarm','lowerarm','hand')];cap=bone('CTRL_Armor.R');pbs=[u,l,h,cap]
def bend(goal,pole):
 p=u.head.copy();d=V(goal)-p;n=d.normalized();L1=(l.head-p).length;L2=(h.head-l.head).length
 D=max(abs(L1-L2)+.001,min(d.length,L1+L2-.001));v=V(pole)-p;v-=n*v.dot(n)
 if v.length<.001:return
 x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));e=p+n*x+v.normalized()*y
 setdir(u,l,e-p);setdir(l,h,p+n*D-l.head)
def fitcap():
 cl=bone('clavicle_r');dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42)
 cap.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-cap.bone.head_local)@cap.bone.matrix_local;U()
at(701);K=(a.matrix_world@h.matrix).inverted()@w.matrix_world;factor=w.matrix_world.to_scale().x
snap={}
for f in range(702,730):
 at(f);snap[f]={'p':{x.name:x.matrix_basis.copy() for x in pbs},'S':w.matrix_world.copy()}
def trial(f,tilt,shift,roll,elbow):
 sn=snap[f]
 for x in pbs:x.matrix_basis=sn['p'][x.name]
 U();S=sn['S'];q=Q((0,1,0),math.radians(tilt))@Q((1,0,0),math.radians(roll))@S.to_quaternion()
 T=q.to_matrix().to_4x4()@M.Scale(factor,4);T.translation=S.translation+V((shift,0,0));want=a.matrix_world.inverted()@T@K.inverted()
 p=u.head.copy();axis=(want.translation-p).normalized();pole=p+Q(axis,math.radians(elbow))@(l.head-p);bend(want.translation,pole)
 m=want.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fitcap()
 sv,st=geom(steel);bv,bt=geom(body);n=len(st.overlap(bt));err=(w.matrix_world.translation-T.translation).length;z=min(x.z for x in sv);high=(a.matrix_world@l.head).z-(a.matrix_world@u.head).z
 return n,err,z,high,{x.name:x.matrix_basis.copy() for x in pbs}
rows=[];prev=(0,0,0,0)
for f in range(702,730):
 at(f)
 candidates=[prev,(0,0,0,0)]
 # Tune only if steel overlaps. Favor previous pose and smooth continuation.
 for tilt in [10,20,30,40,-10,-20]:
  for shift in [0,-.08,-.16]:
   candidates.append((tilt,shift,0,0))
 for tilt,shift,roll,elbow in [(25,-.08,-12,0),(25,-.12,-18,20),(15,-.12,-20,45),(30,-.08,12,-35),(30,-.16,-10,45),(10,-.16,-15,90),(40,-.16,-5,45),(20,-.08,5,60)]:
  candidates.append((tilt,shift,roll,elbow))
 best=None
 for q in list(dict.fromkeys(candidates)):
  n,e,z,high,mat=trial(f,*q)
  score=n*3+e*50000+max(0,.02-z)*100000+max(0,high-.12)*300+abs(q[0]-prev[0])*.35+abs(q[1]-prev[1])*55+abs(q[2]-prev[2])*.2+abs(q[3]-prev[3])*.12+abs(q[0])*.08+abs(q[1])*20
  if best is None or score<best[0]:best=(score,q,n,e,z,mat)
  if n==0 and e<.001 and z>.02 and q==prev:break
 _,q,n,e,z,mat=best
 # If best would violate reach or ground use unmodified stage pose.
 if e>.008 or z<0:
  q=(0,0,0,0);n,e,z,_,mat=trial(f,*q)
 for x in pbs:x.matrix_basis=mat[x.name]
 U();sv,st=geom(allsteel);cross=len(st.overlap(geom([OO['武器_mesh']],mat=0)[1]))+len(st.overlap(geom([OO['艾尔妲_mesh']])[1]))
 if cross:
  q=(0,0,0,0);n,e,z,_,mat=trial(f,*q)
  for x in pbs:x.matrix_basis=mat[x.name]
  U()
 for x in pbs:
  for k in ('location','rotation_quaternion','scale'):x.keyframe_insert(k,frame=f)
 rows.append({'f':f,'tilt_shift_roll_elbow':q,'own_steel_pairs':n,'reach_residual':e,'min_steel_z':z,'cross_initial':cross});prev=q
 print('POSE FINAL',rows[-1],flush=True)
(W/'witness/DE_final_avoid.json').write_text(json.dumps(rows,indent=2))
for fc in a.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R4_final.blend'))
for f in [702,704,707,713,720,729]:
 at(f);s.render.filepath=str(W/'canary'/f'final_f{f:04}.png');bpy.ops.render.render(write_still=True)

