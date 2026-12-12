import bpy,math,json,sys,statistics
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1];s=bpy.context.scene
O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT']
names=json.loads((W/'src/link_names.json').read_text());body=[O[n] for n in names['body_meshes'] if n!='Icosphere'];steel=[O['Line001_Sable_0'],O['Line003_Sable_0']]
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def geom(obs):
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in x.vertices) for x in m.loop_triangles)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def setdir(p,ch,d):
 old=ch.head-p.head;q=old.normalized().rotation_difference(V(d).normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
u,l,h=[bone(x+'_r') for x in ('upperarm','lowerarm','hand')];cap=bone('CTRL_Armor.R');pbs=[u,l,h,cap]
def bend(goal,pole):
 p=u.head.copy();d=V(goal)-p;n=d.normalized();L1=(l.head-p).length;L2=(h.head-l.head).length
 D=max(abs(L1-L2)+.1,min(d.length,L1+L2-.5));v=V(pole)-p;v-=n*v.dot(n)
 if v.length<.001:return
 x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));e=p+n*x+v.normalized()*y
 setdir(u,l,e-p);setdir(l,h,p+n*D-l.head)
def fitcap():
 cl=bone('clavicle_r');dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42)
 cap.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-cap.bone.head_local)@cap.bone.matrix_local;U()
at(332);assert .005<a.matrix_world.to_scale().x<.04;K=(a.matrix_world@h.matrix).inverted()@w.matrix_world
def trial(snap,q):
 dx,pitch,roll,side,elbow=q
 for p in pbs:p.matrix_basis=snap[p.name]
 U()
 goal=h.head+V((-dx,0,-4));pole=u.head+V((-45,elbow,-31))
 bend(goal,pole)
 dir=(r.rotation_quaternion@V((side,-1,pitch))).normalized()
 Z=(V((0,0,1))-dir*dir.z).normalized();X=dir.cross(Z).normalized()
 R=Q(dir,math.radians(roll))@M((X,dir,Z)).transposed().to_quaternion()
 m=(a.matrix_world.to_quaternion().inverted()@R@K.to_quaternion().inverted()).to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fitcap()
 sv,st=geom(steel);bv,bt=geom(body);n=len(st.overlap(bt));z=min(x.z for x in sv)
 return n,z,{p.name:p.matrix_basis.copy() for p in pbs}
candidates=[(18,.12,90,0,4),(18,.12,0,0,4),(23,.08,90,0,4),(23,.08,0,0,4),(20,-.15,90,0,4),(20,.25,90,0,4),(15,.12,90,-.10,4),(25,.12,90,.10,4),(20,.12,45,0,-10),(24,.35,0,0,-10),(24,-.30,0,0,-10),(24,0,90,0,18),(24,0,0,0,18),(10,.35,45,0,4)]
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'all'
fs=[332,347,362,363,376,404] if mode=='pilot' else range(332,405)
rows=[];prev=candidates[0]
for f in fs:
 at(f);snap={p.name:p.matrix_basis.copy() for p in pbs};best=None
 sv,st=geom(steel);bv,bt=geom(body);initial=len(st.overlap(bt));z0=min(x.z for x in sv)
 if initial==0 and z0>.04:
  rows.append({'f':f,'parameters':[0,0,0,0,0],'steel_body_pairs':0,'lowest_steel_z':z0});continue
 cs=list(dict.fromkeys([prev]+candidates))
 if mode=='all' and (W/'witness/sword_pilot.json').exists():
  ps=json.loads((W/'witness/sword_pilot.json').read_text())
  nearest=min(ps,key=lambda z:abs(z['f']-f))['parameters'];cs=list(dict.fromkeys([prev,tuple(nearest)]+candidates)) if any(nearest) else list(dict.fromkeys([prev]+candidates))
 for q in cs:
  n,z,mat=trial(snap,q);score=n*5+max(0,.04-z)*10000+abs(q[0]-prev[0])*.25+abs(q[1]-prev[1])*5+abs(q[2]-prev[2])*.02+abs(q[3]-prev[3])*5
  if best is None or score<best[0]:best=(score,q,n,z,mat)
  if n==0 and z>.04:break
 _,q,n,z,mat=best
 for p in pbs:p.matrix_basis=mat[p.name]
 U()
 if mode=='all':
  for p in pbs:
   for k in ('location','rotation_quaternion','scale'):p.keyframe_insert(k,frame=f)
 rows.append({'f':f,'parameters':list(q),'steel_body_pairs':n,'lowest_steel_z':z});prev=q
 if mode=='pilot' or f%6==2:print('SWORD',rows[-1],flush=True)
