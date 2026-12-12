import bpy,math,json
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
W=Path.cwd();s=bpy.context.scene;O={o.override_library.reference.name:o for o in s.objects if o.override_library}
a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT'];left=O['TITAN.left_bare_forearm'];body=O['TITAN.body'];cuff=O['TITAN.cuff.R'];steels=[O['Line001_Sable_0'],O['Line003_Sable_0']]
def U():bpy.context.view_layer.update()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def geom(objs):
 v=[];t=[]
 for o in objs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@x.co for x in m.vertices);t.extend(tuple(off+i for i in p.vertices) for p in m.loop_triangles)
 return BVHTree.FromPolygons(v,t,all_triangles=True)
def setdir(p,ch,d):
 old=ch.head-p.head;q=old.normalized().rotation_difference(d.normalized());m=p.matrix.copy();p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@m;U()
u,l,h=[bone(x+'_r') for x in ('upperarm','lowerarm','hand')];cap=bone('CTRL_Armor.R');ctrl=bone('CTRL_Grip_L')
def bend(goal,pole):
 p=u.head.copy();D=goal-p;dd=D.length;n=D.normalized()
 L1=(l.head-p).length;L2=(h.head-l.head).length
 d=max(abs(L1-L2)+.001,min(dd,L1+L2-.001))
 v=pole-p;v-=n*v.dot(n)
 if v.length<.001:return
 e=(L1*L1-L2*L2+d*d)/(2*d);b=math.sqrt(max(0,L1*L1-e*e));el=p+n*e+v.normalized()*b
 setdir(u,l,el-p);setdir(l,h,p+n*d-l.head)
def fit_cap():
 cl=bone('clavicle_r');dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42)
 cap.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-cap.bone.head_local)@cap.bone.matrix_local;U()
def measure():
 st=geom(steels);return [len(st.overlap(geom([x]))) for x in [body,cuff,left]]
def trial(f,deg,shift):
 s.frame_set(f);U();target=h.matrix.copy();sw=w.matrix_world.copy();p=u.head.copy();axis=(h.head-p).normalized()
 elbow=p+Q(axis,math.radians(deg))@(l.head-p)
 bend(target.translation,elbow);m=target.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fit_cap()
 # Move left wrist along the actual shaft only; native left IK remains active.
 if shift:
  mat=ctrl.matrix.copy();mat.translation+=a.matrix_world.to_3x3().inverted()@(sw.to_3x3()@V((0,shift,0)));ctrl.matrix=mat;U()
 n=measure();err=(w.matrix_world.translation-sw.translation).length
 return n,err,(a.matrix_world@l.head).z-(a.matrix_world@u.head).z
all={}
for f in [559,588,607,625,685,729]:
 q=[]
 for deg in [-120,-100,-80,-60,-40,-20,0,20,40,60,80,100,120]:
  n,e,z=trial(f,deg,0);q.append({'deg':deg,'pairs':n,'sword_err':e,'elbow_z_delta':z})
 q.sort(key=lambda x:sum(x['pairs'])+max(0,x['elbow_z_delta'])*100+abs(x['deg'])*.12)
 b=q[0];p=[]
 for shift in [0,.03,.05,.07,.09]:
  n,e,z=trial(f,b['deg'],shift);p.append({'shift':shift,'pairs':n,'sword_err':e,'elbow_z_delta':z})
 print('SEARCH',f,'best',q[:4],'left',p,flush=True)
 all[f]={'ranked':q,'shift':p}
(W/'witness/elbow_trials.json').write_text(json.dumps(all,indent=2))

