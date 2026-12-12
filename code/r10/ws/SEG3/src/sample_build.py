"""SEG3 continuous native blocking. R4 input read-only; absolute 4K frame IDs.
Assets: official PMX collections, existing direct TITAN linked overrides. No reference images."""
import bpy,math,json,sys,random
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M,Euler
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];BASE=O.parent
A=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer'
s=bpy.context.scene;Z=V((0,0,1));X=V((1,0,0));Y=V((0,1,0));rng=random.Random(913)
cuts=[1384,1433,1457,1584,1596,1617,1883]
s.frame_start=1384;s.frame_end=1882;s.render.fps=30;s.render.fps_base=1
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.threads_mode='FIXED';s.render.threads=4;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
def up():bpy.context.view_layer.update()
def key(o,f,props=('location','rotation_quaternion','scale')):
 for p in props:o.keyframe_insert(p,frame=f)
def clamp(x,a=0,b=1):return max(a,min(b,x))
def smooth(t):t=clamp(t);return t*t*(3-2*t)
def curve(f,keys,sm=True):
 if f<=keys[0][0]:return V(keys[0][1]) if isinstance(keys[0][1],(tuple,list)) else keys[0][1]
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if f<=b:
   u=(f-a)/(b-a);u=smooth(u) if sm else u
   return V(x).lerp(V(y),u) if isinstance(x,(tuple,list,V)) else x+(y-x)*u
 return V(keys[-1][1]) if isinstance(keys[-1][1],(tuple,list)) else keys[-1][1]
def quatcurve(f,ks):
 if f<=ks[0][0]:return ks[0][1].copy()
 for (a,x),(b,y) in zip(ks,ks[1:]):
  if f<=b:return x.slerp(y,smooth((f-a)/(b-a)))
 return ks[-1][1].copy()
def empty(n):
 o=bpy.data.objects.new(n,None);s.collection.objects.link(o);o.rotation_mode='QUATERNION';o.empty_display_size=.05;return o
def wp(r,p):return r.matrix_world@p.head
def setpoint(r,p,pt):
 m=p.matrix.copy();m.translation=r.matrix_world.inverted()@V(pt);p.matrix=m;up()
def direction(r,p,ch,d):
 old=ch.head-p.head;d=r.matrix_world.to_3x3().inverted()@V(d)
 if old.length<1e-6 or d.length<1e-6:return
 q=old.normalized().rotation_difference(d.normalized());m=p.matrix.copy()
 p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@m;up()
def arm(r,a,b,h,goal,pole):
 p=wp(r,a);k=wp(r,b);w=wp(r,h);L1=(k-p).length;L2=(w-k).length
 vec=V(goal)-p
 if vec.length<.001:vec=V((0,-.001,0))
 ax=vec.normalized();d=clamp(vec.length,abs(L1-L2)+.006,L1+L2-.006)
 v=V(pole)-p;v-=ax*v.dot(ax)
 if v.length<.001:v=ax.cross(Z)
 if v.length<.001:v=ax.cross(X)
 v.normalize();x=(L1*L1-L2*L2+d*d)/(2*d);el=p+ax*x+v*math.sqrt(max(0,L1*L1-x*x))
 direction(r,a,b,el-p);direction(r,b,h,p+ax*d-wp(r,b))
 return (wp(r,h)-V(goal)).length
def orient_wrist(r,h,q):
 W=M.Translation(wp(r,h))@q.to_matrix().to_4x4()@M.Scale(r.matrix_world.to_scale().x,4)
 h.matrix=r.matrix_world.inverted()@W;up()
def localrot(p,axis,degs):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=Q(V(axis),math.radians(degs))
def relrot(p,axis,degs):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=p.rotation_quaternion@Q(p.bone.matrix_local.to_quaternion().inverted()@V(axis),math.radians(degs))
def basis_for_dir(d,axis='-X',normal=(0,-1,0)):
 d=V(d).normalized();n=V(normal);n-=d*n.dot(d)
 if n.length<.01:n=Z-d*Z.dot(d)
 if n.length<.01:n=X-d*X.dot(d)
 n.normalize()
 if axis=='-X':x=-d;y=n;z=x.cross(y).normalized();y=z.cross(x).normalized()
 elif axis=='-Z':z=-d;y=n;x=y.cross(z).normalized();y=z.cross(x).normalized()
 else:y=d;x=n;z=x.cross(y).normalized();x=y.cross(z).normalized()
 return M((x,y,z)).transposed().to_quaternion()
def yawq(d):
 d=V(d);return Q(Z,math.atan2(d.x,-d.y))
def tree(objs,filtermat=None):
 if not isinstance(objs,(list,tuple)):objs=[objs]
 vs=[];ts=[];dg=bpy.context.evaluated_depsgraph_get()
 for o in objs:
  e=o.evaluated_get(dg);me=e.data;me.calc_loop_triangles();off=len(vs);vs.extend(e.matrix_world@p.co for p in me.vertices)
  ts.extend(tuple(off+i for i in t.vertices) for t in me.loop_triangles if filtermat is None or me.polygons[t.polygon_index].material_index==filtermat)
 return BVHTree.FromPolygons(vs,ts,all_triangles=True),vs
def vertices(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in e.data.vertices]
# SHIELD seam: capture exact pose/weapon before any new keys. Retain its original actions.
s.frame_set(1383);up()
tr=bpy.data.objects['TITAN_RIG'];T=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
D=bpy.data.objects['SB_DRACAENE'];DS=bpy.data.objects['SB_DRACAENE_PROP'];dm=bpy.data.objects['德蕾琪娜_mesh'];dsm=bpy.data.objects['武器_mesh']
tb=lambda n:next(p for p in tr.pose.bones if p.name==n or p.name.startswith(n+'_'))
T0=T.location.copy();TQ0=T.rotation_quaternion.copy();W0=sw.matrix_world.copy();P0=wp(tr,tb('pelvis'));head0=wp(tr,tb('head'))
seam={'frame':1383,'root':list(T0),'root_q':list(TQ0),'sword_center':list(W0.translation),'sword_q':list(W0.to_quaternion()),'hero_root':list(D.location),'shield_root':list(DS.location)}
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
Tweapon=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render]
Tblade=[o for o in Tweapon if 'Sable' in o.name or 'Cobertor' in o.name]
tlocal=[]
for o in Tblade:
 tlocal.extend(W0.inverted()@o.matrix_world@v.co for v in o.data.vertices)
