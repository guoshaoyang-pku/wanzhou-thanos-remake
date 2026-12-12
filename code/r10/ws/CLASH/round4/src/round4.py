import bpy,math,json,random,os
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
a=over['TITAN_RIG'];r=over['TITAN_ROOT'];sw=over['TITAN_SWORD_GRIP'];body=over['TITAN.body']
hero=O['SB_ELDREDA'];hm=O['艾尔妲_mesh'];ha=O['艾尔妲_arm'];hp=O['SB_ELDREDA_PROP'];hw=O['武器_mesh'];hd=O['CLASH/primary_right_grip_driver']
hrsocket=O['CLASH/hand_socket_R'];old=json.loads((W.parent/'round2/witness/geometry.json').read_text());tipidx=old['tip_index']
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/eldreda'
hb={k:ha.pose.bones[v['bone']] for k,v in json.loads((P/'axes.json').read_text())['axes'].items()}
D=json.loads((W/'witness/bake.json').read_text());footids=D['foot_ids']
def U():bpy.context.view_layer.update()
def at(f):
 n=math.floor(f);s.frame_set(n,subframe=f-n);U()
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def curve(f,ps,sm=True):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=smooth(t) if sm else t;return x+(y-x)*t
 return ps[-1][1]
def bone(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
def key(o,f,props):
 for k in props:o.keyframe_insert(data_path=k,frame=f)
def geom(objs,mat=None):
 if not isinstance(objs,(list,tuple)):objs=[objs]
 vs=[];ts=[]
 for o in objs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.data;me.calc_loop_triangles();off=len(vs);vs.extend(e.matrix_world@x.co for x in me.vertices)
  ts.extend(tuple(off+i for i in t.vertices) for t in me.loop_triangles if mat is None or me.polygons[t.polygon_index].material_index==mat)
 return vs,ts,BVHTree.FromPolygons(vs,ts,all_triangles=True)
def uv(cam,p):
 z=world_to_camera_view(s,cam,p);return [z.x,1-z.y,z.z]
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@x.co for x in e.data.vertices]
def hpoint(n):return ha.matrix_world@hb[n].head
def tpoint(n):return a.matrix_world@bone(n).head
def setdir(ar,p,ch,d):
 o=ch.head-p.head;d=V(d)
 if o.length<1e-8 or d.length<1e-8:return
 delta=o.normalized().rotation_difference(d.normalized());m=p.matrix.copy();p.matrix=M.Translation(p.head)@delta.to_matrix().to_4x4()@M.Translation(-p.head)@m;U()
def aim_hero(p,d):
 x=(ha.matrix_world.to_3x3().inverted()@V(d)).normalized();o=(p.tail-p.head).normalized()
 m=(o.rotation_difference(x).to_matrix()@p.matrix.to_3x3()).to_4x4();m.translation=p.matrix.translation;p.matrix=m;U()
def elbow(a,c,L1,L2,pole):
 v=c-a;dd=v.length;n=v.normalized();d=max(abs(L1-L2)+.0001,min(dd,L1+L2-.0001))
 p=V(pole)-n*V(pole).dot(n)
 if p.length<.001:p=n.cross(V((0,0,1)))
 l=(L1*L1-L2*L2+d*d)/(2*d);h=math.sqrt(max(0,L1*L1-l*l))
 return a+n*l+p.normalized()*h
def hero_arm_solve(goal):
 u=hb['upper_arm.R'];l=hb['forearm.R'];p=ha.matrix_world@u.head
 e=elbow(p,goal,u.bone.length,l.bone.length,(.90,-.2,-.60))
 aim_hero(u,e-p);aim_hero(l,goal-ha.matrix_world@l.head)
 return (ha.matrix_world@l.tail-(ha.matrix_world@hb['hand.R'].head)).length
def cam_key(c,f,loc,look,roll=0):
 c.location=loc;c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(look)-c.location).to_track_quat('-Z','Y')@Q((0,0,1),roll);key(c,f,('location','rotation_quaternion'))
def newcam(name,lens):
 d=bpy.data.cameras.new(name);d.lens=lens;d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.clip_start=.03;d.clip_end=120
 o=O.new(name,d);s.collection.objects.link(o);o.rotation_mode='QUATERNION';return o
