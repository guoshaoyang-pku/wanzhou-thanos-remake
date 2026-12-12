import bpy, math, json, os, random
from pathlib import Path
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
s.frame_start=730;s.frame_end=989;s.render.fps=30;s.render.fps_base=1
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(int(f),subframe=f%1);U()
def key(o,f,props):
 for p in props:o.keyframe_insert(p,frame=f)
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def cv(f,ps,linear=False):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   u=(f-a)/(b-a);u=u if linear else smooth(u);return x+(y-x)*u
 return ps[-1][1]
def pulse(f,c,w):return math.exp(-.5*((f-c)/w)**2)
def geom(obs):
 if not isinstance(obs,(list,tuple)):obs=[obs]
 v=[];t=[]
 for o in obs:
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();off=len(v);v.extend(e.matrix_world@p.co for p in m.vertices);t.extend(tuple(off+i for i in q.vertices) for q in m.loop_triangles)
 return v,BVHTree.FromPolygons(v,t,all_triangles=True)
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@p.co for p in e.data.vertices]
def basis(p,xyz):
 q=p.bone.matrix_local.to_quaternion();x,y,z=xyz;p.rotation_mode='QUATERNION';p.rotation_quaternion=q.inverted()@(Q((0,0,1),z)@Q((0,1,0),y)@Q((1,0,0),x))@q
def aim(ar,p,d):
 n=(ar.matrix_world.to_3x3().inverted()@V(d)).normalized();old=(p.tail-p.head).normalized();m=(old.rotation_difference(n).to_matrix()@p.matrix.to_3x3()).to_4x4();m.translation=p.head;p.matrix=m;U()