tscale=W0.to_scale().x
co=sw.constraints[0];inv=co.inverse_matrix.copy()
template=json.loads((BASE/'SHIELD/round4/grip_calibration.json').read_text());fac=2.3*1.40165/3.6
tg={k:V(x['wrist'])*fac for k,x in template.items()};tq={k:Q(x['wrist_q']) for k,x in template.items()};te={k:V(x['elbow_dir']) for k,x in template.items()}
# Keep all earlier animation in file; new keys only f1384 onward.
tb_names=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head']
for side in 'rl':tb_names += [n+'_'+side for n in ['clavicle','upperarm','lowerarm','hand','foot']]+['CTRL_Foot_IK.'+side.upper(),'CTRL_Knee_Pole.'+side.upper(),'CTRL_Armor.'+side.upper()]
tb_names+=['CTRL_Grip_L'];tbs=[tb(n) for n in tb_names];t0={p.name:p.matrix_basis.copy() for p in tbs}
old_root_foot={k:wp(tr,tb('foot_'+k))-T0 for k in 'rl'}
# Official rigs and props. Load only their named collections; prefix every imported object to avoid Chinese prop-name collisions.
def load_asset(role,asset,cn,rig=False):
 with bpy.data.libraries.load(str(A/asset/('rig.blend' if rig else 'prop.blend')),link=False) as (a,b):
  assert cn in a.collections; b.collections=[cn]
 c=b.collections[0];s.collection.children.link(c);up();objs=list(c.all_objects)
 root=next(o for o in objs if o.name.startswith('SB_') and o.parent is None)
 armature=next(o for o in objs if o.type=='ARMATURE')
 mesh=next(o for o in objs if o.type=='MESH' and o.parent==armature and '_mesh' in o.name)
 # PMX includes hundreds of detached rigid-body visualization/physics helpers. None
 # of the official render armature constraints targets them. Retain the real rig, mesh,
 # parents, and any explicit modifier/constraint/driver dependencies.
 keep={root,armature,mesh}
 def refs(o):
  q=[]
  if o.parent:q.append(o.parent)
  for c in o.constraints:
   for k in ('target','pole_target','space_object'):
    t=getattr(c,k,None)
    if isinstance(t,bpy.types.Object):q.append(t)
  if o.type=='ARMATURE':
   for pb in o.pose.bones:
    for c in pb.constraints:
     for k in ('target','pole_target','space_object'):
      t=getattr(c,k,None)
      if isinstance(t,bpy.types.Object):q.append(t)
  for m in o.modifiers:
   for k in ('object','target','mirror_object','offset_object'):
    t=getattr(m,k,None)
    if isinstance(t,bpy.types.Object):q.append(t)
  for d in [o,getattr(o,'data',None),getattr(getattr(o,'data',None),'shape_keys',None)]:
   ad=getattr(d,'animation_data',None)
   if ad:
    for fc in ad.drivers:
     for va in fc.driver.variables:
      for t in va.targets:
       if isinstance(t.id,bpy.types.Object):q.append(t.id)
  return q
 while True:
  k2=keep|{x for o in keep for x in refs(o)}
  if len(k2)==len(keep):break
  keep=k2
 drop=[o for o in objs if o not in keep]
 for o in drop:bpy.data.objects.remove(o,do_unlink=True)
 objs=list(c.all_objects)
 print('PMX_KEEP',role,len(objs),'removed',len(drop),flush=True)
 for o in objs:
  if o.type=='MESH' and o!=mesh:o.hide_render=True
  o.name='SEG3_'+role+'_'+o.name
 root.rotation_mode='QUATERNION'
 return root,armature,mesh
L,lr,lm=load_asset('L','lindverne','SUNBRINGER_LINDVERNE',True)
LP,lpr,lpm=load_asset('Lprop','lindverne','SUNBRINGER_LINDVERNE_PROP')
E,er,em=load_asset('E','eldreda','SUNBRINGER_ELDREDA',True)
EP,epr,epm=load_asset('Eprop','eldreda','SUNBRINGER_ELDREDA_PROP')
# Source official spear has a disconnected FX plane; leave actual weapon geometry intact, mute only native FX.
fxmat=epm.data.materials[1].copy();fxmat.name='SEG3 native planar FX muted';fxmat.use_nodes=True;nn=fxmat.node_tree.nodes;nn.clear();tt=nn.new('ShaderNodeBsdfTransparent');oo=nn.new('ShaderNodeOutputMaterial');fxmat.node_tree.links.new(tt.outputs[0],oo.inputs['Surface']);epm.data.materials[1]=fxmat
# Material script: copy ONLY the weapon material slots locally; preserve linked geometry and source textures.
# Apply approved sword_bronze.py to local material copies (linked originals cannot be written).
for o in Tweapon:
 for slot in o.material_slots:
  m=slot.material
  if m and m.library:
   n='SEG3_'+m.name
   c=bpy.data.materials.get(n)
   if c is None:c=m.copy();c.name=n
   slot.link='OBJECT';slot.material=c