def set_camera_uv(c,p,u,v):
 # Rotate towards a point at specified screen coordinates without moving physical camera.
 # Up/right solve using a few Newton iterations in camera local axes.
 for _ in range(6):
  U();x=uv(c,p);ex=x[0]-u;ey=x[1]-v
  if abs(ex)+abs(ey)<1e-4:break
  # local +Y yaw makes camera look left; +X pitch makes camera look up.
  c.rotation_quaternion=c.rotation_quaternion@Q((0,1,0),-math.atan(ex*36/c.data.lens))@Q((1,0,0),-math.atan(ey*36/c.data.lens*9/16))
# ---------- A camera reveal, exactly f487-496 ----------
ca=O['A low heroic'];cache={}
for f in range(487,522):
 at(f);cache[f]={'cam':ca.matrix_world.copy(),'loc':hd.location.copy(),'q':hd.rotation_quaternion.copy(),'upper':hb['upper_arm.R'].matrix_basis.copy(),'lower':hb['forearm.R'].matrix_basis.copy()}
at(497);c497=ca.matrix_world.copy();look497=uv(ca,hpoint('head'));print('A497 old head',look497,flush=True)
# Use f497 frame as the continuous end of whip/pan. First camera aims just right of a
# very close native cape, with hero's head entirely left of frame. No dummy plane.
for f in range(487,497):
 at(f);u=(f-487)/10; blend=smooth(u);p=hero.location.copy()
 loc=p+V((.20+1.62*blend,1.15-.21*blend,1.07-.19*blend))
 loc=loc.lerp(cache[f]['cam'].translation,blend*.82)
 ca.location=loc;ca.rotation_quaternion=(hpoint('head')-ca.location).to_track_quat('-Z','Y');U()
 # Foreground enters f489 and reaches half-frame by f496; keep head out until approach.
 dest_u=curve(f,[(487,-.62),(488,-.54),(489,-.40),(490,-.31),(492,-.10),(494,.12),(496,.31),(497,look497[0])],False)
 dest_v=curve(f,[(487,.34),(492,.30),(496,look497[1]),(497,look497[1])])
 set_camera_uv(ca,hpoint('head'),dest_u,dest_v)
 if f>=494:
  q=ca.rotation_quaternion.copy();ca.rotation_quaternion=q.slerp(cache[f]['cam'].to_quaternion(),smooth((f-494)/3)*.40)
 key(ca,f,('location','rotation_quaternion'));U()
 vv=uv(ca,hpoint('head'));print('REVEAL',f,'head',vv,flush=True)
# ---------- A spear flourish f505–520 ----------
# Rotate the shaft from native -Z up to a sweeping near-horizontal axis in the
# camera plane; use real right-hand IK with left hand free. Check blade/body
# collision from true mesh. Preserve exact original channels at endpoints.
def spear_trial(f,angle,depth,shift):
 at(f);base=cache[f];hd.location=base['loc'];hd.rotation_quaternion=base['q'];hb['upper_arm.R'].matrix_basis=base['upper'];hb['forearm.R'].matrix_basis=base['lower'];U()
 cam=ca;forward=cam.matrix_world.to_quaternion()@V((0,0,-1));right=cam.matrix_world.to_quaternion()@V((1,0,0))
 # camera-facing flourish, shaft tilts as a genuine rigid body.
 hd.rotation_quaternion=Q(-forward,math.radians(angle))@base['q']
 # thrust out toward camera, so the rotating shaft is in front of torso.
 hd.location=base['loc']+(-forward)*depth+right*shift;U()
 err=hero_arm_solve(hrsocket.matrix_world.translation.copy());U()
 v,t,wt=geom(hw,0);hv,ht,bt=geom(hm)
 pairs=wt.overlap(bt);sock=hp.matrix_world@V(old['weapon_socket_local']['R']);inv=hp.matrix_world.inverted()
 far=[];blade=[]
 for i,j in pairs:
  p=sum((v[k] for k in t[i]),V())/3
  if (p-sock).length>.10:
   far.append(i)
   if all((inv@v[k]).z<.98 for k in t[i]):blade.append(i)
 z=uv(ca,v[tipidx]);y=uv(ca,v[2267]);a0=math.degrees(math.atan2((y[1]-z[1])*540,(z[0]-y[0])*960))
 return {'f':f,'theta':angle,'depth':depth,'shift':shift,'wrist_chain_m':err,'blade_own_pairs':len(blade),'shaft_own_pairs':len(far),'screen_angle':a0,'tip_uv':z,'tail_uv':y}