def direct(ar,p,ch,d):
 v=ar.matrix_world.to_3x3().inverted()@V(d);o=ch.head-p.head
 if o.length<1e-7 or v.length<1e-7:return
 q=o.normalized().rotation_difference(v.normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
def joint(p,g,L1,L2,pole):
 v=g-p;n=v.normalized();d=max(abs(L1-L2)+.001,min(v.length,L1+L2-.001));v=V(pole)-p;v-=n*v.dot(n)
 if v.length<.001:v=n.cross(V((0,0,1)))
 if v.length<.001:v=n.cross(V((1,0,0)))
 x=(L1*L1-L2*L2+d*d)/(2*d);y=math.sqrt(max(0,L1*L1-x*x));return p+n*x+v.normalized()*y,p+n*d
def arm_to(ar,u,l,h,goal,pole):
 p=ar.matrix_world@u.head;q=ar.matrix_world@l.head;r=ar.matrix_world@h.head;el,end=joint(p,V(goal),(q-p).length,(r-q).length,pole)
 direct(ar,u,l,el-p);direct(ar,l,h,end-ar.matrix_world@l.head)
 return (ar.matrix_world@h.head-V(goal)).length
def set_target(ar,p,goal):
 m=p.matrix.copy();m.translation+=ar.matrix_world.inverted().to_3x3()@(V(goal)-ar.matrix_world@p.head);p.matrix=m;U()
def sole(mm,ids):
 e=mm.evaluated_get(bpy.context.evaluated_depsgraph_get());p=[e.matrix_world@e.data.vertices[i].co for i in ids];return min(x.z for x in p),sum(p,V())/len(p)
def solvefoot(ar,mm,p,ids,goal,lift,anchor=None,foot=None):
 g=V(goal);best=None
 for i in range(9):
  set_target(ar,p,g)
  if foot:
   m=foot.bone.matrix_local.to_3x3().to_4x4();m.translation=foot.head;foot.matrix=m;U()
  z,c=sole(mm,ids);err=.006+lift-z;dx=anchor.x-c.x if anchor is not None else 0;dy=anchor.y-c.y if anchor is not None else 0
  v=abs(err)+math.hypot(dx,dy)
  if best is None or v<best[0]:best=(v,g.copy())
  if abs(err)<.0015 and math.hypot(dx,dy)<.002:break
  g+=V((max(-.07,min(.07,dx)),max(-.07,min(.07,dy)),max(-.10,min(.10,err))))
 set_target(ar,p,best[1])
 if foot:
  m=foot.bone.matrix_local.to_3x3().to_4x4();m.translation=foot.head;foot.matrix=m;U()
 return sole(mm,ids)
def empty(n):
 o=O.new(n,None);s.collection.objects.link(o);o.rotation_mode='QUATERNION';o.empty_display_size=.09;return o
# SHIELD base keeps same linked objects and exact B00 boundary, not a duplicate or new append of Titan.
at(990);ov={o.override_library.reference.name:o for o in s.objects if o.override_library}
root=ov['TITAN_ROOT'];ta=ov['TITAN_RIG'];sw=ov['TITAN_SWORD_GRIP'];tm=ov['TITAN.body'];tface=ov['TITAN.face']
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
allsteel=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render];steel=[o for o in allsteel if 'Sable' in o.name or 'Cobertor' in o.name]
assert all(o.data.library for o in body+allsteel) and len(ta.pose.bones)==133
def tb(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
def tp(n):return ta.matrix_world@tb(n).head
S990=sw.matrix_world.copy();K=(ta.matrix_world@tb('hand_r').matrix).inverted()@S990
# f990 fixed source state, preserve exact keys. Before f990 freeze original sword offset and
# use the original Child-Of; no edit to source library.
co=sw.constraints[0];assert co.type=='CHILD_OF' and co.target==ta
swbasis=sw.matrix_basis.copy();sws=sw.matrix_world.to_scale().x;root_scale=root.scale.copy();cam0=O['B00'];cam990=cam0.matrix_world.copy();lens990=cam0.data.lens
t990={p.name:p.matrix_basis.copy() for p in ta.pose.bones};props990={k:ta[k] for k in ('JawOpen','Blink','FaceBrow','Smirk','TwoHandGrip')}
root990=root.location.copy();yaw990=root.rotation_quaternion.copy()
at(991);root991=root.location.copy();sw991=sw.matrix_world.copy()
at(990);tf={k:tp('CTRL_Foot_IK.'+k.upper()) for k in 'lr'}
tids=json.loads((W.parent/'CLASH/round3/witness/bake.json').read_text())['foot_ids'];tc0={k:sole(tm,tids[k])[1] for k in 'lr'}
# Local object material slots on the sword (keep linked mesh and rig data).
# Run texture-preserving bronze equivalent of copied LOR script; don't mutate linked IDs.
tint={'Sable':(.62,.46,.22,1),'Cobertor':(.50,.36,.17,1),'Empunadura':(.42,.30,.14,1),'Mango':(.50,.36,.17,1)}
mats={}
for o in allsteel:
 for slot in o.material_slots:
  m=slot.material
  if not m or not m.use_nodes:continue
  k=next((x for x in tint if m.name.startswith(x)),None)
  if not k and m.name.startswith('TITAN brushed bronze'):k='Sable'
  if not k:continue
  if m.name not in mats:
   c=m.copy();c.name=m.name+' SEG2 bronze local';nt=c.node_tree;bs=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
   if bs:
    n=nt.nodes.new('ShaderNodeMixRGB');n.name='LOR_bronze';n.blend_type='MULTIPLY';n.inputs[0].default_value=1;n.inputs[2].default_value=tint[k]
    if bs.inputs['Base Color'].is_linked:nt.links.new(bs.inputs['Base Color'].links[0].from_socket,n.inputs[1])
    else:n.inputs[1].default_value=bs.inputs['Base Color'].default_value
    nt.links.new(n.outputs[0],bs.inputs['Base Color'])
    for a in nt.nodes:
     if a.type=='BUMP':a.inputs['Strength'].default_value=min(a.inputs['Strength'].default_value,.015)
   mats[m.name]=c
  slot.link='OBJECT';slot.material=mats[m.name]
print('BRONZE',len(mats),flush=True)
# Import native middle hero and prop. Official assets only. Preserve helper hide flags.
cols=[]
for typ in ('rig','prop'):
 with bpy.data.libraries.load(str(P/'lindverne'/(typ+'.blend')),link=False) as (src,dst):dst.collections=['SUNBRINGER_LINDVERNE'+('_PROP' if typ=='prop' else '')]
 col=dst.collections[0];s.collection.children.link(col);cols.append(col)
hero=O['SB_LINDVERNE'];ha=O['林德薇恩_arm'];hm=O['林德薇恩_mesh'];hp=O['SB_LINDVERNE_PROP'];pa=next(o for o in cols[1].objects if o.type=='ARMATURE');hw=next(o for o in pa.children if o.type=='MESH')
for c in cols:
 for o in list(c.all_objects):
  if o.type=='MESH' and o not in [hm,hw]:o.hide_render=True
hb={k:ha.pose.bones[v['bone']] for k,v in json.loads((P/'lindverne/axes.json').read_text())['axes'].items()}
hero.rotation_mode='QUATERNION';hero.scale=(1,1,1);hero.rotation_quaternion=Q((0,0,1),math.pi)
U()
# real middle sword -X tip, grip at Prop1; rigid prop follows driver, wrist constraint uses actual socket.
inv=hp.matrix_world.inverted();socket=inv@pa.matrix_world@pa.pose.bones['Bip002 Prop1'].head
vs=[inv@hw.matrix_world@v.co for v in hw.data.vertices];tipidx=min(range(len(vs)),key=lambda i:vs[i].x);tiplocal=vs[tipidx].copy()
driver=empty('SEG2 LIND sword right grip driver');hp.rotation_mode='QUATERNION';scale=1.08;hp.matrix_world=M.Scale(scale,4)@M.Translation(-socket)
cc=hp.constraints.new('CHILD_OF');cc.target=driver;cc.inverse_matrix=M.Identity(4);cc.name='SEG2 native sword rigid primary grip'
p=hb['hand.R'];rest=p.bone.matrix_local.to_quaternion();palmDir=V((0,0,1));rq=(rest@V((0,1,0))).rotation_difference(palmDir)@rest
rs=empty('SEG2 LIND right wrist socket');rs.matrix_world=M.Translation(socket-palmDir*p.bone.length*.35/scale)@rq.to_matrix().to_4x4()@M.Scale(1/scale,4)
c=rs.constraints.new('CHILD_OF');c.target=hp;c.inverse_matrix=M.Identity(4)
c=p.constraints.new('COPY_TRANSFORMS');c.target=rs;c.target_space='WORLD';c.owner_space='WORLD'
# lower support groups from real rest shoes
gr={i:v.name for i,v in enumerate(hm.vertex_groups)};ids={}
for k,sign in [('L',1),('R',-1)]:
 pref='左' if k=='L' else '右'
 ps=[v for v in hm.data.vertices if v.co.x*sign>.018 and v.co.z<.11 and sum(w.weight for w in v.groups if gr[w.group].startswith(pref) and ('足' in gr[w.group] or 'つま先' in gr[w.group] or 'ひざ' in gr[w.group]))>.4]
 mn=min(v.co.z for v in ps);ids[k]=[v.index for v in ps if v.co.z<mn+.044]
print('MID ASSET',hw.name,'tip',tipidx,list(tiplocal),'socket',list(socket),'sole',[(k,len(v)) for k,v in ids.items()],flush=True)
# source "small ally" on left in long two shot; use already bound native Dracaene from SHIELD,
# maintain f990 exact existing transform. Offscreen during fast fight. 
dr=O['SB_DRACAENE'];dm=O['德蕾琪娜_mesh'];dar=O['德蕾琪娜_arm'];dp=O['SB_DRACAENE_PROP'];dmesh=O['武器_mesh']
db={k:dar.pose.bones[v['bone']] for k,v in json.loads((P/'dracaene/axes.json').read_text())['axes'].items()}
d990=dr.matrix_world.copy();dpose={k:p.matrix_basis.copy() for k,p in db.items()}
# hide shield in this shot: source long dialogue has no clear shield; do not change f990 state.
# PMX helpers always remain hidden.
for o in [dm,dmesh]:
 for f,val in [(730,True),(851,True),(852,o==dmesh),(954,o==dmesh),(955,True),(989,True),(990,o.hide_render)]:
  o.hide_render=val;o.keyframe_insert('hide_render',frame=f)
# remove former shield segment markers (only local copy), preserve B00 camera and f990 keys
for marker in list(s.timeline_markers):s.timeline_markers.remove(marker)
cuts=[730,761,779,796,836,852,955,990]
shotnames=['S20 approach','S21 blade clash','S22 counter close','S23 Titan recoil','S24 impact insert','S25 exchange','B00']
cams=[]
for i,(name,lens) in enumerate(zip(shotnames,[30,30,46,48,34,43,28])):
 if name=='B00':c=cam0
 else:
  d=bpy.data.cameras.new(name);d.lens=lens;d.sensor_fit='HORIZONTAL';d.sensor_width=36;d.clip_start=.03;d.clip_end=120;c=O.new(name,d);s.collection.objects.link(c);c.rotation_mode='QUATERNION'
 cams.append(c);s.timeline_markers.new(name,frame=cuts[i]).camera=c
s.timeline_markers.new('B00 boundary witness',frame=990).camera=cam0
# neutral environment reuses simple SHIELD base; disable SHIELD's contact sparks and halo before own range.
for o in list(s.objects):
 if o.name.startswith(('contact spark','R3 B06 distant warm optical halo')):o.hide_render=True
# preserve only original SHIELD f990 boundary visibility states (these effects are inactive there).
if O.get('blade-shield contact point'):
 d=O['blade-shield contact point'].data;d.energy=0;d.keyframe_insert('energy',frame=730);d.keyframe_insert('energy',frame=989)
# contact lighting anchored to actual steel point; no light before real contact anchor.
ld=bpy.data.lights.new('SEG2 real blade contact','POINT');ld.color=(.18,.40,1);ld.shadow_soft_size=.25;lo=O.new(ld.name,ld);s.collection.objects.link(lo)
# native sword orientation: -X is blade leading; preserve sign by constructing orthonormal basis.
def sq(direction,roll=0):
 x=-V(direction).normalized();up=V((0,0,1))
 if abs(x.dot(up))>.94:up=V((1,0,0))
 z=(up-x*x.dot(up)).normalized();y=z.cross(x).normalized();return M((x,y,z)).transposed().to_quaternion()@Q((1,0,0),roll)
# boss sword basis: local X thickness normal +Y, local +Y blade rising along world diagonal.
def tq(tilt):
 x=V((0,1,0));y=V((math.cos(tilt),0,math.sin(tilt))).normalized();z=x.cross(y).normalized();return M((x,y,z)).transposed().to_quaternion()
def hero_x(f):return cv(f,[(730,-.70),(740,-.48),(752,-.28),(760,-.25),(779,-.32),(796,-.55),(811,-.70),(835,-.78),(852,-1.9),(954,-1.9),(989,-1.9)])
def hero_y(f):return cv(f,[(730,-5.6),(741,-2.0),(743,-1.12),(748,-1.45),(761,-1.32),(766,-1.02),(773,-1.52),(777,-1.10),(779,-1.30),(789,-1.15),(795,-.96),(800,-1.40),(816,-1.75),(834,-1.55),(836,-1.65),(852,-2.5),(954,-2.5),(989,-2.5)])
def titan_y(f):return cv(f,[(730,2.20),(739,1.95),(743,1.52),(753,1.92),(761,1.60),(766,1.48),(773,1.9),(777,1.50),(779,1.82),(790,1.60),(795,1.35),(800,1.9),(813,2.35),(825,2.55),(834,2.85),(843,3.40),(852,3.6),(954,3.6),(955,7.2),(989,.3552)],True)
def footplan(f,pts):
 # pts: (start,end,x,y,lift) absolute future stance target. First tuple stationary.
 cur=V(pts[0][2:4]+[.11]) if isinstance(pts[0][2:4],list) else V((pts[0][2],pts[0][3],.11))
 for a,b,x,y,h in pts[1:]:
  dst=V((x,y,.11))
  if f<a:return cur,0,True
  if f<b:
   u=(f-a)/(b-a);return cur.lerp(dst,smooth(u)),h*math.sin(math.pi*u)**1.25,False
  cur=dst
 return cur,0,True
# explicit hero running plants, approach root moves ~4m in 0.4s; allow flight phase,
# stance near root path, no translating planted feet.
hplans={
'L':[(730,730,-.58,-5.36,0),(731,735,-.48,-4.05,.19),(736,740,-.38,-2.45,.20),(741,744,-.22,-.85,.22),(751,758,-.14,-1.51,.11),(762,767,-.16,-.78,.16),(770,775,-.18,-1.28,.12),(783,789,-.34,-.93,.14),(797,805,-.50,-1.62,.18),(825,835,-.67,-1.35,.17)],
'R':[(730,730,-.86,-5.71,0),(730,733,-.76,-4.90,.17),(734,738,-.67,-3.0,.23),(739,743,-.54,-1.26,.23),(746,751,-.49,-1.70,.13),(756,763,-.49,-1.48,.16),(765,771,-.49,-1.54,.12),(774,779,-.47,-1.17,.14),(789,795,-.57,-1.13,.16),(800,810,-.78,-1.93,.13),(833,842,-.92,-1.80,.12)]}
# use running foot plan generated from root for long shot after f955, anchored final f990.
# before f955 set titan alternating sparse recoil steps.
tplans={
'l':[(730,730,.41,2.04,0),(737,743,.38,1.20,.23),(747,754,.38,1.95,.19),(760,766,.36,1.16,.18),(770,775,.37,1.72,.18),(791,796,.36,1.2,.17),(802,811,.42,2.17,.26),(826,835,.41,2.70,.22),(837,845,.38,3.45,.22)],
'r':[(730,730,-.39,2.40,0),(742,748,-.39,1.95,.19),(755,762,-.38,1.72,.18),(766,773,-.38,2.06,.23),(776,784,-.38,1.66,.19),(797,805,-.39,2.32,.22),(813,823,-.41,2.78,.22),(833,842,-.38,3.55,.21)]}
# Neutral masks and action timing:
# contacts are tentative source FX anchors, not a claim of independently visible exact source blade geometry.
contacts=[743,766,777,795]
def contact_weight(f):
 return max([max(0,1-abs(f-k)/3.0) for k in contacts])
def grip_sword(f,S,elbow_deg=0):
 desired=ta.matrix_world.inverted()@S@K.inverted();u,l,h=[tb(n+'_r') for n in ['upperarm','lowerarm','hand']]
 p=ta.matrix_world@u.head;goal=ta.matrix_world@desired.translation;axis=(goal-p).normalized()
 pole=p+V((-.8,.25,-.55));pole=p+Q(axis,math.radians(elbow_deg))@(pole-p)
 err=arm_to(ta,u,l,h,goal,pole);m=desired.to_quaternion().to_matrix().to_4x4();m.translation=h.head;h.matrix=m;U();return err
def capfit(k):
 p=tb('CTRL_Armor.'+k.upper());c=tb('clavicle_'+k);u=tb('upperarm_'+k);dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion();q=dc.slerp(du,.42);p.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-p.bone.head_local)@p.bone.matrix_local;U()
