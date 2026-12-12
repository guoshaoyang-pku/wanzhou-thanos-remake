import bpy,math,json,statistics
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;OO=bpy.data.objects
O={o.override_library.reference.name:o for o in s.objects if o.override_library};a=O['TITAN_RIG'];w=O['TITAN_SWORD_GRIP'];r=O['TITAN_ROOT'];body=O['TITAN.body'];left=O['TITAN.left_bare_forearm'];cuff=O['TITAN.cuff.R'];steel=[O['Line001_Sable_0'],O['Line003_Sable_0']]
names=json.loads((W/'witness/link_names.json').read_text());allbody=[O[n] for n in names['body_meshes'] if n!='Icosphere'];allsteel=[O[n] for n in names['sword_meshes']]
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(math.floor(f),subframe=f%1);U()
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def curve(f,ps):
 if f<=ps[0][0]:return ps[0][1]
 for (x,v),(y,z) in zip(ps,ps[1:]):
  if f<=y:return v+(z-v)*smooth((f-x)/(y-x))
 return ps[-1][1]
def key(o,f,props):
 for k in props:o.keyframe_insert(data_path=k,frame=f)
def geom(obs,ids=None,mat=None):
 if not isinstance(obs,(list,tuple)):obs=[obs]
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in x.vertices) for x in m.loop_triangles if (ids is None or all(i in ids for i in x.vertices)) and (mat is None or m.polygons[x.polygon_index].material_index==mat))
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def hand_ids(o,side):
 g={g.index:g.name for g in o.vertex_groups}
 return {v.index for v in o.data.vertices if sum(w.weight for w in v.groups if '_'+side+'_' in g[w.group] and any(g[w.group].startswith(k+'_') for k in ('hand','index','middle','ring','pinky','thumb')))>.60}
ri=hand_ids(body,'r');li=hand_ids(left,'l')
lp=[v.index for v in left.data.vertices if sum(x.weight for x in v.groups if left.vertex_groups[x.group].name.startswith('hand_l_') or 'metacarpal_l_' in left.vertex_groups[x.group].name)>.6]
ctrl=bone('CTRL_Grip_L');lrows=[]
# Original control cache, including exact collision subframes. No cumulative drift.
fs=sorted(set(range(487,704))|{603+i/4 for i in range(45)})
cache={}
for f in fs:
 at(f);cache[f]=ctrl.matrix.copy()
prev=90
for f in fs:
 at(f);S=w.matrix_world.copy();inv=a.matrix_world.inverted();base=cache[f];st=geom(steel)[1];gt=geom(O['Cylinder001_Empunadura_0'])[1];rt=geom(body,ri)[1]
 nominal=curve(f,[(487,90),(560,90),(588,60),(665,60),(685,90),(701,60),(703,0)])
 blend=1 if f<=701 else (704-f)/3
 opts=list(dict.fromkeys([round(nominal,2),60*blend,90*blend,75*blend,0]))
 best=None
 for theta in opts:
  axial=-.045*blend if theta!=0 else 0
  T=M.Translation(V((0,axial,0)))@Q((0,1,0),math.radians(theta)).to_matrix().to_4x4()
  ctrl.matrix=inv@S@T@S.inverted()@a.matrix_world@base;U()
  hh=len(rt.overlap(geom(left,li)[1]));lv,lt=geom(left);own=len(st.overlap(lt))
  pm=min(gt.find_nearest(lv[i])[3] for i in lp)
  score=hh+6*own+10000*max(0,pm-.010)+abs(theta-nominal)*.28+abs(theta-prev)*.20
  if best is None or score<best[0]:best=(score,theta,axial,hh,own,pm,ctrl.matrix_basis.copy())
  if own==0 and hh<=105 and abs(theta-nominal)<1:break
 _,theta,axial,hh,own,pm,mat=best
 ctrl.matrix_basis=mat;U();key(ctrl,f,('location','rotation_quaternion','scale'));prev=theta
 lrows.append({'f':f,'twist':theta,'axial_native':axial,'hand_hand_pairs':hh,'left_steel_pairs':own,'left_palm_min_m':pm})
 if f%24==7 or f in [559,588,607,609,625,665,685,701,702,703]:print('GRIP',lrows[-1],flush=True)