bronze=(O.parent.parent/'src/sword_bronze.py').read_text()
# approved script logic, skip linked originals, select local copies using original material names.
bronze=bronze[bronze.index('TINT='):bronze.index('bpy.ops.wm.save_as_mainfile')]
bronze=bronze.replace('for m in bpy.data.materials:','for m in bpy.data.materials:\n    if m.library or not m.name.startswith("SEG3_"): continue\n    source_name=m.name.removeprefix("SEG3_")').replace('m.name.startswith(k)','source_name.startswith(k)').replace("m.name.startswith('Mango')","source_name.startswith('Mango')")
exec(bronze,{'bpy':bpy})
# Acyclic actual weapon grip driver -> weapon Child Of -> socket -> wrist Copy Transforms.
class Hero:
 def __init__(self,label,root,r,mesh,prop,pm,axis,scale,sockets,tip):
  self.label=label;self.root=root;self.r=r;self.mesh=mesh;self.prop=prop;self.pm=pm;self.axis=axis;self.scale=scale;self.sockets={k:V(v) for k,v in sockets.items()};self.tip=V(tip)
  self.driver=empty('SEG3 '+label+' weapon driver')
  self.prop.matrix_world=M.Identity(4);self.prop.rotation_mode='QUATERNION'
  c=prop.constraints.new('CHILD_OF');c.name='SEG3 rigid primary grip driver';c.target=self.driver;c.inverse_matrix=M.Identity(4)
  self.grips={};self.cons={};self.localw={}
  for side in ['左','右']:
   p=r.pose.bones[side+'手首'];direction=V((0,-1 if side=='左' else 1,.10)).normalized()
   q=(p.bone.matrix_local.to_quaternion()@Y).rotation_difference(direction)@p.bone.matrix_local.to_quaternion()
   # parent-level scale cancellation to keep actual wrist unit scale.
   loc=self.sockets[side]-direction*(p.bone.length*.35/scale)
   e=empty('SEG3 '+label+' socket '+side);e.parent=prop;e.matrix_parent_inverse=M.Identity(4)
   e.matrix_basis=M.Translation(loc)@q.to_matrix().to_4x4()@M.Scale(1/scale,4)
   k=p.constraints.new('COPY_TRANSFORMS');k.name='SEG3 native wrist follows actual prop socket';k.target=e;k.target_space='WORLD';k.owner_space='WORLD';k.mix_mode='REPLACE';k.influence=0
   self.grips[side]=e;self.cons[side]=k;self.localw[side]=loc
  bn=['上半身','上半身1','上半身2','首','頭','腰','下半身','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']
  self.bones=[r.pose.bones[n] for n in bn if n in r.pose.bones]
  for side in ['左','右']:
   for finger in ['人指','中指','薬指','小指','親指']:
    for k in '０１２３':
     p=r.pose.bones.get(side+finger+k)
     if p:self.bones.append(p)
  self.hair=[p for p in r.pose.bones if p.name.startswith(('Ctr_L_Hair','Ctr_R_Hair'))][:8]
  self.bones+=self.hair
  self.rest={p.name:p.matrix_basis.copy() for p in self.bones}
 def reset(self):
  for c in self.cons.values():c.influence=0
  for p in self.bones:p.rotation_mode='QUATERNION';p.matrix_basis=self.rest[p.name]
  up()
 def setup(self,pos,yaw,lean,roll,f,air=False,stance=None):
  self.reset();self.root.location=pos;self.root.rotation_quaternion=yaw@Q(Y,math.radians(roll));up()
  for nm,mul in [('上半身',.65),('上半身2',.35),('首',-.26)]:
   if nm in self.r.pose.bones:localrot(self.r.pose.bones[nm],X,lean*mul)
  for i,p in enumerate(self.hair):localrot(p,X,(3+8*math.sin(f*.19+i*.7))*(1.8 if air else .5))
  up()
  F=yaw@V((0,-1,0));R=yaw@X
  for side in ['左','右']:
   p=self.r.pose.bones[side+'足ＩＫ'];sg=1 if side=='左' else -1
   if air:
    local=V((sg*.14,.14 if side=='左' else .30,.36 if side=='左' else .22))
    t=self.root.matrix_world@local;toe=t+self.root.rotation_quaternion@V((0,-.11,-.12))
   elif stance and side in stance:t=V(stance[side]);toe=t+F*.13+V((0,0,-.12))
   else:
    z=.153 if self.label=='E' else .112
    t=V(pos)+R*(sg*.13)+F*(.17 if side=='左' else -.17);t.z=z;toe=t+F*.12+V((0,0,-z))
   setpoint(self.r,p,t)
   k=self.r.pose.bones.get(side+'つま先ＩＫ')
   if k:setpoint(self.r,k,toe)
  if not air:
   low=min(v.z for v in vertices(self.mesh))
   if low<.004:self.root.location.z+=.004-low;up()
 def hold(self,center,q,two=True,exact=False):
  # center is world position of primary right socket, not prop origin.
  self.driver.location=V(center)-q@(self.sockets['右']*self.scale)
  self.driver.rotation_quaternion=q;self.driver.scale=(self.scale,)*3;up()
  F=self.root.rotation_quaternion@V((0,-1,0));R=self.root.rotation_quaternion@X
  # For free motion move complete prop towards shoulder midpoint if reach impossible; for contact move body only via caller.
  if not exact:
   for i in range(5):
    ds=[]
    for side in ['右','左'] if two else ['右']:
     a=self.r.pose.bones[side+'腕'];b=self.r.pose.bones[side+'ひじ'];h=self.r.pose.bones[side+'手首']
     goal=self.grips[side].matrix_world.translation;d=goal-wp(self.r,a)
     L=(wp(self.r,b)-wp(self.r,a)).length+(wp(self.r,h)-wp(self.r,b)).length-.025
     if d.length>L:ds.append(d.normalized()*(d.length-L))
    if not ds:break
    self.driver.location-=sum(ds,V())/len(ds)*.95;up()
  result={}
  for side in ['右','左']:
   a=self.r.pose.bones[side+'腕'];b=self.r.pose.bones[side+'ひじ'];h=self.r.pose.bones[side+'手首'];sg=1 if side=='左' else -1
   if side=='右' or two:
    e=self.grips[side];goal=e.matrix_world.translation;pole=wp(self.r,a)+R*(sg*.16)-F*.14-Z*.20
    result[side]=arm(self.r,a,b,h,goal,pole);orient_wrist(self.r,h,e.matrix_world.to_quaternion());self.cons[side].influence=1
   else:
    goal=wp(self.r,a)+R*(sg*.19)+F*.09-Z*.30;arm(self.r,a,b,h,goal,wp(self.r,a)+R*(sg*.26)-Z*.12)
   for finger in ['人指','中指','薬指','小指']:
    for k,d in zip('１２３',(40,65,30)):
     p=self.r.pose.bones.get(side+finger+k)
     if p:localrot(p,X,(-1 if side=='左' else 1)*d*(1 if side=='右' or two else .38))
  up();return result
 def face(self,f,openv,anger=.4):
  for n,val in [('あ',openv),('怒り目',anger),('怒り',anger*.5),('まばたき',max(0,1-abs(f-1541)/2) if self.label=='E' else 0)]:
   k=self.mesh.data.shape_keys.key_blocks.get(n)
   if k:k.value=val;k.keyframe_insert('value',frame=f)
 def bake(self,f):
  key(self.root,f);key(self.driver,f)
  for p in self.bones:key(p,f,('location','rotation_quaternion','scale'))
  for c in self.cons.values():c.keyframe_insert('influence',frame=f)
lverts=vertices(lpm);ltip=min(lverts,key=lambda p:p.x).copy()
Lh=Hero('L',L,lr,lm,LP,lpm,'-X',1.12,{'右':(.025,0,0),'左':(.125,0,0)},ltip)
Eh=Hero('E',E,er,em,EP,epm,'-Z',.88,{'右':(.824,0,1.60),'左':(.824,0,1.385)},(.8239856,-.0000124,.0000025))
# In this stage, keep neutral backdrop and R4 simple ground; extend flat plane for high camera only.
ground=bpy.data.objects['ground'];ground.scale.x=ground.scale.y=100
# Actual blade model for giant magic spear: use solid official prop geometry only.
# World-unit giant magic shaft, cyan outer facets and white core; no reference textures.
def emat(n,col,e):
 m=bpy.data.materials.new(n);m.use_nodes=True;nd=m.node_tree.nodes;nd.clear();p=nd.new('ShaderNodeEmission');p.inputs[0].default_value=(*col,1);p.inputs[1].default_value=e;out=nd.new('ShaderNodeOutputMaterial');m.node_tree.links.new(p.outputs[0],out.inputs[0]);return m