# use actual native blade side face from rest mesh transformed to sword local
at(990);localv=[];localtri=[]
for o in steel:
 off=len(localv);localv.extend(sw.matrix_world.inverted()@o.matrix_world@v.co for v in o.data.vertices);o.data.calc_loop_triangles();localtri.extend(tuple(off+i for i in t.vertices) for t in o.data.loop_triangles)
bt=BVHTree.FromPolygons(localv,localtri,all_triangles=True);cp=None
for y in [-.62,-.75,-.85,.62,.75]:
 p,n,i,d=bt.ray_cast(V((-3,y,0)),V((1,0,0)))
 if p is not None:cp=p;break
assert cp is not None
minx=min(v.x for v in localv)
print('TITAN CONTACT FACE',list(cp),'scale',sws,'minx',minx,flush=True)
clash=json.loads((W/'witness/clash_end.json').read_text())['729'];clashbasis={k:M(v['basis']) for k,v in clash['bones'].items()}
# prepare run path so f989 relative foot/pose and camera continuity are explicit, and f990 keys untouched.
# 35 frames from y7.2 to y.3552, ending at ~0.35m/f.
def runy(f):
 u=(f-955)/34;return 7.2-6.8448*(.42*u+.58*u*u)
def runfoot(f,k):
 # last 2 frames blend to exact f990 local-relative stance.
 side=.3712 if k=='l' else -.3712
 t=(f-955+(0 if k=='l' else 6))/12;i=math.floor(t);u=t-i
 if f>=986:
  a=smooth((f-985)/5);g=V((side,runy(f)+(tf[k].y-root990.y),tf[k].z));return g,.04*(1-a)*math.sin(math.pi*a),False,None
 # each step advances planted target, follow actual root at midstance.
 start=955+i*12-(0 if k=='l' else 6);land=min(989,max(955,start+6))
 y=runy(land);prev=runy(max(955,start-6))
 if u<.5:
  z=u*2;return V((side,prev+(y-prev)*smooth(z),.26)),.21*math.sin(math.pi*z)**1.25,False,None
 return V((side,y,.26)),0,True,V((side,y,0))