(W/'witness/grip_pose.json').write_text(json.dumps(lrows,indent=2))
# Right elbow plane change without altering wrist or sword, all D/E integer frames.
def setdir(p,ch,d):
 old=ch.head-p.head;delta=old.normalized().rotation_difference(V(d).normalized())
 p.matrix=M.Translation(p.head)@delta.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
u,l,h=[bone(x+'_r') for x in ('upperarm','lowerarm','hand')];cap=bone('CTRL_Armor.R')
def bend(goal,pole):
 p=u.head.copy();d=V(goal)-p;n=d.normalized();L1=(l.head-p).length;L2=(h.head-l.head).length
 D=max(abs(L1-L2)+.001,min(d.length,L1+L2-.001));v=V(pole)-p;v-=n*v.dot(n)
 if v.length<.001:return
 x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));e=p+n*x+v.normalized()*y
 setdir(u,l,e-p);setdir(l,h,p+n*D-l.head)
def fitcap():
 cl=bone('clavicle_r');dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42)
 cap.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-cap.bone.head_local)@cap.bone.matrix_local;U()
pbs=[u,l,h,cap];snap={}
for f in range(702,730):
 at(f);snap[f]={'bases':{x.name:x.matrix_basis.copy() for x in pbs},'h':h.matrix.copy(),'S':w.matrix_world.copy()}
def right_trial(f,deg):
 sn=snap[f]
 for x in pbs:x.matrix_basis=sn['bases'][x.name]
 U();target=sn['h'];S=sn['S'];p=u.head.copy();axis=(target.translation-p).normalized()
 pole=p+Q(axis,math.radians(deg))@(l.head-p);bend(target.translation,pole)
 m=target.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fitcap()
 st=geom(steel)[1];bt=geom(allbody)[1];n=len(st.overlap(bt));err=(w.matrix_world.translation-S.translation).length;z=(a.matrix_world@l.head).z-(a.matrix_world@u.head).z
 return n,err,z,{x.name:x.matrix_basis.copy() for x in pbs}
rr=[];prev=0
for f in range(702,730):
 at(f);best=None
 for deg in list(dict.fromkeys([prev,0,30,60,90,120,-30,-60,-90,-120,150,-150,180])):
  n,err,z,mat=right_trial(f,deg)
  score=n*2+abs(deg-prev)*.16+max(0,z-.12)*200+err*50000
  if best is None or score<best[0]:best=(score,deg,n,err,z,mat)
  if n==0 and abs(deg-prev)<=10:break
 _,deg,n,err,z,mat=best
 for x in pbs:x.matrix_basis=mat[x.name]
 U()
 for x in pbs:key(x,f,('location','rotation_quaternion','scale'))
 rr.append({'f':f,'deg':deg,'own_steel_pairs':n,'sword_drift_m':err,'elbow_relative_z':z});prev=deg
 print('ELBOW',rr[-1],flush=True)
(W/'witness/DE_elbow.json').write_text(json.dumps(rr,indent=2))
# Existing residual calf intersections: a small in-plane sword-angle change can
# lift the lower blade without moving the nominated steel face point. Do not
# touch the f607–665 bind; preserve exact contact there. Evaluate whole bodies.
D=json.loads((W/'witness/bake.json').read_text());cp=V(D['contact_local'])
at(602);K=(a.matrix_world@h.matrix).inverted()@w.matrix_world
hw=OO['武器_mesh'];hm=OO['艾尔妲_mesh']
sfs=[f for f in sorted(set(range(602,607))|{603+i/4 for i in range(13)}|set(range(669,680))|set(range(685,690))) if f<607 or f>665]
snap={}
for f in sfs:
 at(f);snap[f]={'bases':{x.name:x.matrix_basis.copy() for x in pbs},'h':h.matrix.copy(),'S':w.matrix_world.copy()}