cyan=emat('SEG3 magic cyan edge',(.10,.75,1),3.8);white=emat('SEG3 white-blue solid core',(.65,.94,1),6);blue=emat('SEG3 deep blue edge',(.03,.19,1),3.0)
# mesh is a derived solid from real PMX, no armature needed because giant spell is separate emitted object.
pverts=[v.co.copy()-V((.824,0,1.3682)) for v in epm.data.vertices]
faces=[tuple(p.vertices) for p in epm.data.polygons if p.material_index==0]
m=bpy.data.meshes.new('SEG3 derived native spear spell');m.from_pydata(pverts,[],faces);m.update()
magic=bpy.data.objects.new('SEG3 giant star spear',m);s.collection.objects.link(magic);magic.rotation_mode='QUATERNION'
for x in [white,cyan,blue]:m.materials.append(x)
for p in m.polygons:
 z=sum(m.vertices[i].co.z for i in p.vertices)/len(p.vertices);x=sum(abs(m.vertices[i].co.x) for i in p.vertices)/len(p.vertices)
 p.material_index=0 if abs(z)>.65 else 1 if x<.06 else 2
def meshobj(n,vs,fs,ma):
 d=bpy.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();o=bpy.data.objects.new(n,d);s.collection.objects.link(o);d.materials.append(ma);o.rotation_mode='QUATERNION';return o
# translucent-looking luminous outer fins around the blade, connected to the shaft and shaped, not just a beam.
# native local Z from -1.368 tip to +1.10 shaft end; triangular facets around lower spear.
fins=meshobj('SEG3 star spear energy fins',[(0,0,-1.58),(-.31,0,-.40),(-.11,0,.05),(0,0,-.16),(.31,0,-.40),(.11,0,.05),(0,-.075,-.43),(0,.075,-.43)],[(0,1,6),(0,6,4),(0,4,7),(0,7,1),(1,2,3,6),(4,6,3,5),(1,7,3,2),(4,5,3,7)],cyan)
fins.parent=magic
# rings with actual 3D curves and moving streaks.
def ring(n,r,ma,th=.014):
 c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=th;c.bevel_resolution=2
 sp=c.splines.new('POLY');sp.points.add(63)
 for i,p in enumerate(sp.points):
  a=i*math.tau/64;p.co=(r*math.cos(a),r*math.sin(a),0,1)
 sp.use_cyclic_u=True;o=bpy.data.objects.new(n,c);s.collection.objects.link(o);c.materials.append(ma);o.rotation_mode='QUATERNION';return o
rings=[ring('SEG3 spear spell orbit '+str(i),.12+.035*i,cyan,.008) for i in range(5)]
for i,o in enumerate(rings):o.parent=magic;o.location=(0,0,.10+i*.20)
# ground/aerial shot transient action arcs, transparent and only visible during event windows.
shock=[ring('SEG3 spatial shock ring '+str(i),1,white,.008) for i in range(2)]
beams=[]
for i in range(4):
 o=meshobj('SEG3 slash beam '+str(i),[(-.015,-.015,-.5),(.015,-.015,-.5),(.015,.015,-.5),(-.015,.015,-.5),(-.015,-.015,.5),(.015,-.015,.5),(.015,.015,.5),(-.015,.015,.5)],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],white if i==0 else cyan);beams.append(o)
impact_data=bpy.data.lights.new('SEG3 actual impact point','POINT');impact_data.color=(.16,.55,1);impact_data.shadow_soft_size=.35;lo=bpy.data.objects.new('SEG3 actual impact point',impact_data);s.collection.objects.link(lo)
def visible(o,f,on):
 o.hide_render=not on;o.keyframe_insert('hide_render',frame=f)
def beam(o,a,b,scale,f,on):
 a,b=V(a),V(b);d=b-a;o.location=(a+b)/2;o.rotation_quaternion=d.to_track_quat('Z','Y');o.scale=(scale,scale,d.length);key(o,f);visible(o,f,on)
# Titan animation. Weapon is fixed to native hand via original Child Of; solve using actual sword grip template.
def set_sword(c,q):
 W=M.Translation(c)@q.to_matrix().to_4x4()@M.Scale(tscale,4);co.influence=0;up();A=tr.matrix_world@tb('hand_r').matrix
 sw.matrix_basis=inv.inverted()@A.inverted()@W;co.influence=1;up()
def tcap(side):
 c=tb('clavicle_'+side);u=tb('upperarm_'+side);p=tb('CTRL_Armor.'+side.upper())
 dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(u.matrix.to_3x3()@u.bone.matrix_local.to_3x3().inverted()).to_quaternion()
 q=dc.slerp(du,.46);p.matrix=M.Translation(u.head)@q.to_matrix().to_4x4()@M.Translation(-p.bone.head_local)@p.bone.matrix_local;up()