flourish=[]
for f in range(505,521):
 ang=curve(f,[(505,0),(508,-42),(512,-92),(514,-90),(517,-40),(520,0)])
 amp=abs(math.sin(math.radians(ang)))
 if f in (505,520):
  at(f);continue
 opts=[(.07*amp,0),(.13*amp,0),(.18*amp,-.025*amp),(.12*amp,.04*amp),(.08*amp,-.06*amp)]
 results=[]
 for depth,shift in opts:
  x=spear_trial(f,ang,depth,shift)
  score=x['blade_own_pairs']*50+x['shaft_own_pairs']*.06+x['wrist_chain_m']*16000+depth*.8+abs(shift)*.8
  results.append((score,depth,shift,x))
  if x['blade_own_pairs']==0 and x['wrist_chain_m']<.003 and x['shaft_own_pairs']<150:break
 _,dep,sh,_=min(results,key=lambda x:x[0]);x=spear_trial(f,ang,dep,sh);flourish.append(x)
 key(hd,f,('location','rotation_quaternion'))
 for pb in [hb['upper_arm.R'],hb['forearm.R']]:key(pb,f,('location','rotation_quaternion'))
 print('FLOURISH',x,flush=True)
(W/'witness/flourish_build.json').write_text(json.dumps(flourish,indent=2))
# ---------- D/E TITAN hit & recoil ----------
# New D close and E medium are real independent cameras, not crop of C.
camD=newcam('D f702 hit close',65);camE=newcam('E f707 stagger medium',46)
for f,c in [(702,camD),(707,camE)]:m=s.timeline_markers.new('D_cut' if f==702 else 'E_cut',frame=f);m.camera=c
# preserve each R3 baseline pose in D/E, then apply physically continuous root/back step
# and angular recoil; left hand releases at f703, sword remains the original Child Of.
titanpbs=[bone(n) for n in ['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head','clavicle_r','upperarm_r','lowerarm_r','hand_r','clavicle_l','upperarm_l','lowerarm_l','hand_l','CTRL_Armor.R','CTRL_Armor.L','CTRL_Grip_L','CTRL_Foot_IK.L','CTRL_Foot_IK.R','foot_l','foot_r']]
tc={}
for f in range(701,730):
 at(f);tc[f]={'p':{p.name:p.matrix_basis.copy() for p in titanpbs},'root':r.location.copy(),'sword':sw.matrix_world.copy(),'rhand':bone('hand_r').matrix.copy(),'ik':{k:tpoint('CTRL_Foot_IK.'+k.upper()) for k in 'lr'}}
H=tc[701]['rhand'];at(701);K=(a.matrix_world@bone('hand_r').matrix).inverted()@sw.matrix_world
def add_local_rot(p,ax,degrees):
 q=p.bone.matrix_local.to_quaternion();p.rotation_mode='QUATERNION';p.rotation_quaternion=p.rotation_quaternion@Q(q.inverted()@V(ax),math.radians(degrees));U()
def arm_to(side,goal,pole):
 u=bone('upperarm_'+side);l=bone('lowerarm_'+side);h=bone('hand_'+side);A=u.head.copy();L1=(l.head-A).length;L2=(h.head-l.head).length
 v=V(goal)-A;D=max(abs(L1-L2)+.001,min(v.length,L1+L2-.003));n=v.normalized();E=elbow(A,A+n*D,L1,L2,V(pole)-A)
 setdir(a,u,l,E-A);setdir(a,l,h,A+n*D-l.head)
 return (h.head-V(goal)).length
def fit_cap(side):
 pb=bone('CTRL_Armor.'+side.upper());cl=bone('clavicle_'+side);u=bone('upperarm_'+side)
 dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 q=dc.slerp(du,.42);pb.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-pb.bone.head_local)@pb.bone.matrix_local;U()
def setctrl(side,target):
 p=bone('CTRL_Foot_IK.'+side.upper());m=p.matrix.copy();m.translation=a.matrix_world.inverted()@target;p.matrix=m;U()