def rotate_trial(f,ang,elbow_deg=0):
 sn=snap[f]
 for x in pbs:x.matrix_basis=sn['bases'][x.name]
 U();S=sn['S'];pt=S@cp;q=Q((1,0,0),math.radians(ang))@S.to_quaternion()
 target=q.to_matrix().to_4x4()@M.Scale(D['factor'],4);target.translation=pt-target.to_3x3()@cp
 desired=a.matrix_world.inverted()@target@K.inverted()
 # Keep same natural elbow side; slightly rotate around reachable shoulder/wrist direction if requested.
 p=u.head.copy();axis=(desired.translation-p).normalized();pole=p+Q(axis,math.radians(elbow_deg))@(l.head-p)
 bend(desired.translation,pole);m=desired.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();fitcap()
 sv,st=geom(steel);bv,bt=geom(allbody);own=len(st.overlap(bt));err=(w.matrix_world@cp-pt).length
 cross=len(st.overlap(geom(hw,mat=0)[1]))+len(st.overlap(geom(hm)[1]))
 minz=min(x.z for x in sv)
 return own,err,cross,minz,{x.name:x.matrix_basis.copy() for x in pbs}
calf=[];prev=0
for f in sfs:
 at(f);taper=curve(f,[(602,0),(603,1),(605.5,1),(606.5,0)]) if f<607 else curve(f,[(669,0),(671,1),(677,1),(679,0)]) if f<680 else curve(f,[(685,0),(687,1),(689,0)])
 best=None
 for angle in list(dict.fromkeys([0,-8*taper,-15*taper,-23*taper,8*taper,15*taper])):
  own,err,cross,z,mat=rotate_trial(f,angle)
  score=own*2+cross*100+err*100000+max(0,.02-z)*100000+abs(angle)*.22+abs(angle-prev)*.15
  if best is None or score<best[0]:best=(score,angle,own,err,cross,z,mat)
  if own==0 and cross==0 and err<.001 and angle==0:break
 _,angle,own,err,cross,z,mat=best
 # Reject any cross-contact regression or movement of the face point > 2mm.
 if err>.002 or cross or z<0:
  angle=0;own,err,cross,z,mat=rotate_trial(f,0)
 for x in pbs:x.matrix_basis=mat[x.name]
 U()
 for x in pbs:key(x,f,('location','rotation_quaternion','scale'))
 calf.append({'f':f,'angle':angle,'pairs':own,'point_drift_m':err,'cross':cross,'min_z':z});prev=angle
 if f%1==0:print('LOWER_BLADE',calf[-1],flush=True)
(W/'witness/lower_blade_pose.json').write_text(json.dumps(calf,indent=2))
# E camera angle: move laterally to exclude the near Eldreda from the lower edge.
cam=OO['E f707 stagger medium'];face=O['TITAN.face'];hero=OO['艾尔妲_mesh']
def worldverts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in e.data.vertices]
def uv(c,p):
 q=world_to_camera_view(s,c,p);return q.x,1-q.y,q.z
def set_uv(c,p,u,v):
 for _ in range(7):
  U();x,y,z=uv(c,p);ex=x-u;ey=y-v
  if abs(ex)+abs(ey)<.0001:break
  c.rotation_quaternion=c.rotation_quaternion@Q((0,1,0),-math.atan(ex*36/c.data.lens))@Q((1,0,0),-math.atan(ey*36/c.data.lens*9/16))
def samplebbox(points,c):
 q=[uv(c,p) for p in points[::7]];q=[(x,y) for x,y,z in q if z>.05]
 if not q:return None
 xs=sorted(x for x,y in q);ys=sorted(y for x,y in q)
 lo=[xs[int(.005*(len(xs)-1))],ys[int(.005*(len(ys)-1))]];hi=[xs[int(.995*(len(xs)-1))],ys[int(.995*(len(ys)-1))]]
 return lo+hi