def tpose(pos,yaw,c,q,two,f,lean=8,initial=False):
 tr['TwoHandGrip']=0.;tr.update_tag();co.influence=0;up()
 for p in tbs:p.matrix_basis=t0[p.name].copy();p.rotation_mode='QUATERNION'
 T.location=pos;T.rotation_quaternion=yaw;up()
 # Keep existing hips and leg pose at seam, then adapt pelvis world height and plant feet.
 F=yaw@V((0,-1,0));R=yaw@X
 if not initial:
  hip=V(pos)+F*.16+Z*(1.44-.13*abs(lean)/30)
  setpoint(tr,tb('pelvis'),hip)
  relrot(tb('spine_02'),X,lean*.4);relrot(tb('spine_04'),X,lean*.22);up()
  for side in 'rl':
   sg=1 if side=='l' else -1
   foot=V(pos)+R*(sg*.35)+F*(.18 if side=='l' else -.20)+Z*.265
   setpoint(tr,tb('CTRL_Knee_Pole.'+side.upper()),foot+F*.88+Z*.7)
   setpoint(tr,tb('CTRL_Foot_IK.'+side.upper()),foot)
  # tilt head upward in final shot using whole neck/head.
  if f>=1838:
   relrot(tb('neck_01'),X,-15*smooth((f-1838)/14));relrot(tb('head'),X,-22*smooth((f-1838)/14));up()
  low=min(v.z for v in vertices(bpy.data.objects['TITAN.body']))
  if low<.003:
   for side in 'rl':
    p=tb('CTRL_Foot_IK.'+side.upper());setpoint(tr,p,wp(tr,p)+Z*(.003-low))
 # use natural source wrist/forearm alignment; move free blade only if shoulder reach limit.
 for it in range(5):
  ds=[]
  for side in ('rl' if two else 'r'):
   a,k,h=[tb(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
   dest=c+q@tg[side];v=dest-wp(tr,a);L=(wp(tr,k)-wp(tr,a)).length+(wp(tr,h)-wp(tr,k)).length-.03
   if v.length>L:ds.append(v.normalized()*(v.length-L))
  if not ds:break
  c-=sum(ds,V())/len(ds)*.9
 errs={}
 for side in 'rl':
  a,k,h=[tb(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
  if side=='r' or two:
   goal=c+q@tg[side];ori=q@tq[side];pole=goal+q@te[side]*(wp(tr,h)-wp(tr,k)).length
   errs[side]=arm(tr,a,k,h,goal,pole);orient_wrist(tr,h,ori)
  else:
   sg=1 if side=='l' else -1;goal=wp(tr,a)+R*(sg*.33)+F*.16-Z*.63
   arm(tr,a,k,h,goal,wp(tr,a)+R*(sg*.40)-F*.10-Z*.33)
  tcap(side)
 if two:
  g=c+q@tg['l'];ori=q@tq['l'];tb('CTRL_Grip_L').matrix=tr.matrix_world.inverted()@M.Translation(g)@ori.to_matrix().to_4x4()@M.Scale(tr.matrix_world.to_scale().x,4);up();tr['TwoHandGrip']=1.;tr.update_tag();up()
 set_sword(c,q)
 return c,errs
# Pose design: Titan stands at seam, recoils/turns, trades blows, looks upward after Eldreda's cast.
TP=[(1384,tuple(T0)),(1390,tuple(T0)),(1396,(.80,1.82,0)),(1403,(.84,1.82,0)),(1410,(.75,1.88,0)),(1416,(1.16,2.02,0)),(1432,(1.42,1.84,0)),(1433,(1.42,1.84,0)),(1456,(1.42,1.84,0)),(1457,(4.2,1.85,0)),(1464,(1.7,1.68,0)),(1468,(1.87,1.8,0)),(1478,(2.08,1.82,0)),(1484,(2.38,2.0,0)),(1492,(2.46,2.0,0)),(1882,(2.46,2.0,0))]
LY=[(1384,(-6.0,.6,0)),(1390,(-3.0,.6,0)),(1393,(-.85,.68,0)),(1399,(2.40,.75,0)),(1403,(2.0,.65,0)),(1407,(1.80,.0,.20)),(1412,(.10,-1.6,1.5)),(1417,(-.70,-3.5,2.0)),(1421,(-1.25,-3.65,.62)),(1424,(-1.25,-3.7,.0)),(1432,(-1.20,-3.68,.0)),(1433,(-.9,.2,.0)),(1456,(-1.1,.3,0)),(1457,(-4.8,1.0,0)),(1464,(-.05,.96,0)),(1468,(.35,.95,0)),(1474,(.45,.90,0)),(1478,(.58,.82,0)),(1483,(.70,.76,0)),(1488,(.20,.32,.0)),(1494,(-3.4,-.25,0)),(1506,(-5.0,-1.0,0)),(1882,(-5.0,-1.0,0))]
# Eldreda flight, source 1517 entry. Stage heights scaled for blocking; camera tracks physically.
EY=[(1384,(-13,9,0)),(1510,(-13,9,0)),(1517,(-9,4,8.0)),(1523,(-2,1.8,5.9)),(1529,(-.6,.3,5.4)),(1544,(-.6,.3,5.38)),(1570,(-.6,.3,5.5)),(1574,(-1.0,.7,6.0)),(1578,(-5,3,11.0)),(1583,(-8,5,17.0)),(1595,(-11,7,22)),(1617,(-12,10,25)),(1882,(-12,10,25))]
# explicit attack beat angles; relative to facing forward and body up.
Tangles=[(1384,0),(1389,35),(1393,-12),(1398,65),(1404,-45),(1407,25),(1415,-65),(1423,25),(1432,68),(1433,65),(1445,40),(1451,85),(1456,-20),(1457,30),(1464,-36),(1468,28),(1475,-30),(1479,38),(1483,-43),(1492,18),(1837,18),(1845,-18),(1852,-8),(1882,-8)]
Langles=[(1384,-35),(1391,-10),(1393,-5),(1398,55),(1404,-15),(1407,15),(1412,-45),(1419,68),(1424,73),(1432,55),(1433,70),(1437,90),(1440,30),(1443,-40),(1456,25),(1457,15),(1464,12),(1468,-55),(1475,50),(1479,-28),(1483,15),(1494,-15),(1882,-15)]
# Actual contact frames: flash first/second, blade crossing f1464; freeze the closest physical sword surface point.
hits=[1393,1407,1464,1478,1482]
cams=[]
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 data=bpy.data.cameras.new('SEG3 C%d'%i);data.sensor_fit='HORIZONTAL';data.sensor_width=36;data.clip_start=.025;data.clip_end=350
 c=bpy.data.objects.new(data.name,data);s.collection.objects.link(c);c.rotation_mode='QUATERNION';cams.append(c);mark=s.timeline_markers.new('SEG3_C%d'%i,frame=a);mark.camera=c
# C5 giant spell rigid trajectory in air, camera follows along its body then dives to Titan.
# Local -Z points forward/down. Length about 24m, not scaled live human weapon.
magicpos=[(1575,(-5,3,12)),(1584,(-10,7,22)),(1617,(-66,58,76)),(1643,(-17,14,23)),(1647,(-9,11,21)),(1689,(0,20,19)),(1732,(9,26,14)),(1762,(16,25,10)),(1782,(24,24,-1)),(1882,(24,24,-1))]
magicdir=[(1575,(1,1,-.3)),(1647,(1,.24,-.13)),(1698,(1,.22,-.12)),(1732,(.96,.28,-.35)),(1762,(.55,.08,-.82)),(1782,(.35,.0,-.94)),(1882,(.35,0,-.94))]
receipt={}
for f in [1384,1428,1437,1464,1536,1698,1878]:
 s.frame_set(f);up();i=next(k for k in range(6) if cuts[k]<=f<cuts[k+1])
 pos=curve(f,TP);lp=curve(f,LY);ep=curve(f,EY)
 toward=lp-pos;toward.z=0
 if f>=1488:toward=V((-.20,-1,0))
 if i==1:toward=V((-1,-.6,0))
 tqroot=yawq(toward)
 if f<=1390:tqroot=TQ0.slerp(tqroot,smooth((f-1383)/7))
 F=tqroot@V((0,-1,0));R=tqroot@X
 th=math.radians(curve(f,Tangles));axis=(R*math.cos(th)+Z*math.sin(th)).normalized()
 # Sword axis local +Y; thin X faces forward, which keeps long blades out of body plane.
 q=basis_for_dir(axis,'Y',F)
 c=pos+F*.96+Z*curve(f,[(1384,2.09),(1393,1.83),(1404,2.25),(1407,2.03),(1415,2.15),(1432,2.70),(1433,2.65),(1450,3.06),(1456,2.25),(1464,2.10),(1468,2.22),(1478,2.05),(1483,2.25),(1492,1.9),(1837,1.9),(1846,2.30),(1882,2.30)])
 # preserve exact seam world transform for first frame; smooth guard reaction into new target.
 if f<=1389:
  t=smooth((f-1383)/6);c=W0.translation.lerp(c,t);q=W0.to_quaternion().slerp(q,t)
 two=(1390<=f<=1432 or 1446<=f<=1488 or f>=1841)
 c,terr=tpose(pos,tqroot,c.copy(),q,two,f,lean=18 if any(abs(f-x)<=2 for x in hits) else 7,initial=f==1384)
 # Local body/weapon overlap search for Titan, exact same root/feet. Try natural grip roll before weapon perturbation.
 # For C1/C2 all body motion remains native even when out of view.
 if f>=1385:
  tbvh,_=tree(Tbody);wb,_=tree(Tblade)
  if tbvh.overlap(wb):
   # Rotate elbow and hand around weapon shaft; no geometry modification.
   pbs=[tb(n+'_'+k) for k in 'rl' for n in ['upperarm','lowerarm','hand']]+[tb('CTRL_Armor.R'),tb('CTRL_Armor.L'),tb('CTRL_Grip_L')]
   snap={p.name:p.matrix_basis.copy() for p in pbs};W=sw.matrix_world.copy()
   best=None
   for roll in [0,-30,30,-60,60,-90,90,120,-120,180]:
    tr['TwoHandGrip']=0.;tr.update_tag();up()
    for p in pbs:p.matrix_basis=snap[p.name]
    up()
    es={};rot=Q(Y,math.radians(roll))
    for side in ('rl' if two else 'r'):
     a,k,h=[tb(n+'_'+side) for n in ['upperarm','lowerarm','hand']]
     g=c+q@(rot@tg[side]);ori=q@rot@tq[side];pole=g+q@rot@te[side]*(wp(tr,h)-wp(tr,k)).length
     es[side]=arm(tr,a,k,h,g,pole);orient_wrist(tr,h,ori);tcap(side)
    if two:
     g=c+q@(rot@tg['l']);ori=q@rot@tq['l'];tb('CTRL_Grip_L').matrix=tr.matrix_world.inverted()@M.Translation(g)@ori.to_matrix().to_4x4()@M.Scale(tr.matrix_world.to_scale().x,4);up();tr['TwoHandGrip']=1.;tr.update_tag();up()
    set_sword(c,q);bt,_=tree(Tbody);wt,_=tree(Tblade);ov=len(bt.overlap(wt));err=max(es.values())
    sc=ov*10+100000*(err>.035)+abs(roll)*.03
    if best is None or sc<best[0]:best=(sc,roll,{p.name:p.matrix_basis.copy() for p in pbs},es)
    if ov==0 and err<.025:break
   tr['TwoHandGrip']=0.;tr.update_tag();up()
   for p in pbs:p.matrix_basis=best[2][p.name]
   tr['TwoHandGrip']=1. if two else 0.;tr.update_tag();up();set_sword(c,q);terr=best[3]
 # Character L holds black/pink greatsword. Face T until final foreground turn.
 ld=(pos-lp);ld.z=0
 if 1412<=f<=1432:ld=curve(f,[(1412,(0,-1,0)),(1423,(.9,.30,0)),(1432,(.9,.30,0))])
 if ld.length<.01:ld=V((1,0,0))
 lyaw=yawq(ld);lf=lyaw@V((0,-1,0));lright=lyaw@X
 lth=math.radians(curve(f,Langles));ldir=(lf*math.cos(lth)+Z*math.sin(lth)).normalized()
 # Weapon in front of body, or raised beside head during source foreground ready pose.
 lq=basis_for_dir(ldir,'-X',lright)
 lcenter=lp+lf*.28+Z*curve(f,[(1384,1.02),(1393,1.07),(1407,1.16),(1414,1.20),(1424,1.32),(1432,1.32),(1437,1.44),(1440,1.35),(1444,1.00),(1464,1.18),(1478,1.17),(1494,1.03),(1882,1.03)])
 # At collision use actual triangle surface of Titan weapon, place native L blade tip there.
 # Anchors have same action beat as source. Fit root to handle reach and preserve ground.
 actual_contact=None
 if f in hits:
  wb,wvs=tree(Tblade)
  wanted=V((pos.x-.40 if f in [1393,1464,1478] else pos.x+.35,pos.y-.94,1.65 if f in [1393,1407] else 1.9))
  cp=wb.find_nearest(wanted)[0]
  if cp is not None:
   approach=(cp-lp);approach.z=clamp(approach.z,-.10,.65)
   if approach.length<.02:approach=lf
   ldir=approach.normalized();lq=basis_for_dir(ldir,'-X',lright)
   # Tip on real surface; tiny outward offset prevents geometric overlap.
   grip=cp-lq@((Lh.tip-Lh.sockets['右'])*Lh.scale)-ldir*.007
   lp=grip-lf*.27-Z*1.13;lp.z=max(0,lp.z);lcenter=grip;actual_contact=cp
 l_air=lp.z>.12
 Lh.setup(lp,lyaw,24 if f<1422 else 7,curve(f,[(1384,0),(1393,-9),(1407,9),(1414,26),(1423,0),(1882,0)]),f,l_air)
 # when actor's feet require correcting root, re-anchor free handle to the actual shoulder center.
 if actual_contact is None:
  lcenter+=L.location-lp
 lerr=Lh.hold(lcenter,lq,two=not(1394<=f<=1403 or f>=1488),exact=actual_contact is not None)
 Lh.face(f,.15 if f<1433 else 0,.45);Lh.bake(f)
 # E: aerial pose and readable red-collar face, native spear in hand.
 edir=V((.75,-.65,.03)) if f<1575 else V((.75,.20,-.25))
 eyaw=yawq(edir);ef=eyaw@V((0,-1,0));eright=eyaw@X
 eth=math.radians(curve(f,[(1384,50),(1517,50),(1523,38),(1529,18),(1544,18),(1553,7),(1565,8),(1574,-8),(1583,-14),(1882,-14)]))
 ed=(ef*math.cos(eth)+Z*math.sin(eth)).normalized();eq=basis_for_dir(ed,'-Z',eright)
 Eh.setup(ep,eyaw,curve(f,[(1384,12),(1517,18),(1529,2),(1544,2),(1574,12),(1882,10)]),curve(f,[(1384,0),(1517,-12),(1529,0),(1574,20),(1583,32),(1882,10)]),f,ep.z>.2)
 eg=E.location+ef*.28+Z*curve(f,[(1384,1.18),(1523,1.34),(1529,1.25),(1544,1.25),(1558,1.34),(1574,1.42),(1882,1.2)])
 eerr=Eh.hold(eg,eq,True)
 Eh.face(f,.12+.34*abs(math.sin((f-1528)*.55)) if 1528<=f<=1569 else .02,.42);Eh.bake(f)
 # Titan native face controls, look toward approaching giant spear at end.
 tr['JawOpen']=curve(f,[(1384,.12),(1393,.38),(1407,.35),(1464,.34),(1494,.10),(1843,.52),(1868,.35),(1877,.03),(1882,.03)])
 tr['FaceBrow']=.72 if f<1851 else .91;tr['Smirk']=.05;tr['Blink']=0.;tr.update_tag()
 key(T,f);key(sw,f)
 for p in tbs:key(p,f)
 for p in ['TwoHandGrip','JawOpen','FaceBrow','Smirk','Blink']:tr.keyframe_insert('["'+p+'"]',frame=f)
 up()
 # 3D blue slash streak, local impact light and ground/aerial rings.
 onhit=any(0<=f-a<=4 for a in [1392,1406,1464])
 a1=1392 if f<1404 else 1406
 show_slash=(1392<=f<=1398 or 1406<=f<=1412)
 if show_slash:
  d=V((1,0,.03)) if f<1404 else V((1,0,-.45));mid=pos+V((0,-.7,1.35));amp=max(.08,1-(f-a1)/7)
  for j,bm in enumerate(beams):beam(bm,mid-d*(4.7+j*.3)+Z*j*.036,mid+d*(4.7+j*.3)+Z*j*.036,amp*(2.4 if j==0 else .65),f,True)
 elif 1575<=f<=1616:
  dt=f-1575;a=V((-1,.8,5.7))+V((-.15,.05,.19))*dt;b=a+V((12,2,-7))
  for j,bm in enumerate(beams):beam(bm,a+Z*j*.03,b+Z*j*.03,.55 if j==0 else .20,f,True)
 else:
  for bm in beams:visible(bm,f,False)
 impact_data.energy=2000 if show_slash else (350 if onhit else 0)
 lo.location=actual_contact if actual_contact is not None else pos+F*.9+Z*1.6;lo.keyframe_insert('location',frame=f);impact_data.keyframe_insert('energy',frame=f)
 for j,o in enumerate(shock):
  event=1575+10*j
  active=event<=f<=1616
  o.location=V((-3+j*1.5,2+j*1.5,8.5+j*2));o.rotation_quaternion=Q(X,math.radians(68));rad=1.2+(f-event)*.16 if active else .01;o.scale=(rad,)*3;key(o,f);visible(o,f,active)
 mp=curve(f,magicpos);md=curve(f,magicdir).normalized();mq=basis_for_dir(md,'-Z',(0,-1,0))
 magic.location=mp;magic.rotation_quaternion=mq;magic.scale=(10,10,10);key(magic,f);vis=1617<=f<=1782;visible(magic,f,vis);visible(fins,f,vis)
 for j,o in enumerate(rings):visible(o,f,vis);o.rotation_quaternion=Q(Z,.10*f+j*.35);key(o,f)
 # Camera blocking. Each genuine cut gets its own camera; complex continuous C2/C5 trajectories are baked.
 ccam=cams[i]
 if i==0:
  loc=curve(f,[(1384,(.2,-7.4,1.18)),(1392,(.36,-6.9,1.15)),(1405,(.64,-6.8,1.13)),(1417,(.34,-6.55,1.24)),(1423,(.05,-5.65,1.12)),(1432,(.05,-5.65,1.12))],False)
  look=curve(f,[(1384,(.2,.55,1.15)),(1406,(.40,.70,1.30)),(1417,(.05,.30,1.32)),(1423,(-.42,-1.8,1.12)),(1432,(-.35,-1.7,1.12))])
  lens=curve(f,[(1384,32),(1417,32),(1423,31),(1432,31)]);roll=-7
 elif i==1:
  # Low sky insert, watch actual held swords swing past near lens. Camera not switched inside shot.
  loc=V((-.18,.25,1.14))
  look=curve(f,[(1433,(-.30,.35,5)),(1437,(-.30,.35,5)),(1441,(.02,.35,5)),(1450,(.65,1.0,5)),(1453,(.85,1.0,5)),(1456,(.95,1.0,5))])
  lens=40;roll=-8
 elif i==2:
  # Empty ground -> incoming blades -> wide clash -> empty horizon -> airborne Eldreda approach -> face -> hand/shaft -> pullout.
  if f<=1516:
   loc=curve(f,[(1457,(.3,-7.4,1.1)),(1461,(.3,-6.2,1.1)),(1464,(.45,-2.8,1.10)),(1466,(.6,-8.6,1.4)),(1470,(.2,-15.0,2.0)),(1484,(.2,-15,2.0)),(1491,(.2,-15,2.0)),(1516,(.2,-15,2.0))])
   look=curve(f,[(1457,(.4,.6,1.15)),(1464,(.75,1.10,1.7)),(1470,(0,1.4,2.3)),(1484,(0,1.4,2.3)),(1494,(-.9,4,4.6)),(1516,(-.9,4,4.6))])
   lens=curve(f,[(1457,29),(1464,35),(1470,30),(1484,30),(1516,30)]);roll=curve(f,[(1457,0),(1464,-6),(1471,0),(1516,0)])
  else:
   head=wp(er,er.pose.bones['頭']);eface=E.rotation_quaternion@V((0,-1,0))
   # front low-angle orbit; near head close by 1529, hold while speaking; pan down to actual hand.
   h=curve(f,[(1517,16),(1523,3.1),(1529,.82),(1544,.82),(1548,.64),(1553,.52),(1569,.64),(1574,4.1),(1583,16)])
   az=math.radians(curve(f,[(1517,-10),(1523,-16),(1529,3),(1544,3),(1549,65),(1558,92),(1569,92),(1574,27),(1583,-8)]))
   df=Q(Z,az)@eface
   hand=wp(er,er.pose.bones['右手首']);w=smooth((f-1544)/10)*(1-smooth((f-1569)/6))
   look=head.lerp(hand,w);look.z+=curve(f,[(1517,-.3),(1523,-.30),(1529,.07),(1544,.07),(1553,0),(1569,0),(1574,-.28),(1583,-.32)])
   loc=look+df*h+Z*curve(f,[(1517,-1.1),(1523,-.65),(1529,-.05),(1544,-.05),(1555,-.10),(1574,-.70),(1583,-2.1)])
   lens=curve(f,[(1517,28),(1523,32),(1529,54),(1544,54),(1558,38),(1569,38),(1574,30),(1583,28)])
   roll=curve(f,[(1517,-7),(1529,0),(1544,0),(1558,-7),(1569,-7),(1574,8),(1583,7)])
 elif i==3:
  loc=curve(f,[(1584,(-1,0,35)),(1595,(-.9,.2,35))]);look=curve(f,[(1584,(-1.0,2,.0)),(1595,(-.9,2,.0))]);lens=35;roll=-18
 elif i==4:
  loc=V((0,-12,.65));look=curve(f,[(1596,(-4,6,12)),(1616,(-3.8,6,12.4))],False);lens=28;roll=0
 else:
  # Single continuous long shot: far spell -> axial tracking -> dive -> eye closeup.
  # Sample the physically modeled spear coordinates, with moving camera along its shaft.
  if f<=1644:
   loc=V((0,-6,1.0));look=curve(f,[(1617,(-4,4,12)),(1634,(-3.8,4,12)),(1644,(-3.6,4,12))],False);lens=32;roll=-8
  elif f<=1764:
   # Match broad luminous blade at f1647 then reveal shaft/guard as camera travels along -Z to +Z.
   z=curve(f,[(1645,-1.33),(1649,-1.00),(1689,-.68),(1698,-.18),(1725,.70),(1752,.35),(1764,-1.20)])
   p=magic.matrix_world@V((0,0,z))
   side=mq@Y;side=side.normalized()
   dist=curve(f,[(1645,17),(1649,8.2),(1689,7.8),(1698,7.6),(1725,6.7),(1752,5.7),(1764,16)])
   near=p+side*dist+Z*curve(f,[(1645,-3),(1689,-2),(1732,5),(1764,9)])
   prev=V((0,-6,1))
   if f<1650:loc=prev.lerp(near,smooth((f-1644)/6))
   else:loc=near
   look=p; lens=curve(f,[(1645,32),(1650,43),(1689,43),(1725,45),(1764,35)])
   roll=curve(f,[(1645,-12),(1650,-14),(1689,-6),(1725,4),(1764,10)])
  elif f<=1837:
   # Dive with the spear leaving the right side; continue into overhead terrain, then approach Titan.
   t=smooth((f-1764)/16)
   # transition from actual previous camera position to overhead descent, no hard cut.
   last=magic.matrix_world@V((0,0,-1.2))+mq@Y*16+Z*9
   dest=curve(f,[(1765,(11,17,36)),(1783,(8,12,31)),(1810,(4,6,25)),(1833,(2.8,3.9,13)),(1837,(2.8,3.7,10))])
   loc=last.lerp(dest,t) if f<1780 else dest
   look=curve(f,[(1765,(15,23,5)),(1783,(7,11,0)),(1810,(4,5,0)),(1833,(2.46,2.0,0)),(1837,(2.46,2,1.3))])
   lens=curve(f,[(1765,35),(1783,31),(1833,35),(1837,36)]);roll=curve(f,[(1765,10),(1790,-8),(1837,0)])
  else:
   # Camera from overhead full body to native face, tilt toward raised eyes; keep same C5 marker.
   head=wp(tr,tb('head'));face=tr.matrix_world@tb('head').matrix;forward=T.rotation_quaternion@V((0,-1,0))
   d=curve(f,[(1838,8.5),(1842,5.0),(1846,2.5),(1851,1.45),(1860,1.28),(1868,.96),(1874,.66),(1882,.36)])
   angle=curve(f,[(1838,80),(1846,48),(1851,22),(1868,9),(1882,4)])
   a=math.radians(angle);look=head+Z*curve(f,[(1838,-.75),(1846,.0),(1851,.14),(1868,.18),(1882,.23)])
   loc=look+forward*(d*math.cos(a))+Z*(d*math.sin(a))
   lens=curve(f,[(1838,36),(1846,42),(1851,48),(1868,52),(1882,58)]);roll=0
 ccam.location=loc;ccam.rotation_quaternion=(V(look)-ccam.location).to_track_quat('-Z','Y')@Q(Z,math.radians(roll));ccam.data.lens=lens
 key(ccam,f,('location','rotation_quaternion'));ccam.data.keyframe_insert('lens',frame=f)
 up()
 receipt[f]={'camera':ccam.name,'titan_root':list(T.location),'titan_sword':list(sw.matrix_world.translation),'Lroot':list(L.location),'Eroot':list(E.location),'Ltip':list(LP.matrix_world@Lh.tip),'Etip':list(EP.matrix_world@Eh.tip),'titan_wrist_err':terr,'L_wrist_err':lerr,'E_wrist_err':eerr,'contact':list(actual_contact) if actual_contact is not None else None}
 if f%30==0:print('BAKE',f,flush=True)
# Use existing compositor FOG_GLOW, no environment art. Exact markers, no fake cuts.
s.frame_set(1384);s.camera=cams[0];bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG3-sample-only.blend'))
(O/'sample_build_receipt.json').write_text(json.dumps({'seam':seam,'frames':receipt,'cuts':cuts,'contacts':hits,'roles':{'L':[L.name,lr.name,lm.name,LP.name,lpm.name],'E':[E.name,er.name,em.name,EP.name,epm.name]},'L_tip_local':list(Lh.tip),'E_tip_local':list(Eh.tip)},indent=1))
print('BUILD_DONE',len(receipt),flush=True)