def foot_sole(side):
 v=verts(body);p=[v[i] for i in footids[side]];return min(q.z for q in p),sum(p,V())/len(p)
def foot_rot(side,pitch):
 p=bone('foot_'+side);m=(Q((1,0,0),pitch).to_matrix()@p.bone.matrix_local.to_3x3()).to_4x4();m.translation=p.head;p.matrix=m;U()
def sole_solve(side,target,lift,anchor):
 p=target.copy();best=None
 for it in range(10):
  setctrl(side,p);foot_rot(side,0)
  g,c=foot_sole(side);err=.006+lift-g;dx=anchor.x-c.x if anchor is not None else 0;dy=anchor.y-c.y if anchor is not None else 0
  loss=abs(err)+math.hypot(dx,dy)
  if best is None or loss<best[0]:best=(loss,p.copy())
  if abs(err)<.0015 and math.hypot(dx,dy)<.0018:break
  p+=V((max(-.09,min(.09,dx)),max(-.09,min(.09,dy)),max(-.11,min(.11,err))))
 setctrl(side,best[1]);foot_rot(side,0);return foot_sole(side)
# use actual f701 foot centers, explicit alternating backward steps (world +X).
at(701);pl={k:foot_sole(k)[1] for k in 'lr'}
ik0={k:tc[701]['ik'][k].copy() for k in 'lr'}
steps={'l':[(707,716,.52,.22),(722,729,.85,.12)],'r':[(701,708,.54,.22),(716,723,.96,.20)]}
def ft(f,k):
 start=ik0[k].copy();anchor=pl[k].copy();d=0
 for beg,end,dist,lift in steps[k]:
  if f<=beg:return start+V((d,0,0)),0,True,anchor+V((d,0,0))
  if f<end:
   t=(f-beg)/(end-beg);dd=d+(dist-d)*smooth(t)
   return start+V((dd,0,lift*math.sin(math.pi*t)**1.2)),lift*math.sin(math.pi*t)**1.2,False,None
  d=dist
 return start+V((d,0,0)),0,True,anchor+V((d,0,0))