camrows=[]
for f in range(707,730):
 at(f);old=cam.location.copy();dist=math.hypot(old.x-r.location.x,old.y-r.location.y);z=old.z
 # Face centre is measured from native face geometry; use original eye landmarks
 # as late shot target and keep medium body height.
 v=worldverts(face);c=sum(v,V())/len(v);bp=worldverts(hero)
 u0=curve(f,[(707,.64),(708,.54),(711,.48),(720,.48),(729,.489)])
 v0=curve(f,[(707,.21),(713,.18),(720,.20),(729,.25)])
 az=curve(f,[(707,-2.61),(712,-2.56),(720,-2.45),(729,-2.45)])
 roll=math.radians(curve(f,[(707,-7),(712,5),(716,-4),(729,0)]))
 best=None
 for a0 in [az,az+.13,az+.25,az-.08]:
  loc=r.location+V((math.cos(a0)*dist,math.sin(a0)*dist,z-r.location.z));cam.location=loc
  cam.rotation_quaternion=(c-cam.location).to_track_quat('-Z','Y')@Q((0,0,1),roll);set_uv(cam,c,u0,v0);U()
  bb=samplebbox(bp,cam)
  intrusion=0 if bb is None else max(0,min(1,bb[2])-max(0,bb[0]))*max(0,min(1,bb[3])-max(0,bb[1]))
  score=100*intrusion+abs(a0-az)
  if best is None or score<best[0]:best=(score,a0,cam.location.copy(),cam.rotation_quaternion.copy(),bb,intrusion)
  if intrusion==0:break
 _,a0,loc,q,bb,intrusion=best;cam.location=loc;cam.rotation_quaternion=q;key(cam,f,('location','rotation_quaternion'))
 camrows.append({'f':f,'az_deg':math.degrees(a0),'hero_projected_raw_bbox':bb,'hero_intrusion_box_area':intrusion})
(W/'witness/E_camera.json').write_text(json.dumps(camrows,indent=2))
# Add two high, irregular tower silhouettes in E background only. Existing real
# R3 ruins remain. Far, beyond the fighting corridor.
rng=__import__('random').Random(804)
mat=next(m for m in bpy.data.materials if m.name.startswith('R3 dusty broken skyline far'))
def tower(name,x,y,h,rad):
 verts=[];faces=[];N=10
 for j,(z,rr) in enumerate([(0,1.0),(h*.34,.92),(h*.68,.76),(h*.94,.71)]):
  for i in range(N):
   t=math.tau*i/N;hh=z+(rng.uniform(-.85,.35) if j==3 else rng.uniform(-.06,.06));verts.append((rr*rad*math.cos(t),rr*rad*math.sin(t),hh))
 for j in range(3):
  for i in range(N):
   k=(i+1)%N;faces.append((j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i))
 faces+=[tuple(range(3*N,4*N))]
 me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=OO.new(name,me);s.collection.objects.link(o);o.location=(x,y,0);o.data.materials.append(mat)
 for f in [487,706,707,729]:o.hide_render=f<707;o.keyframe_insert('hide_render',frame=f)
tower('R4 E far fractured tower left',13.8,6.9,8.6,1.15)
tower('R4 E far fractured tower right',15.6,13.6,7.0,.90)
# Blue strike fill directly below face in D (timing only, no electrical composited asset).
d=bpy.data.lights.new('R4 D lower reflected blue','AREA');d.shape='DISK';d.size=1.3;d.color=(.11,.38,1)
o=OO.new(d.name,d);s.collection.objects.link(o);o.rotation_mode='QUATERNION'
for f in [487,701,702,703,704,705,706,707,729]:
 at(f);p=a.matrix_world@bone('head').head;o.location=p+V((-1.15,-.28,-.85));o.rotation_quaternion=(p-o.location).to_track_quat('-Z','Y');key(o,f,('location','rotation_quaternion'))
 d.energy={702:380,703:260,704:140,705:40,706:0}.get(f,0);d.keyframe_insert('energy',frame=f)
for ac in bpy.data.actions:
 if ac.name.startswith(('R3 local shot','E f707','R4')):
  for fc in ac.fcurves:
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(W/'render/f_')
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R4_refined.blend'))
for f in [603,607,675,702,704,707,713,720,729]:
 at(f);s.render.filepath=str(W/'canary'/f'refined_f{f:04}.png');bpy.ops.render.render(write_still=True)
print('R4 REFINE DONE',flush=True)