if mode=='pilot':
 (W/'witness/sword_pilot.json').write_text(json.dumps(rows,indent=2));sys.exit(0)
(W/'witness/sword_refine.json').write_text(json.dumps(rows,indent=2))
# improve dialogue vertical composition using projected, deformed native meshes.
C=bpy.data.objects['S1C tilt / orbit / whip']
MESH={'d':bpy.data.objects['德蕾琪娜_mesh'],'l':bpy.data.objects['林德薇恩_mesh']}
def pts(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [ev.matrix_world@v.co for v in list(ev.data.vertices)[::8]]
def box(c,P):
 uv=[world_to_camera_view(s,c,p) for p in P];uv=[p for p in uv if p.z>.02]
 return [min(p.x for p in uv),1-max(p.y for p in uv),max(p.x for p in uv),1-min(p.y for p in uv)]
def cv(f,keys):
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if f<=b:
   t=max(0,min(1,(f-a)/(b-a)));t=t*t*(3-2*t);return tuple(i+(j-i)*t for i,j in zip(x,y))
 return keys[-1][1]
# Control top edge, x center, width; source segmentation may merge companion.
target=[(405,(.335,-.33,.29)),(409,(.42,-.33,.39)),(417,(.48,-.05,.44)),(427,(.485,.05,.41)),(437,(.445,.03,.41)),(444,(.44,.0,.46)),(452,(.40,.00,.50)),(457,(.47,.0,.46)),(472,(.52,.0,.50)),(477,(.55,.0,.60)),(482,(.80,.0,.62)),(486,(1.11,.48,.43))]
dialog=[]
for f in range(405,487):
 at(f);k='d' if f<=447 else 'l';P=pts(MESH[k]);b=box(C,P)
 tu,tv,tw=cv(f,target)
 # Blend from the original low angle for first 4 frames; smoothly change framing.
 # True vertical shift changes projected head, not body scale.
 q=C.rotation_euler.to_quaternion();z=max(.4,(sum(P,V())/len(P)-C.location).dot(q@V((0,0,-1))))
 width=b[2]-b[0]
 if 410<=f<=480:C.data.lens=max(45,min(90,C.data.lens*max(.80,min(1.20,tw/max(.05,width)))))
 U();b=box(C,P);kpx=z*36/C.data.lens
 C.location+=q@V((((b[0]+b[2])/2-tu)*kpx,-(b[1]-tv)*kpx*9/16,0));U()
 C.keyframe_insert('location',frame=f);C.data.keyframe_insert('lens',frame=f)
 dialog.append({'f':f,'subject':k,'unclipped_box':box(C,P),'lens':C.data.lens})
# Curves only on local overridden action. Keep linked mesh and armature data.
for o in (a,C):
 if o.animation_data and o.animation_data.action:
  for fc in o.animation_data.action.fcurves:
   for p in fc.keyframe_points:p.interpolation='LINEAR'
(W/'witness/dialogue_refine.json').write_text(json.dumps(dialog,indent=2))
at(332);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(W/'render/f_')
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG1-R10-final.blend'))
print('REFINE DONE',sum(x['steel_body_pairs']>0 for x in rows),len(rows),flush=True)