stance_rows=[]
for f in range(702,730):
 at(f);p0=tc[f];r.location=p0['root']+V((curve(f,[(701,0),(703,.06),(707,.24),(713,.48),(720,.67),(729,.82)]),curve(f,[(701,0),(706,-.09),(713,.09),(722,-.04),(729,0)]),0))
 key(r,f,('location',))
 # shock begins in D: neck snaps, jaw opens, chest recoils; later recover, not a static cross.
 rock=curve(f,[(701,0),(702,-7),(704,-15),(706,-9),(709,-20),(712,-11),(716,7),(720,-10),(724,5),(729,-1)])
 roll=curve(f,[(701,0),(704,7),(707,-9),(712,13),(716,-9),(720,6),(729,0)])
 for n,scale in [('pelvis',.23),('spine_01',.20),('spine_02',.23),('spine_03',.20),('spine_04',.15),('spine_05',.12),('neck_01',.33),('neck_02',.26),('head',.42)]:
  pb=bone(n);pb.matrix_basis=p0['p'][pb.name];add_local_rot(pb,(1,0,0),rock*scale);add_local_rot(pb,(0,1,0),roll*scale);key(pb,f,('location','rotation_quaternion'))
 a['JawOpen']=curve(f,[(701,.22),(702,.75),(704,1),(706,.83),(710,.75),(715,.62),(720,.45),(729,.32)])
 a['FaceBrow']=curve(f,[(701,.58),(704,1),(711,.92),(720,.75),(729,.68)])
 a['Blink']=curve(f,[(701,0),(702,.12),(704,.68),(706,.10),(707,0),(716,.18),(718,0),(729,0)])
 a['Smirk']=0.
 # Release left arm for recoil, so D/E no longer force two hands into the same grip.
 # Use continuous IK influence ramp 702→704; left FK is posed before enabling final free constraint.
 a['TwoHandGrip']=curve(f,[(701,1),(702,.75),(704,0),(729,0)],False);a.update_tag();U()
 # World desired sword tilts upward in E, and wrist rises to a guarded high-side swing.
 # Right elbow remains below shoulder even when sword tip rises.
 angle=curve(f,[(701,0),(702,6),(704,16),(706,24),(709,49),(713,70),(716,42),(720,61),(724,32),(729,39)])
 # Rotate blade in its own plane, giving an angled rising axis; it remains bound to native right wrist.
 S=p0['sword'].copy();q=Q((1,0,0),math.radians(angle))@S.to_quaternion()
 S=q.to_matrix().to_4x4()@M.Scale(D['factor'],4);S.translation=p0['sword'].translation+(r.location-p0['root'])+V((curve(f,[(701,0),(706,.03),(713,.09),(720,.02),(729,-.03)]),curve(f,[(701,0),(706,.06),(713,.29),(716,.18),(722,.34),(729,.24)]),curve(f,[(701,0),(704,.18),(707,.34),(713,.68),(716,.43),(722,.60),(729,.48)])))
 desired=a.matrix_world.inverted()@S@K.inverted()
 u=bone('upperarm_r');l=bone('lowerarm_r');h=bone('hand_r')
 arm_to('r',desired.translation,u.head+V((-45,5,-30)))
 m=desired.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U()
 # Left arm flails laterally and up in a delayed counter-motion, then settles;
 # derive an attainable actual wrist target relative to its shoulder, not translation of wrist bone.
 if f>=704:
  lu=bone('upperarm_l');ll=bone('lowerarm_l');lh=bone('hand_l')
  z=curve(f,[(704,-26),(707,-8),(712,8),(716,-20),(720,12),(724,-12),(729,-16)])
  reach=curve(f,[(704,17),(707,36),(712,47),(716,29),(720,44),(724,38),(729,31)])
  fore=curve(f,[(704,-27),(707,-32),(712,-15),(716,-33),(720,-18),(729,-25)])
  arm_to('l',lu.head+V((reach,fore,z)),lu.head+V((46,12,-18)))
  lh.rotation_quaternion=Q((0,0,1),math.radians(curve(f,[(704,0),(709,18),(713,-12),(720,15),(729,2)])))
  # loosen the free fingers with source rest pose blending (no changes to mesh).
  for pb in a.pose.bones:
   if any(pb.name.startswith(k+'_') for k in ('index','middle','ring','pinky','thumb')) and '_l_' in pb.name:
    pb.rotation_quaternion=pb.rotation_quaternion.slerp(Q(),smooth((f-704)/5)*.75);key(pb,f,('rotation_quaternion',))
  U()
 fit_cap('r');fit_cap('l')
 for pb in [bone(n) for n in ['upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','CTRL_Armor.R','CTRL_Armor.L']]:key(pb,f,('location','rotation_quaternion','scale'))
 for k in ['JawOpen','FaceBrow','Blink','Smirk','TwoHandGrip']:a.keyframe_insert(data_path='["'+k+'"]',frame=f)
 for k in 'lr':
  target,lift,stance,anchor=ft(f,k)
  gap,center=sole_solve(k,target,lift,anchor)
  for name in ('CTRL_Foot_IK.'+k.upper(),'foot_'+k):key(bone(name),f,('location','rotation_quaternion','scale'))
  stance_rows.append({'f':f,'side':k,'stance':stance,'gap':gap,'xy':list(center.xy)})
 # Use an independent frontal 3/4 view (front -X, avoid the near armpit).
 head=tpoint('head');face=verts(over['TITAN.face']);center=sum(face,V())/len(face)
 if f<=706:
  off=V((-2.60+.05*(f-702),-.65+.10*(f-702),-.17+.045*(f-702)))
  loc=center+off;look=center+V((0,0,-.07))
  cam_key(camD,f,loc,look,math.radians(curve(f,[(702,-5),(704,4),(706,-2)])))
  set_camera_uv(camD,center,.51,.45);key(camD,f,('rotation_quaternion',))
  camD.data.lens=65;camD.data.keyframe_insert('lens',frame=f)
 else:
  # initial close action at right edge, camera retreats to a centered medium body composition.
  tgt=r.location+V((-.12,0,2.05))
  dist=curve(f,[(707,4.15),(710,4.70),(716,6.20),(724,6.95),(729,7.10)])
  az=curve(f,[(707,-2.80),(711,-2.88),(718,-3.04),(729,-3.00)])
  loc=r.location+V((math.cos(az)*dist,math.sin(az)*dist,1.12+.025*(f-707)))
  camE.data.lens=curve(f,[(707,44),(714,42),(724,41),(729,41)])
  camE.data.keyframe_insert('lens',frame=f);cam_key(camE,f,loc,tgt,math.radians(curve(f,[(707,-7),(712,5),(716,-4),(729,0)])))
  # align face center using local measured eye center from source f729 (u=.489,v=.253).
  vtar=curve(f,[(707,.21),(713,.18),(720,.20),(729,.25)])
  utar=curve(f,[(707,.64),(708,.54),(711,.48),(720,.48),(729,.489)])
  set_camera_uv(camE,center,utar,vtar);key(camE,f,('rotation_quaternion',))
 print('REACTION',f,'jaw',round(a['JawOpen'],2),'twohand',round(a['TwoHandGrip'],2),'sword',list(sw.matrix_world.translation),'foot',[(x['side'],round(x['gap']*1000,1)) for x in stance_rows[-2:]],flush=True)