def cam_at(c,f,loc,look,roll=0):
 c.location=loc;c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(look)-c.location).to_track_quat('-Z','Y')@Q((0,0,1),roll);key(c,f,('location','rotation_quaternion'))
def set_uv(c,p,u,v):
 for _ in range(6):
  U();q=world_to_camera_view(s,c,p);ex=q.x-u;ey=1-q.y-v
  if abs(ex)+abs(ey)<.0001:break
  c.rotation_quaternion=c.rotation_quaternion@Q((0,1,0),-math.atan(ex*36/c.data.lens))@Q((1,0,0),-math.atan(ey*36/c.data.lens*9/16))
# Per shot camera plan; source is analyzed locally. No extra cuts on color events.
plan=[
 {'shot':'S20','range':[730,760],'lens':30,'height_m':.48,'source_huv_prior':[.90,.42,.50],'action':'Lindverne enters from left, low fast track; f743 blue collision cue; re-aim','confidence':'source role high, exact contact provisional'},
 {'shot':'S21','range':[761,778],'lens':30,'height_m':.62,'source_huv_prior':[1,.50,.50],'action':'weak cut candidate; close bind, f765–768 blue, f776–778 flash','confidence':'weak cut needs visual confirmation'},
 {'shot':'S22','range':[779,795],'lens':46,'height_m':.73,'source_huv_prior':[1,.47,.50],'action':'Lindverne close counter-swing, residual blue then f792–795 bright hit','confidence':'hero identity and blade contact provisional'},
 {'shot':'S23','range':[796,835],'lens':48,'height_m':.83,'source_huv_prior':[.88,.54,.54],'action':'Titan face/upper body staggers, defensive sword; pink impact f834–835','confidence':'purple face evidence high, exact arm choreography estimated'},
 {'shot':'S24','range':[836,851],'lens':34,'height_m':.58,'source_huv_prior':[.0,.5,.5],'action':'weak cut candidate, stationary aftermath background f836–839 and f849–851; f840–846 effect','confidence':'static frames measured, shot semantics provisional'},
 {'shot':'S25','range':[852,954],'lens':43,'height_m':1.0,'source_huv_prior':[.91,.73,.55],'action':'blue tint f852–854, Titan right foreground with small pale ally at left, settle and exchange attention','confidence':'two face landmarks/colors, ally identity provisional'},
 {'shot':'B00','range':[955,989],'lens':28,'height_m':.38,'source_huv_prior':[.73,.52,.53],'action':'front run toward lens, late surge into f990 existing B00','confidence':'source landmarks and SHIELD continuous endpoint'}]