(W/'witness/recoil_feet.json').write_text(json.dumps(stance_rows,indent=2))
# D subtle bottom-up blue illumination, not an attempt at full lightning VFX.
d=bpy.data.lights.new('R4 D strike lower blue fill','POINT');d.color=(.075,.31,1.);d.shadow_soft_size=.65;lo=O.new(d.name,d);s.collection.objects.link(lo)
for f in [487,701,702,703,704,705,706,707,729]:
 at(f);lo.location=r.location+V((-1.0,0,1.18));key(lo,f,('location',));d.energy={702:2300,703:1450,704:650,705:170,706:20}.get(f,0);d.keyframe_insert('energy',frame=f)
# ---------- stylized C insertion ----------
# Existing negative/mono events preserved, white flash at both f671 and f680.
nt=s.node_tree;mx=next(n for n in nt.nodes if n.type=='MIX_RGB' and 'white flash' in n.name)
for f in [670,671,672,679,680,681]:
 mx.inputs[0].default_value=float(f in (671,680));mx.inputs[0].keyframe_insert('default_value',frame=f)
# Procedural 8-frame full-screen blue insert: scene transformed through radial energy and
# authored jagged streaks, generated locally from math only (no source pixels).
# Use a generated image sequence file path? keep fully native via generated image per frame
# on a local plane parented to existing C camera, hidden outside f672–679. No camera cut.
# Use procedural material Texture Coordinate Generated on a large plane in camera space.
rng=random.Random(984)
def em_mat(name,col,power=1):
 m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=power;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs['Surface']);return m
def fx_mesh(name,pts,faces,mat,parent,z):
 me=bpy.data.meshes.new(name);me.from_pydata([(x,y,z) for x,y in pts],[],faces);me.update();me.materials.append(mat)
 o=O.new(name,me);s.collection.objects.link(o);o.parent=parent;o.matrix_parent_inverse=M.Identity(4);return o
def vis(o):
 for f in [487,671,672,679,680,729]:o.hide_render=not (672<=f<=679);o.keyframe_insert('hide_render',frame=f)
cc=O['C low wide follow'];z=-.75;aspect=16/9;half=.75*36/(2*26);h=half/aspect
# background uses smooth procedural noise/radial layers in actual shader.
m=bpy.data.materials.new('R4 full-screen cobalt storm procedural');m.use_nodes=True;nd=m.node_tree.nodes;lk=m.node_tree.links;nd.clear()
tc0=nd.new('ShaderNodeTexCoord');ns=nd.new('ShaderNodeTexNoise');ns.noise_dimensions='4D';ns.inputs['Scale'].default_value=5.8;ns.inputs['Detail'].default_value=4;ns.inputs['Roughness'].default_value=.66;lk.new(tc0.outputs['Generated'],ns.inputs['Vector'])
dr=ns.inputs['W'].driver_add('default_value');dr.driver.expression='frame*0.21'
ra=nd.new('ShaderNodeValToRGB');ra.color_ramp.elements[0].position=.17;ra.color_ramp.elements[0].color=(.006,.015,.075,1);ra.color_ramp.elements[1].position=.82;ra.color_ramp.elements[1].color=(.065,.22,1.0,1)
ra.color_ramp.elements.new(.48).color=(.012,.045,.25,1);lk.new(ns.outputs['Fac'],ra.inputs[0])
em=nd.new('ShaderNodeEmission');lk.new(ra.outputs[0],em.inputs[0]);out=nd.new('ShaderNodeOutputMaterial');lk.new(em.outputs[0],out.inputs['Surface'])
bg=fx_mesh('R4 C blue FX full-frame field',[(-half*1.12,-h*1.12),(half*1.12,-h*1.12),(half*1.12,h*1.12),(-half*1.12,h*1.12)],[(0,1,2,3)],m,cc,z);vis(bg)
# 2D stylized radial native triangles (fully procedural) plus jagged white/cyan arcs.
cyan=em_mat('R4 electric cyan',(.08,.53,2.8),1.4);blue=em_mat('R4 electric blue',(.014,.12,.9),1.6);white=em_mat('R4 electric white',(.8,1.5,4.0),2.4)
for i in range(65):
 ang=rng.random()*math.tau;R0=rng.uniform(.04,.30);R1=rng.uniform(.48,1.04)
 width=rng.uniform(.003,.015);x0=math.cos(ang)*R0;y0=math.sin(ang)*R0;x1=math.cos(ang)*R1;y1=math.sin(ang)*R1
 # scaled to fill aspect with rays, dark negative spaces retained.
 pts=[(x0*half,y0*h),((x1-math.sin(ang)*width)*half*1.5,(y1+math.cos(ang)*width)*h*1.5),((x1+math.sin(ang)*width)*half*1.5,(y1-math.cos(ang)*width)*h*1.5)]
 ob=fx_mesh('R4 C blue radial '+str(i),pts,[(0,1,2)],cyan if i%8==0 else blue,cc,z+.015);vis(ob)
 for f in [672,674,675,677,679]:
  ob.rotation_euler.z=(f-672)*.035*(1 if i%2 else -1)+rng.uniform(-.055,.055)
  ob.scale=(1+.08*math.sin((f-672)*1.8+i),)*3
  key(ob,f,('rotation_euler','scale'))
for i in range(14):
 ang=rng.random()*math.tau;p=V((math.cos(ang)*half*.06,math.sin(ang)*h*.06,0));points=[p.copy()]
 for j in range(1,9):
  r0=j/8*1.3;ang+=rng.uniform(-.35,.35);points.append(V((math.cos(ang)*half*r0,math.sin(ang)*h*r0,0)))
 pts=[];faces=[]
 for j,p in enumerate(points):
  delta=(points[min(j+1,8)]-points[max(j-1,0)]).normalized();n=V((-delta.y,delta.x,0))*(.0016 if i%3==0 else .0009)
  pts.extend([(p.x+n.x,p.y+n.y),(p.x-n.x,p.y-n.y)])
  if j:faces.append((2*j-2,2*j-1,2*j+1,2*j))
 ob=fx_mesh('R4 C blue lightning ribbon '+str(i),pts,faces,white if i%3==0 else cyan,cc,z+.025);vis(ob)
 for f in [672,674,676,679]:ob.rotation_euler.z=(f-672)*(.09 if i%2 else -.075);key(ob,f,('rotation_euler',))
# all animated curves are linear, except exact visibility and camera markers.
for ac in bpy.data.actions:
 if ac.name.startswith(('R3 local shot','A low heroic','D f702','E f707','R4','SceneAction','CLASH/primary','艾尔妲_arm')):
  for fc in ac.fcurves:
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
# The stance schedule used by QA changes only for D/E; preserve R3 earlier feet.
for rr in D['rows']:
 if rr['f']>=702:
  for k in 'lr':
   x=next(x for x in stance_rows if x['f']==rr['f'] and x['side']==k);rr['feet'][k]={'gap':x['gap'],'xy':x['xy'],'stance':x['stance']}
(W/'witness/bake.json').write_text(json.dumps(D,indent=2))
s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(W/'render/f_');bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R4_stage.blend'))
for f in [487,489,492,496,497,508,512,514,520,672,675,679,680,702,704,706,707,713,720,729]:
 at(f);s.render.filepath=str(W/'canary'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
print('R4 CANARIES DONE',flush=True)