(W/'reference/shot_plan.json').write_text(json.dumps(plan,indent=2,ensure_ascii=False))
rows=[];anchH={};anchT={}
# Native actions on local overrides. Source body/weapon stays linked.
for f in range(730,990):
 at(f);i=next(i for i in range(7) if cuts[i]<=f<cuts[i+1]);cam=cams[i]
 hv=f<836
 for o in [hm,hw]:o.hide_render=not hv;o.keyframe_insert('hide_render',frame=f)
 # local hero motion, independent arm/foot support, cloth.
 hero.location=(hero_x(f),hero_y(f),-.06);hero.rotation_quaternion=Q((0,0,1),math.pi);key(hero,f,('location','rotation_quaternion'))
 if hv:
  fs={k:footplan(f,hplans[k]) for k in 'LR'};maxd=max(abs(x[0].y-hero.location.y) for x in fs.values());hero.location.z=-.045-max(0,maxd-.34)*.44;key(hero,f,('location',));U()
  tilt=cv(f,[(730,.46),(741,.68),(743,.36),(753,.22),(766,.39),(777,.45),(795,.32),(805,-.11),(835,.12)])
  for k in ['spine','chest','head','neck']:
   pb=hb[k];pb.location=(0,0,0);basis(pb,((tilt*.52 if k=='spine' else tilt*.25 if k=='chest' else -tilt*.18),.035*math.sin(f*.17),.06*math.sin(f*.26)));key(pb,f,('location','rotation_quaternion'))
  U()
  for k in 'LR':
   p0,lift,stance=fs[k];pb=hb['foot_ik.'+k];pb.rotation_mode='QUATERNION';pb.rotation_quaternion=Q();pb.location=(0,0,0);U()
   if not stance:anchH.pop(k,None)
   p0.z=.11+lift;g,c=solvefoot(ha,hm,pb,ids[k],p0,lift,anchH.get(k))
   if stance and k not in anchH:anchH[k]=c.copy()
   key(pb,f,('location','rotation_quaternion'))
  # sword local -X forward. Distinct sweep pulses at beats; never flip to handle.
  ang=cv(f,[(730,-.45),(738,-.22),(743,.10),(751,.50),(761,-.28),(766,.12),(773,.70),(777,.10),(779,.40),(787,-.34),(795,.11),(800,.65),(809,1.05),(822,.44),(834,.14),(835,.30)])
  sideways=cv(f,[(730,-.36),(741,.14),(743,.05),(752,.72),(761,-.48),(766,.05),(774,-.65),(777,.06),(779,-.68),(788,.55),(795,.04),(808,.62),(824,-.5),(835,.12)])
  direction=V((sideways,math.cos(ang),math.sin(ang))).normalized()
  shoulder=ha.matrix_world@hb['upper_arm.R'].head
  grip=shoulder+V((-.12,.16,-.20+(.08 if f>=779 else 0)))
  driver.location=grip;driver.rotation_quaternion=sq(direction,.22*math.sin(f*.13));key(driver,f,('location','rotation_quaternion'));U()
  # actual wrist socket and native right shoulder/elbow; left free not T pose.
  for k in 'LR':
   u,l,h=[hb[x+'.'+k] for x in ('upper_arm','forearm','hand')]
   sh=ha.matrix_world@u.head
   if k=='R':goal=rs.matrix_world.translation.copy();pole=sh+V((-.6,-.05,-.42))
   else:goal=sh+V((.11,.10+.07*math.sin(f*.31),-.32));pole=sh+V((.55,0,-.5))
   arm_to(ha,u,l,h,goal,pole)
   if k=='L':aim(ha,h,V((.12,.18,-1)))
   for pb in [u,l,h] if k=='L' else [u,l]:key(pb,f,('location','rotation_quaternion','rotation_euler'))
  for pb in ha.pose.bones:
   if pb.name in ['Ctr_B_Skirt_01_1','Ctr_F_Skirt_01_1','Ctr_L_Skirt_A_01_1','Ctr_R_Skirt_A_01_1','Ctr_B_Hair_D_01_1']:
    basis(pb,(.12*math.sin((f-730)*.24-.7),.07*math.sin(f*.21),0));key(pb,f,('rotation_quaternion',))
  for n,val in [('まばたき',.85*pulse(f,754,1.5)),('怒り目',.5+.3*contact_weight(f)),('あ',.22*pulse(f,792,2.5))]:
   sk=hm.data.shape_keys.key_blocks.get(n)
   if sk:sk.value=val;sk.keyframe_insert('value',frame=f)
  U()
 else:
  # hidden official rig retains last authored non-T pose, no keys clearing.
  fs={}
 # Titan starts from CLASH end local pose, normalized to SHIELD scale.
 # At f730 preserve local prior pose; then blend to natural stance and weapon action.
 for p in ta.pose.bones:
  if p.name in t990:
   p.rotation_mode='QUATERNION';p.matrix_basis=t990[p.name]
 # preserve fixed source sword local offset in segment (actual Child Of).
 sw.rotation_mode='QUATERNION';sw.matrix_basis=swbasis;key(sw,f,('location','rotation_quaternion','scale'));ta['TwoHandGrip']=0.;ta.update_tag();U()
 # titan root facing front -Y, body and sword.
 if f<955:
  ty=titan_y(f);tx=.32+cv(f,[(730,0),(795,.04),(835,.4),(852,.55),(954,.55)])
  root.location=(tx,ty,0);root.rotation_quaternion=Q((0,0,1),cv(f,[(730,0),(743,.06),(779,-.09),(796,-.18),(820,.19),(834,-.22),(852,-.30),(954,-.03)]))
  blend=1-smooth((f-730)/8)
  if blend>0:
   for pb in ta.pose.bones:
    if pb.name in clashbasis and pb.name not in [tb('CTRL_Foot_IK.L').name,tb('CTRL_Foot_IK.R').name]:
     pb.matrix_basis=t990[pb.name].lerp(clashbasis[pb.name],blend)
  load=cv(f,[(730,.25),(743,.82),(754,.43),(766,.92),(777,.86),(795,.65),(803,-.4),(816,.2),(834,-.6),(845,-.20),(852,.08),(954,.10)])
  for n,amt in [('pelvis',.13),('spine_01',.09),('spine_02',.12),('spine_03',.12),('spine_04',.10),('spine_05',.09),('neck_01',-.11),('neck_02',-.08),('head',-.21)]:
   pb=tb(n);basis(pb,(load*amt,.05*math.sin(f*.25)*(1 if n=='head' else .3),.035*math.sin(f*.13)))
  # crouch in pelvis local height (bone space native cm)
  pel=tb('pelvis');pel.location+=pel.bone.matrix_local.to_3x3().inverted()@V((0,0,-cv(f,[(730,7),(743,25),(761,15),(777,22),(796,16),(834,13),(852,9),(954,7)])))
  U()
  # sword face normal along +Y, contact from Lind true tip. Between contacts no clipping,
  # enforce front-to-back separation using actual maximum weapon Y; no pasted spark.
  tilt=math.radians(cv(f,[(730,29),(742,30),(750,40),(761,-18),(766,28),(773,-35),(777,32),(779,45),(788,-35),(795,28),(800,55),(810,-45),(820,35),(834,50),(843,20),(852,30),(954,28)]))
  q=tq(tilt);S=q.to_matrix().to_4x4()@M.Scale(sws,4)
  if hv:
   pv=verts(hw);tip=pv[tipidx];mx=max(p.y for p in pv)
   w=contact_weight(f);sep=.003 if f in contacts else .09+.30*(1-w)
   # point on actual blade, if no imminent contact keep sword center near boss front.
   ref=V((tip.x,max(mx+sep+(cp.x-minx)*sws,ty-.86 if w==0 else -100),max(.92,tip.z)))
   if w<1e-4:ref.x=cv(f,[(730,.12),(795,.0),(835,.25)])
   # ground lower edge guard: choose more horizontal tilt if contact at low height.
   S.translation=ref-S.to_3x3()@cp
   minz=min((S@v).z for v in localv)
   if minz<.035:
    q=tq(tilt*.45);S=q.to_matrix().to_4x4()@M.Scale(sws,4);S.translation=ref-S.to_3x3()@cp
   if f in contacts:
    root.location.y=S.translation.y+.82;root.location.x=S.translation.x+.24
  else:
   S.translation=(root.location.x-.25,root.location.y-.82,1.65)
  key(root,f,('location','rotation_quaternion','scale'));U()
  # if desired sword unreachable, adjust root only at nominated contact anchors.
  # evaluate several right elbow solutions without moving the steel face.
  u,l,h=[tb(n+'_r') for n in ['upperarm','lowerarm','hand']];pbases={p.name:p.matrix_basis.copy() for p in [u,l,h,tb('CTRL_Armor.R')]}
  desired=ta.matrix_world.inverted()@S@K.inverted();should=tp('upperarm_r');goal=ta.matrix_world@desired.translation
  L=(tp('lowerarm_r')-should).length+(tp('hand_r')-tp('lowerarm_r')).length
  if f in contacts and (goal-should).length>L-.02:
   de=goal-should;er=(de.length-L+.05);root.location+=de.normalized()*er;root.location.z=0;key(root,f,('location',));U()
  best=None
  for deg in [0,45,-45,90,-90,135]:
   for p in [u,l,h,tb('CTRL_Armor.R')]:p.matrix_basis=pbases[p.name]
   U();err=grip_sword(f,S,deg);capfit('r')
   sv,st=geom(steel);bv,bt=geom(body);own=len(st.overlap(bt));sd=(sw.matrix_world.translation-S.translation).length;score=own+sd*3000+max(0,.01-min(p.z for p in sv))*5000
   if best is None or score<best[0]:best=(score,deg,own,sd,{p.name:p.matrix_basis.copy() for p in [u,l,h,tb('CTRL_Armor.R')]})
   if own==0 and sd<.003:break
  _,deg,own,sd,bb=best
  for p in [u,l,h,tb('CTRL_Armor.R')]:p.matrix_basis=bb[p.name]
  U()
  # Free left arm reacts to impacts; keep below shoulder, outside sword.
  lu,ll,lh=[tb(n+'_l') for n in ['upperarm','lowerarm','hand']]
  sh=tp('upperarm_l');goal=sh+V((.39+.10*math.sin(f*.17),-.20-.10*pulse(f,803,4),-.60+.35*contact_weight(f)))
  arm_to(ta,lu,ll,lh,goal,sh+V((.6,.2,-.4)));lh.rotation_quaternion=Q((0,0,1),.12*math.sin(f*.2));U();capfit('l')
  # foot IK in world, contact plant target selected once; avoid root sliding
  feet={}
  for k in 'lr':
   p0,lift,stance=footplan(f,tplans[k])
   if f>=852:p0=V((root.location.x+(.37 if k=='l' else -.37),3.4 if k=='l' else 3.8,.26));lift=0;stance=True
   # adapt stance only for new interval; true foot lock in world.
   if not stance:anchT.pop(k,None)
   p0.z=.26+lift
   if f==852:anchT.pop(k,None)
   g,c=solvefoot(ta,tm,tb('CTRL_Foot_IK.'+k.upper()),tids[k],p0,lift,anchT.get(k),tb('foot_'+k))
   if stance and k not in anchT:anchT[k]=c.copy()
   feet[k]={'gap':g,'xy':list(c.xy),'stance':stance}
 else:
  # B00 run: native SHIELD endpoint exact, plus extrapolated camera and alternating foot phases.
  y=runy(f);root.location=(0,y,0);root.rotation_quaternion=yaw990.copy();key(root,f,('location','rotation_quaternion','scale'))
  v=smooth((f-979)/11);ph=(f-955)*math.tau/12
  for n,am in [('pelvis',.06),('spine_01',.06),('spine_02',.04),('spine_03',.04),('neck_01',-.04),('head',-.04)]:
   p=tb(n);p.matrix_basis=t990[p.name];q=p.bone.matrix_local.to_quaternion();p.rotation_quaternion=p.rotation_quaternion@Q(q.inverted()@V((1,0,0)),am*(1-v)*math.sin(ph));U()
  U()
  # sword remains actual original f990 orientation, small natural counter-swing fading at seam.
  S=S990.copy();S.translation+=root.location-root990+V((.10*math.sin(ph)*(1-v),0,.15*math.sin(ph+.6)*(1-v)))
  S=(Q((0,0,1),.12*math.sin(ph)*(1-v)).to_matrix().to_4x4()@S.to_quaternion().to_matrix().to_4x4())@M.Scale(sws,4);S.translation=S990.translation+(root.location-root990)+V((.10*math.sin(ph)*(1-v),0,.15*math.sin(ph+.6)*(1-v)))
  grip_sword(f,S,30);capfit('r')
  # blend exact SHIELD arm/wrist near f990 (no constraint break).
  lu,ll,lh=[tb(n+'_l') for n in ['upperarm','lowerarm','hand']];sh=tp('upperarm_l');goal=sh+V((.25,-.36+.27*math.sin(ph),-.48+.20*math.cos(ph)))
  arm_to(ta,lu,ll,lh,goal,sh+V((.6,.3,-.4)));capfit('l')
  for pb in [tb(n) for n in ['upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','CTRL_Armor.R','CTRL_Armor.L']]:
   pb.matrix_basis=pb.matrix_basis.lerp(t990[pb.name],v)
  U();feet={}
  for k in 'lr':
   p0,lift,stance,anchor=runfoot(f,k);p0.z+=lift
   g,c=solvefoot(ta,tm,tb('CTRL_Foot_IK.'+k.upper()),tids[k],p0,lift,anchor,tb('foot_'+k))
   feet[k]={'gap':g,'xy':list(c.xy),'stance':stance}
  # Last frame uses f990 relative bone values and exact previous root velocity. Existing f990 unchanged.
  if f==989:
   root.location=root990-(root991-root990);key(root,f,('location','rotation_quaternion','scale'))
   for pb in ta.pose.bones:pb.matrix_basis=t990[pb.name]
   U()
   for k in 'lr':
    z,c=sole(tm,tids[k]);feet[k]={'gap':z,'xy':list(c.xy),'stance':False}
 # facial drivers: use original source float types; JawOpen may int, no mesh alteration
 if f<955:
  ta['FaceBrow']=cv(f,[(730,.68),(743,.83),(766,.93),(795,.98),(802,.9),(820,.75),(834,.95),(852,.50),(954,.62)])
  ta['JawOpen']=int(max(pulse(f,798,3),pulse(f,820,5),pulse(f,879,4),pulse(f,899,3),pulse(f,926,4),pulse(f,943,4))>.43)
  ta['Blink']=.8*max(pulse(f,805,1.2),pulse(f,901,1.2),pulse(f,939,1.5));ta['Smirk']=.16 if 852<=f<=954 else .02
 else:
  for k,val in props990.items():ta[k]=val
 ta.update_tag();U()
 for pb in ta.pose.bones:
  if pb.name.startswith(('pelvis','spine','neck','head','clavicle','upperarm','lowerarm','hand','foot','CTRL_','index','middle','ring','pinky','thumb','metacarpal')):key(pb,f,('location','rotation_quaternion','scale'))
 for k in props990:ta.keyframe_insert(data_path='["'+k+'"]',frame=f)
 # Small white-haired left ally in f852–954, idle grounded, glance to Titan; retain SHIELD rig.
 if 852<=f<=954:
  dr.location=(-1.24,.68,-.035);dr.rotation_mode='QUATERNION';dr.rotation_quaternion=Q((0,0,1),math.pi*.86);key(dr,f,('location','rotation_quaternion'))
  for k,xyz in [('spine',(.04,0,.025)),('chest',(.025,0,.04)),('head',(-.02,.04*math.sin(f*.09),.15+.07*math.sin(f*.19))),('neck',(-.03,0,.03))]:
   pb=db[k];basis(pb,xyz);key(pb,f,('rotation_quaternion',))
  U()
  for k,sg in [('L',1),('R',-1)]:
   u,l,h=[db[n+'.'+k] for n in ['upper_arm','forearm','hand']];sh=dar.matrix_world@u.head
   arm_to(dar,u,l,h,sh+V((sg*.09,.07,-.34)),sh+V((sg*.4,.0,-.4)))
   aim(dar,h,V((sg*.05,.1,-1)))
   for pb in [u,l,h]:key(pb,f,('location','rotation_quaternion','rotation_euler'))
  for n in ['まばたき','あ']:
   sk=dm.data.shape_keys.key_blocks.get(n)
   if sk:sk.value=.6*pulse(f,930,2) if n=='まばたき' else .24*max(pulse(f,884,4),pulse(f,913,3),pulse(f,929,4));sk.keyframe_insert('value',frame=f)
 # cameras: explicit shot fit, no pose-driven source-image overlays.
 if i==0:
  center=hero.location+V((.06,.6,.93));dist=cv(f,[(730,2.4),(743,2.8),(760,3.4)])
  cam_at(cam,f,center+V((-1.2,-dist,.48-center.z)),center+V((.28,.30,.13)),.035*math.sin(f*.35))
 elif i==1:
  center=(hero.location+root.location)*.5+V((0,0,1.15));cam_at(cam,f,center+V((-3.5,-1.85,-.50)),center+V((.05,.10,.20)),.10*math.sin((f-761)*.28))
 elif i==2:
  center=hero.location+V((0,0,1.22));cam_at(cam,f,center+V((-.65,2.0,-.49)),center+V((.05,.07,.08)),.13*math.sin((f-779)*.35))
 elif i==3:
  head=tp('head');az=cv(f,[(796,-1.70),(802,-1.94),(808,-1.82),(820,-1.35),(834,-1.42)]);dist=cv(f,[(796,2.8),(802,2.6),(816,3.15),(834,3.1)])
  loc=head+V((dist*math.cos(az),dist*math.sin(az),-1.18));cam_at(cam,f,loc,head+V((0,0,-.35)),.10*math.sin((f-796)*.32))
  set_uv(cam,head,cv(f,[(796,.52),(802,.365),(808,.42),(820,.625),(834,.64)]),cv(f,[(796,.48),(802,.41),(808,.30),(820,.43),(834,.36)]));key(cam,f,('rotation_quaternion',))
 elif i==4:
  # still aftermath angle, preserve static 836–839 /849–851, hit motion between.
  cam_at(cam,f,V((-4.0,-.9,.58)),V((-1.0,4.0,.84)),.025*pulse(f,843,2))
 elif i==5:
  head=tp('head');center=head+V((0,0,-.30));loc=V((-2.6,root.location.y-3.0,1.45));cam_at(cam,f,loc,center,.016*math.sin((f-852)*.07));set_uv(cam,head,cv(f,[(852,.76),(875,.70),(895,.72),(954,.72)]),cv(f,[(852,.22),(875,.30),(895,.23),(954,.23)]));key(cam,f,('rotation_quaternion',))
 else:
  # Camera follows at low height, then settles exactly to frozen SHIELD B00 at f990.
  v=smooth((f-976)/14);loc=V((0,root.location.y-cv(f,[(955,6.0),(970,5.6),(982,4.8),(989,4.45)]),.38))
  cam.location=loc.lerp(cam990.translation,v)
  q0=(tp('head')+V((0,0,-.5))-cam.location).to_track_quat('-Z','Y')
  cam.rotation_quaternion=q0.slerp(cam990.to_quaternion(),v);cam.data.lens=lens990
  if f==989:cam.location=cam990.translation;cam.rotation_quaternion=cam990.to_quaternion()
  key(cam,f,('location','rotation_quaternion'))
 # actual contact measurement (all samples; no source frames in scene)
 if hv:
  pv=verts(hw);tip=pv[tipidx];sv,st=geom(steel);gap=st.find_nearest(tip)[3];hit=min(contacts,key=lambda x:abs(f-x))
  lo.location=tip;ld.energy=500*pulse(f,hit,.65) if abs(f-hit)<=2 else 0
 else:gap=None;ld.energy=0
 key(lo,f,('location',));ld.keyframe_insert('energy',frame=f)
 rows.append({'f':f,'shot':shotnames[i],'hero_visible':hv,'hero_root':list(hero.location),'titan_root':list(root.location),'titan_sword':list(sw.matrix_world.translation),'contact_gap_m':gap,'titan_feet':feet,'hero_feet':{k:{'stance':fs[k][2],'gap':sole(hm,ids[k])[0],'xy':list(sole(hm,ids[k])[1].xy)} for k in 'LR'} if hv else {}})
 if f%10==0 or f in contacts or f==989:print('BAKE',f,rows[-1]['contact_gap_m'],rows[-1]['titan_root'],flush=True)
# Source FX timing proxy: color grade and full-screen only where source cue measured, not new cuts.
# build compositor with native render image only.
s.use_nodes=True;nt=s.node_tree;nt.nodes.clear();n=nt.nodes;lk=nt.links
rl=n.new('CompositorNodeRLayers');h=n.new('CompositorNodeHueSat');lk.new(rl.outputs['Image'],h.inputs['Image']);mx=n.new('CompositorNodeMixRGB');mx.blend_type='ADD';lk.new(h.outputs['Image'],mx.inputs[1]);out=n.new('CompositorNodeComposite');lk.new(mx.outputs[0],out.inputs['Image'])
for f in range(730,991):
 blue=max(.44*pulse(f,743,1.1),.75*pulse(f,766.5,1.3),1.1*pulse(f,777.5,.9),.30*pulse(f,779.5,1),.80*pulse(f,853,1.2))
 pink=max(.72*pulse(f,834,1.1),.9*pulse(f,843,1.0))
 mx.inputs[0].default_value=max(blue,pink);mx.inputs[2].default_value=(.23,.06,.40,1) if pink>blue else (.04,.28,.65,1)
 for k in [0,2]:mx.inputs[k].keyframe_insert('default_value',frame=f)
 h.inputs['Saturation'].default_value=.78 if blue>0.2 else 1.;h.inputs['Saturation'].keyframe_insert('default_value',frame=f)
# Keep all baked authored local interpolation linear. Preserve linked data.
for ac in bpy.data.actions:
 if ac.library:continue
 for fc in ac.fcurves:
  for p in fc.keyframe_points:
   if 730<=p.co.x<=990:p.interpolation='CONSTANT' if 'hide_render' in fc.data_path else 'LINEAR'
# endpoint camera marker at 990 is witness only; original SHIELD keys still present and immutable.
(W/'witness/bake.json').write_text(json.dumps({'rows':rows,'hero_sole_ids':ids,'titan_sole_ids':tids,'tip_index':tipidx,'socket':list(socket),'contact_point_local':list(cp),'contacts':contacts,'shot_cuts':cuts,'sword_scale':sws,'titan_scale':list(root_scale),'titan_bronze_materials':list(mats)},indent=2))
s.frame_set(730);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(W/'render/f_')
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG2-blocking.blend'))
for f in [735,766,787,807,899,983]:
 at(f);s.render.filepath=str(W/'canary'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
print('CANARIES DONE',flush=True)

