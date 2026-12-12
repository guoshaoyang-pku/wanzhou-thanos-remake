"""SEG4 native blocking from SHIELD R4 read-only assembly, plus official PMX assets.
Global 4K frame IDs. No reference image ever loaded into Blender."""
import bpy,math,json,sys,random
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M,Euler
from bpy_extras.object_utils import world_to_camera_view
W=Path(__file__).resolve().parents[1]
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6'
A=P/'assets/sunbringer'
S=bpy.context.scene;O=bpy.data.objects
shots=json.loads((W/'src/shots.json').read_text())
def U():bpy.context.view_layer.update()
def at(f):S.frame_set(int(f));U()
def qz(deg):return Q((0,0,1),math.radians(deg))
def qx(deg):return Q((1,0,0),math.radians(deg))
def qy(deg):return Q((0,1,0),math.radians(deg))
def clamp(t):return max(0.,min(1.,t))
def sm(t):t=clamp(t);return t*t*(3-2*t)
def mix(a,b,t):return V(a).lerp(V(b),t) if isinstance(a,(tuple,list,V)) else a+(b-a)*t
def track(f,ks,smooth=True):
 if f<=ks[0][0]:return ks[0][1]
 for (a,x),(b,y) in zip(ks,ks[1:]):
  if f<=b:
   t=(f-a)/(b-a);return mix(x,y,sm(t) if smooth else t)
 return ks[-1][1]
def pulse(f,center,width):return math.exp(-((f-center)/width)**2)
def key(o,f,props):
 for k in props:o.keyframe_insert(data_path=k,frame=f)
def clear(o):
 if o.animation_data:
  o.animation_data.action=None
  for n in list(o.animation_data.nla_tracks):o.animation_data.nla_tracks.remove(n)
def bone(ar,name):
 return next(p for p in ar.pose.bones if p.name==name or p.name.startswith(name+'_'))
def point(ar,p):return ar.matrix_world@p.head
def axisrot(ar,p,axis,deg):
 p.rotation_mode='QUATERNION'
 p.rotation_quaternion=Q(p.bone.matrix_local.to_3x3().inverted()@V(axis),math.radians(deg))
def setdir(ar,p,ch,d):
 d=ar.matrix_world.to_3x3().inverted()@V(d);a=(ch.head-p.head)
 if min(a.length,d.length)<1e-6:return
 q=a.normalized().rotation_difference(d.normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
def goal(ar,p,xyz):
 m=p.matrix.copy();m.translation=ar.matrix_world.inverted()@V(xyz);p.matrix=m
def arm(ar,u,l,h,target,pole):
 a=point(ar,u);v=V(target)-a
 if v.length<1e-4:return
 n=v.normalized();L1=(point(ar,l)-a).length;L2=(point(ar,h)-point(ar,l)).length
 D=max(abs(L1-L2)+.004,min(v.length,L1+L2-.004))
 p=V(pole)-a;p-=n*p.dot(n)
 if p.length<.001:p=n.cross(V((0,0,1)))
 if p.length<.001:p=n.cross(V((0,1,0)))
 x=(D*D+L1*L1-L2*L2)/(2*D);el=a+n*x+p.normalized()*math.sqrt(max(0,L1*L1-x*x))
 setdir(ar,u,l,el-a);setdir(ar,l,h,a+n*D-point(ar,l))
def orient_hand(ar,p,worldq):
 sz=ar.matrix_world.to_scale();p.matrix=ar.matrix_world.inverted()@M.Translation(point(ar,p))@worldq.to_matrix().to_4x4()@M.Diagonal((*sz,1))
def camera_aim(o,loc,target,roll=0):
 o.location=V(loc);o.rotation_mode='QUATERNION';o.rotation_quaternion=(V(target)-o.location).to_track_quat('-Z','Y')@Q((0,0,1),math.radians(roll))
def camkey(o,f,loc,target,lens,roll=0):
 camera_aim(o,loc,target,roll);o.data.lens=lens;key(o,f,['location','rotation_quaternion']);o.data.keyframe_insert('lens',frame=f)
def hide_actor(root,hidden):
 root.hide_render=hidden
 for o in root.children_recursive:
  if o.type=='MESH' and o.name in visible_names:o.hide_render=hidden
def viskey(root,f,hidden):
 hide_actor(root,hidden)
 for o in [root]+[x for x in root.children_recursive if x.type=='MESH' and x.name in visible_names]:
  o.keyframe_insert('hide_render',frame=f)
def child_bind(prop,ar,hand,K):
 for c in list(prop.constraints):prop.constraints.remove(c)
 c=prop.constraints.new('CHILD_OF');c.name='SEG4 native wrist grip';c.target=ar;c.subtarget=hand.name;c.inverse_matrix=M.Identity(4)
 prop.parent=None;prop.matrix_basis=K;U();return c
def prop_pose(prop,ar,hand,q,grip_local,scale,f):
 # At evaluated wrist, the same rigid grip socket is solved to the hand.
 palm=point(ar,hand)+(ar.matrix_world.to_quaternion()@V((0,-.035,0)))
 w=M.Translation(palm-q@(V(grip_local)*scale))@q.to_matrix().to_4x4()@M.Diagonal((scale,scale,scale,1))
 prop.matrix_basis=(ar.matrix_world@hand.matrix).inverted()@w
 prop.rotation_mode='QUATERNION';key(prop,f,['location','rotation_quaternion','scale']);U()
def meshmat(name,color,metal=0,rough=.5,em=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF')
 p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 p.inputs['Emission Color'].default_value=(*color,1);p.inputs['Emission Strength'].default_value=em
 m.diffuse_color=(*color,1);return m
def cube(name,loc,scale,mat):
 bpy.ops.mesh.primitive_cube_add(size=2,location=loc);o=bpy.context.object;o.name=name;o.scale=scale;o.data.materials.append(mat);return o
def ball(name,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=10);o=bpy.context.object;o.name=name;o.data.materials.append(mat)
 for p in o.data.polygons:p.use_smooth=True
 return o
def ring(name,mat,r=1.0,t=.024):
 bpy.ops.mesh.primitive_torus_add(major_segments=64,minor_segments=6,major_radius=r,minor_radius=t);o=bpy.context.object;o.name=name;o.data.materials.append(mat);o.rotation_mode='QUATERNION';return o
def ray(name,mat):
 bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=1,depth=2);o=bpy.context.object;o.name=name;o.data.materials.append(mat);o.rotation_mode='QUATERNION';return o
def lamp(name,kind,loc,col,e,size=1,target=(0,0,1)):
 d=bpy.data.lights.new(name,kind);d.color=col;d.energy=e
 if kind=='AREA':d.size=size
 if kind=='POINT':d.shadow_soft_size=size
 o=O.new(name,d);S.collection.objects.link(o);camera_aim(o,loc,target);return o
# Existing SHIELD scene has already been individually linked to R2 TITAN.
T=O['TITAN_ROOT'];ta=O['TITAN_RIG'];tw=O['TITAN_SWORD_GRIP'];D=O['SB_DRACAENE'];da=O['德蕾琪娜_arm'];dm=O['德蕾琪娜_mesh'];dp=O['SB_DRACAENE_PROP'];dw=O['武器_mesh']
assert T.override_library and ta.override_library and tw.override_library and ta.data.library
at(1154)
tbase={p.name:p.matrix_basis.copy() for p in ta.pose.bones};trot={p.name:p.rotation_mode for p in ta.pose.bones}
th=bone(ta,'hand_r');K=(ta.matrix_world@th.matrix).inverted()@tw.matrix_world
tws=tw.matrix_world.to_scale().copy();tscale=T.scale.copy();tprops=dict(ta.items())
tw_basis=tw.matrix_basis.copy()
# Preserve grip Child-Of relation of audited source, independent of later pose.
at(1175)
dpropW=dp.matrix_world.copy()
Dscale=D.scale.copy()
keep=set([T,tw,D,dp]+list(T.children_recursive)+list(tw.children_recursive)+list(D.children_recursive)+list(dp.children_recursive))
# Only in-memory deletion; source SHIELD file is never saved.
for o in list(S.objects):
 if o not in keep and not o.library:bpy.data.objects.remove(o,do_unlink=True)
for o in [T,ta,tw,D,da,dp]:clear(o)
for p in ta.pose.bones:
 if p.name in tbase:p.matrix_basis=tbase[p.name];p.rotation_mode=trot[p.name]
tw.matrix_basis=tw_basis
for ob in [D,dp]:
 ob.rotation_mode='QUATERNION'
for p in da.pose.bones:
 if p.name in ['上半身','上半身2','首','頭','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']:p.matrix_basis=M.Identity(4)
U()
# local object-level material overrides keep mesh and rig datablocks linked.
mats={}
for o in tw.children_recursive:
 if o.type!='MESH':continue
 for sl in o.material_slots:
  m=sl.material
  if not m:continue
  if m.name not in mats:
   nm=m.copy();nm.name=m.name+'_SEG4';mats[m.name]=nm
  sl.link='OBJECT';sl.material=mats[m.name]
print('TITAN material overrides',len(mats),flush=True)
def load_actor(slug,name):
 def load(filename,collection):
  with bpy.data.libraries.load(str(A/slug/filename),link=False) as (src,dst):
   assert collection in src.collections,(slug,src.collections)
   dst.collections=[collection]
  c=dst.collections[0];S.collection.children.link(c);return c
 c=load('rig.blend','SUNBRINGER_'+slug.upper());root=next(o for o in c.all_objects if o.name.startswith('SB_'+slug.upper()) and o.type=='EMPTY' and o.parent is None)
 ar=next(o for o in root.children_recursive if o.type=='ARMATURE')
 mesh=next(o for o in ar.children_recursive if o.type=='MESH' and o.name.startswith(name+'_mesh'))
 c2=load('prop.blend','SUNBRINGER_'+slug.upper()+'_PROP');pr=next(o for o in c2.all_objects if o.name.startswith('SB_'+slug.upper()+'_PROP') and o.type=='EMPTY' and o.parent is None)
 w=next(o for o in pr.children_recursive if o.type=='MESH' and '武器_mesh' in o.name)
 for o in list(c.all_objects)+list(c2.all_objects):
  if o.type=='MESH' and o not in [mesh,w]:o.hide_render=True
 for o in [root,ar,pr]:clear(o)
 root.rotation_mode=pr.rotation_mode='QUATERNION'
 return root,ar,mesh,pr,w
E,ea,em,ep,ew=load_actor('eldreda','艾尔妲');L,la,lm,lp,lw=load_actor('lindverne','林德薇恩')
H={'D':(D,da,dm,dp,dw),'E':(E,ea,em,ep,ew),'L':(L,la,lm,lp,lw)}
body=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
steel=[o for o in tw.children_recursive if o.type=='MESH' and ('Sable' in o.name or 'Cobertor' in o.name)]
visible_names={o.name for o in [*body,*[o for o in tw.children_recursive if o.type=='MESH'],dm,dw,em,ew,lm,lw]}
# All non-body MMD physics/helper meshes stay hidden.
for root,ar,m,p,w in H.values():
 for x in root.children_recursive+ p.children_recursive:
  if x.type=='MESH' and x not in (m,w):x.hide_render=True
 # no inherited sequence animation of body shape keys
 if m.data.shape_keys:clear(m.data.shape_keys)
for obj in [tw,dp,ep,lp]:obj.rotation_mode='QUATERNION'
# Remove inherited SHIELD grip-target reverse drivers before rebinding shield to wrist.
for pb in da.pose.bones:
 for con in list(pb.constraints):
  target=getattr(con,'target',None)
  if target is not None and (target==dp or target in dp.children_recursive or 'GRIP_TARGET' in target.name):
   print('REMOVE_REVERSE',pb.name,con.name,target.name,flush=True);pb.constraints.remove(con)
U()
# New real wrist constraints; prop K baked at each posed knot below.
for tag,(root,ar,m,p,w) in H.items():
 hand=ar.pose.bones['左手首' if tag=='D' else '右手首'];child_bind(p,ar,hand,M.Identity(4))
# Simple blocking ground and neutral backlight. No environment art.
world=bpy.data.worlds.new('SEG4 neutral backdrop');world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.15,.18,.22,1);world.node_tree.nodes.get('Background').inputs[1].default_value=.42;S.world=world
soil=meshmat('SEG4 ground',(.085,.076,.065),0,.94);stone=meshmat('SEG4 horizon blocking',(.07,.075,.08),0,.95)
cube('SEG4 ground',(0,0,-.12),(45,45,.12),soil)
# Few landmarks only, for measurable camera movement.
for i,(x,y,z) in enumerate([(-12,13,1.5),(-7,14,2),(-3,17,1.3),(3,16,2.7),(9,14,1.4),(15,20,3)]):
 ob=cube('SEG4 distant landmark '+str(i),(x,y,z/2),(2.5,.6,z/2),stone);ob.rotation_euler.y=.07*((i%3)-1)
sun=lamp('SEG4 neutral reverse','SUN',(-8,9,10),(1,.91,.76),2.8,1,(0,0,1))
lamp('SEG4 key','AREA',(-5,-6,7),(.86,.91,1),1050,8)
lamp('SEG4 rim','AREA',(5,4,6),(1,.85,.75),900,5)
vio=meshmat('SEG4 violet luminous geometry',(.52,.065,1),.05,.4,9)
blue=meshmat('SEG4 cyan luminous geometry',(.03,.45,1),.05,.3,10)
red=meshmat('SEG4 rose luminous geometry',(1,.04,.18),.05,.3,9)
white=meshmat('SEG4 white-gold luminous geometry',(1,.72,.24),.05,.3,10)
# Spatial VFX placeholders. No source textures. They are intentionally simple.
orb=ball('SEG4 violet contact core',vio);orb2=ball('SEG4 blue contact core',blue)
vr=[ring('SEG4 violet wave '+str(i),vio,1,.018) for i in range(4)]
br=[ring('SEG4 blue sword trail '+str(i),blue,1,.018) for i in range(3)]
rays=[ray('SEG4 effect ray '+str(i),vio if i<2 else blue) for i in range(4)]
sparks=[ray('SEG4 spark '+str(i),white) for i in range(10)]
PL=lamp('SEG4 violet point','POINT',(0,0,-20),(.63,.12,1),0,.7)
BL=lamp('SEG4 blue point','POINT',(0,0,-20),(.10,.5,1),0,.4)
def showfx(o,f,pos,scale,rot=None):
 o.location=V(pos);o.scale=V(scale);o.rotation_mode='QUATERNION';o.rotation_quaternion=rot or Q()
 key(o,f,['location','scale','rotation_quaternion'])
def shaft(o,f,a,b,r):
 a,b=V(a),V(b);d=b-a;showfx(o,f,(a+b)/2,(r,r,max(.0001,d.length/2)),d.to_track_quat('Z','Y') if d.length>.001 else Q())
def pfx(o,f,power,pos):
 o.location=V(pos);o.data.energy=power;o.keyframe_insert('location',frame=f);o.data.keyframe_insert('energy',frame=f)
# Set up native EEVEE and independent cameras. Black frame is generated with camera-local opaque card.
S.frame_start=1883;S.frame_end=2491;S.render.fps=30;S.render.fps_base=1
S.render.engine='BLENDER_EEVEE_NEXT';S.eevee.taa_render_samples=8
S.render.resolution_x=960;S.render.resolution_y=540;S.render.resolution_percentage=100
S.render.threads_mode='FIXED';S.render.threads=4
S.render.image_settings.file_format='PNG';S.render.image_settings.color_mode='RGB';S.render.image_settings.color_depth='8';S.render.image_settings.compression=15
S.render.use_sequencer=False;S.render.use_compositing=True;S.render.use_border=False;S.render.film_transparent=False
S.view_settings.view_transform='AgX';S.view_settings.exposure=.05
S.use_nodes=True;nt=S.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');g=nt.nodes.new('CompositorNodeGlare');g.glare_type='FOG_GLOW';g.quality='MEDIUM'
try:g.inputs['Threshold'].default_value=1.4;g.inputs['Strength'].default_value=.55
except Exception:pass
co=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs['Image'],g.inputs['Image']);nt.links.new(g.outputs['Image'],co.inputs['Image'])
for m in list(S.timeline_markers):S.timeline_markers.remove(m)
cams={}
for q in shots:
 n=q['id'];d=bpy.data.cameras.new('SEG4_'+n);d.sensor_width=36;d.sensor_fit='HORIZONTAL';d.clip_start=.025;d.clip_end=160
 o=O.new(d.name,d);S.collection.objects.link(o);o.rotation_mode='QUATERNION';mk=S.timeline_markers.new(n,frame=q['a']);mk.camera=o;cams[n]=o
S.camera=cams['C00']
S.render.use_simplify=True;S.render.simplify_subdivision_render=1
blackmat=bpy.data.materials.new('SEG4 pure black frame');blackmat.use_nodes=True;bn=blackmat.node_tree.nodes;bn.clear();be=bn.new('ShaderNodeEmission');be.inputs[0].default_value=(0,0,0,1);bo=bn.new('ShaderNodeOutputMaterial');blackmat.node_tree.links.new(be.outputs[0],bo.inputs['Surface'])
black=cube('SEG4 black flash',(0,0,-90),(100,100,.1),blackmat)
# Hero pose uses true named PMX bones; fixed world supports during bracing, stride-driven feet during runs.
hero_names=['上半身','上半身2','首','頭','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']
HP={tag:[ar.pose.bones[n] for n in hero_names if n in ar.pose.bones] for tag,(r,ar,m,p,w) in H.items()}
for tag,ps in HP.items():
 for p in ps:p.rotation_mode='QUATERNION'
# local rig head/foot rest IK positions
feet={tag:{side:H[tag][1].pose.bones[side+'足ＩＫ'].bone.head_local.copy() for side in ['左','右']} for tag in H}
# Optional cape/hair pose bones: only top-level visible strands, low amplitude.
secondary={}
for tag,(r,ar,m,p,w) in H.items():
 ns=[b for b in ar.pose.bones if ('Cape' in b.name or 'Hair' in b.name) and ('_01' in b.name) and not 'dummy' in b.name.lower()]
 secondary[tag]=ns[:8]
def hero(tag,f,pos,yaw,lean=0,crouch=0,mode='stand',swing=0,step=0,head=0,weapon_dir=None,roll=0):
 r,ar,m,p,w=H[tag];r.location=V(pos);r.rotation_quaternion=qz(yaw)@qx(roll);r.scale=(1,1,1)
 key(r,f,['location','rotation_quaternion','scale'])
 for b in HP[tag]:b.matrix_basis=M.Identity(4);b.rotation_mode='QUATERNION'
 axisrot(ar,ar.pose.bones['上半身'],(1,0,0),lean*.65)
 axisrot(ar,ar.pose.bones['上半身2'],(1,0,0),lean*.35)
 axisrot(ar,ar.pose.bones['頭'],(1,0,0),head-lean*.3)
 if '腰' in ar.pose.bones:
  # hips settle through root and IK, not a scale deformation.
  pass
 U()
 quat=r.rotation_quaternion
 def pt(x,y,z):return r.location+quat@V((x,y,z))
 for side in ['左','右']:
  fb=feet[tag][side];j=1 if side=='左' else -1
  y=fb.y+(.12*j if mode in ['stand','brace'] else 0)
  z=fb.z; x=fb.x
  if mode=='run':
   phase=(step+(0 if side=='左' else .5))%1
   if phase<.62:y=-.31+.62*phase/.62
   else:
    u=(phase-.62)/.38;y=.31-.62*sm(u);z+=.29*math.sin(math.pi*u)
  elif mode=='air':y=.19*j+.12;z+=.32 if side=='左' else .18
  elif mode=='kneel':y=-.15 if side=='左' else .23;z+=.02
  # root vertical changes while feet remain braced in world for crouch
  if mode in ('stand','brace','kneel'):z+=crouch
  goal(ar,ar.pose.bones[side+'足ＩＫ'],pt(x,y,z))
 U()
 h=ar.pose.bones
 height=ar.pose.bones['右腕'].bone.head_local.z
 # weapon-holding arm has a deliberate bent elbow, off-hand counterbalances.
 if tag=='D':
  t=pt(.14,-.38,height-.27);off=pt(-.20,-.24,height-.43)
  if mode=='air':t=pt(.09,-.43,height-.15);off=pt(-.24,-.20,height-.20)
  arm(ar,h['左腕'],h['左ひじ'],h['左手首'],t,pt(.42,.06,height-.35))
  arm(ar,h['右腕'],h['右ひじ'],h['右手首'],off,pt(-.35,.10,height-.35))
  # Shield front local -Y; body-local forward with small controlled cant.
  pq=(qz(yaw) if mode=='air' else quat)@qy(8*math.sin(swing))@qx(0 if mode=='air' else 5)
  prop_pose(p,ar,h['左手首'],pq,(0,.047,-.62870985),1.32,f)
 else:
  t=pt(-.23,-.34,height-.20+.12*math.sin(swing));off=pt(.29,-.08,height-.43+.09*math.cos(swing))
  if mode=='air':t=pt(-.19,-.38,height+.03);off=pt(.27,.03,height-.18)
  if mode=='kneel':t=pt(-.24,-.36,height-.46);off=pt(.30,-.35,height-.41)
  if tag=='E' and 2050<=f<=2104:t=pt(-.12,-.56,height-.32);off=pt(.25,-.10,height-.23)
  arm(ar,h['右腕'],h['右ひじ'],h['右手首'],t,pt(-.47,.08,height-.35))
  arm(ar,h['左腕'],h['左ひじ'],h['左手首'],off,pt(.47,.08,height-.45))
  d=V(weapon_dir or (quat@V((0,-1,.30)))).normalized()
  if tag=='L':
   x=-d; y=V((0,1,0))-x*x.dot(V((0,1,0)))
   if y.length<.01:y=V((1,0,0))-x*x.x
   y.normalize();z=x.cross(y).normalized();pq=M((x,y,z)).transposed().to_quaternion()
   prop_pose(p,ar,h['右手首'],pq,(0,0,0),1.0,f)
  else:
   # Native spear blade along -Z in the active vertical shaft; grip at native center.
   pq=V((0,0,-1)).rotation_difference(d)
   prop_pose(p,ar,h['右手首'],pq,(.824,0,1.3682),.86,f)
 for b in HP[tag]:key(b,f,['location','rotation_quaternion','scale'])
 for j,b in enumerate(secondary[tag]):
  b.rotation_mode='QUATERNION';b.rotation_quaternion=Q((1,0,0),math.radians(5*math.sin(.13*f+j*.7)+(7 if mode in ('run','air') else 0)));key(b,f,['rotation_quaternion'])
 if m.data.shape_keys:
  for name,val in [('まばたき',.95*pulse(f,2110,1.8) if tag=='E' else .8*pulse(f,2285,1.5) if tag=='D' else .6*pulse(f,2474,2)),('怒り',.28),('あ',.35*(.5+.5*math.sin(f*.9)) if (tag=='E' and 2105<=f<=2125) or (tag=='L' and 2460<=f<=2491) else 0)]:
   b=m.data.shape_keys.key_blocks.get(name)
   if b:b.value=val;b.keyframe_insert('value',frame=f)
 U()
 return r.location.copy()
# TITAN uses the current R2 linked armature and existing Child Of sword. Key actual pose bones.
tbone_names=[p.name for p in ta.pose.bones]
def tpose(f,pos,yaw=0,lean=0,roll=0,armraise=.5,blade=(0,0,1),crouch=0,stride=0):
 T.location=V(pos);T.rotation_mode='QUATERNION';T.rotation_quaternion=qz(yaw)@qx(roll);T.scale=tscale
 key(T,f,['location','rotation_quaternion','scale'])
 for p in ta.pose.bones:
  p.matrix_basis=tbase[p.name];p.rotation_mode=trot[p.name]
 ta['TwoHandGrip']=0.;ta['FaceBrow']=.6;ta['Smirk']=.12;ta['JawOpen']=.12+min(.65,abs(roll)/150);ta['Blink']=0.
 ta.update_tag()
 # torso flex/shoulder movement; avoid copying QA lights or meshes.
 for name,deg in [('spine_02',lean*.42),('spine_03',lean*.35),('spine_04',lean*.23),('head',-lean*.2)]:
  p=bone(ta,name);p.rotation_mode='QUATERNION';p.rotation_quaternion=(tbase[p.name].to_quaternion()@Q(p.bone.matrix_local.to_3x3().inverted()@V((1,0,0)),math.radians(deg)))
 U()
 def pt(x,y,z):return T.location+T.rotation_quaternion@V((x,y,z))
 # IK controls hold feet at baseline local floor; airborne tumble carries both with root.
 if abs(roll)<30:
  for side,sg in [('L',1),('R',-1)]:
   p=ta.pose.bones['CTRL_Foot_IK.'+side]
   target=pt(.43*sg,.16*sg+stride*.20*sg,.19+crouch)
   goal(ta,p,target)
 U()
 # Right hand reaches naturally to the sword centre; solve from the audited rigid grip.
 u,l,h=[bone(ta,n+'_r') for n in ['upperarm','lowerarm','hand']]
 axis=V(blade).normalized()
 # blade is local Y. Build flat visible surface using local normal projected to transverse plane.
 yy=axis;xx=V((0,-1,0))-yy*yy.dot(V((0,-1,0)))
 if xx.length<.01:xx=V((1,0,0))-yy*yy.x
 xx.normalize();zz=xx.cross(yy).normalized();qq=M((xx,yy,zz)).transposed().to_quaternion()
 center=pt(-.78,-.78,1.70+1.23*armraise)
 WS=M.Translation(center)@qq.to_matrix().to_4x4()@M.Diagonal((*tws,1))
 WH=WS@K.inverted()
 arm(ta,u,l,h,WH.translation,pt(-1.13,-.08,1.85+.20*armraise));orient_hand(ta,h,WH.to_quaternion())
 U()
 # Off-hand bends to counterbalance; not T/A.
 ul,ll,hl=[bone(ta,n+'_l') for n in ['upperarm','lowerarm','hand']]
 arm(ta,ul,ll,hl,pt(.78,-.45,1.68+.34*armraise),pt(1.12,.05,1.85));U()
 # shoulder armor follows clavicle / arm angular mix.
 for side in 'lr':
  c=bone(ta,'clavicle_'+side);p=bone(ta,'upperarm_'+side);a=ta.pose.bones['CTRL_Armor.'+side.upper()]
  dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(p.matrix.to_3x3()@p.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  aq=dc.slerp(du,.45);a.matrix=M.Translation(p.head)@aq.to_matrix().to_4x4()@M.Translation(-a.bone.head_local)@a.bone.matrix_local
 U()
 for p in ta.pose.bones:
  if p.name.startswith(('spine','head','neck','clavicle','upperarm','lowerarm','hand_','CTRL_','thigh','calf','foot','pelvis')):key(p,f,['location','rotation_quaternion','scale'])
 for n in ['TwoHandGrip','FaceBrow','Smirk','JawOpen','Blink']:ta.keyframe_insert(data_path='["'+n+'"]',frame=f)
 # Preserve exact audited Child Of relationship, set desired offset in local basis.
 c=tw.constraints[0]
 if c.type=='CHILD_OF':
  actual=ta.matrix_world@h.matrix
  tw.matrix_basis=c.inverse_matrix.inverted()@K
  key(tw,f,['location','rotation_quaternion','scale'])
 U()
 return T.location.copy()
# Action and camera planning by shot. A shared X-axis stage keeps the two sides oriented.
def shot_state(id,f,a,b):
 u=clamp((f-a)/max(1,b-a-1));s=sm(u)
 d={}
 if id=='C00':
  ang=track(f,[(1883,58),(1895,120),(1903,90),(1908,48),(1913,90),(1918,58),(1922,90)])
  d['T']=((2.1,0,-.03),0,5,0,.86,(math.cos(math.radians(ang)),0,math.sin(math.radians(ang))),0,0)
  # begin at sword close-up; pull back as blade swings up.
  loc=(1.0,-(3.7+6.5*s),1.02+0.15*s);target=(1.30-.35*s,0,3.35-.90*s);lens=33
 elif id=='C01':
  loc=(0,-14,1.0);target=(0,0,3.2);lens=35
 elif id=='C02':
  d['T']=((1.7,0,0),-12,17+5*math.sin(u*math.pi),0,.73,(.2,0,1),.03,0)
  loc=(-.25,-14.0+1.4*s,.78);target=(.0,0,2.85);lens=33
 elif id=='C03':
  d['T']=((0,0,0),-10,18,0,.7,(.2,0,1),0,0)
  loc=(0,-31,.85);target=(0,0,5.1);lens=26
 elif id=='C04':
  d['T']=((0,0,0),-5,15,0,.75,(.1,0,1),0,0)
  loc=(.5,7.9,.82);target=(0,0,2.95);lens=35
 elif id=='BLACK':
  loc=(0,0,-86);target=(0,0,-90);lens=35
 elif id=='C05':
  px=track(f,[(2042,3.2),(2044,2.8),(2051,.4),(2057,-.65),(2080,-.67),(2104,-.62)],False)
  z=track(f,[(2042,3.5),(2044,2.6),(2051,.55),(2057,-.15),(2078,-.13),(2104,0)])
  ln=track(f,[(2042,40),(2057,56),(2080,45),(2104,18)])
  d['E']=((px,0,z),90,ln,max(0,-z),'air' if f<=2054 else 'kneel' if f<2088 else 'stand',u*6,u*4,-15 if f<2080 else 0,(.9,0,.25),55 if f<=2050 else 0)
  loc=(-.25,-3.45,1.05);target=(-.25,0,1.03);lens=42
 elif id=='C06':
  d['E']=((-.6,0,0),12,13,0,'stand',u*3,0,2,(.3,0,.95),0)
  loc=(-.56,-1.12,1.55);target=(-.55,0,1.48);lens=64
 elif id=='C07':
  x=track(f,[(2126,3.0),(2132,-2.2),(2141,-2.0),(2153,-1.7),(2158,3.1)],False)
  d['L']=((x,-.18,0),90,28,0,'run',u*8,(f-2126)/11,-4,(.70,0,.35),0)
  d['T']=((5.0,2.8,0),-90,10,0,.7,(0,0,1),0,0)
  loc=(0,-6.8,1.02);target=(.5,0,1.18);lens=31
 elif id=='C08':
  x=track(f,[(2159,-1.75),(2171,-.55),(2182,-.1),(2192,.2),(2200,.3),(2220,.33),(2230,-.5)])
  z=track(f,[(2159,-.08),(2171,-.03),(2178,.2),(2192,1.1),(2200,.95),(2221,.8),(2230,.08)])
  ang=track(f,[(2159,145),(2166,145),(2174,-160),(2181,-285),(2190,-230),(2200,-180),(2220,-170),(2230,-115)],False)
  d['L']=((x,0,z),90+track(f,[(2159,-25),(2175,335),(2190,365),(2230,360)],False),24, max(0,-z),'air' if z>.2 else 'brace',u*12,u*4,-7,(math.cos(math.radians(ang)),0,math.sin(math.radians(ang))),0)
  d['T']=((2.0,.18,0),-90,-4,0,.35,(-.8,0,.6),0,0)
  loc=(.15-.5*s,-7.8+1.0*s,1.05);target=(.3,0,1.55);lens=35
 elif id=='C09':
  lx=track(f,[(2231,-.7),(2240,-.45),(2244,-.20),(2254,-.5),(2261,-.18),(2268,-.38)])
  ang=track(f,[(2231,145),(2240,90),(2244,15),(2253,65),(2258,95),(2261,10),(2268,30)])
  d['L']=((lx,-.58,-.03),90,19,.03,'brace',u*8,0,-3,(math.cos(math.radians(ang)),0,math.sin(math.radians(ang))),0)
  d['T']=((1.7,.65,0),-90,12+9*pulse(f,2244,2)+9*pulse(f,2261,2),0,.58,(-.8,0,.6),0,0)
  loc=(.2,-6.0+.2*s,1.33);target=(.55,0,1.55);lens=35
 elif id=='C10':
  x=track(f,[(2269,-1.5),(2282,-1.5),(2291,-1.5),(2299,2.9),(2301,3.8)],False)
  d['D']=((x,0,-.03),0 if f<2288 else 80,12,.03,'run' if f>=2288 else 'stand',u*4,(f-2288)/10,0,None,0)
  loc=(-1.6,-(1.0+3.5*sm((f-2273)/11)),1.14);target=(-1.1,0,1.12-.36*s);lens=45
 elif id=='C11':
  # run from left to right, first impact and stylized slowed reaction, then exit right
  dx=track(f,[(2302,-6.2),(2328,.8),(2332,1.17),(2355,1.29),(2388,1.40),(2394,1.62),(2398,10.0),(2402,13.0)],False)
  tx=track(f,[(2302,4.0),(2328,3.15),(2332,2.96),(2355,3.11),(2388,3.20),(2394,3.3),(2398,10.9),(2402,14.0)],False)
  z=track(f,[(2302,-.04),(2328,0),(2332,1.83),(2388,1.84),(2394,1.84),(2398,1.8),(2402,2.2)])
  roll=track(f,[(2302,0),(2328,12),(2332,80),(2388,77),(2394,75),(2402,70)])
  d['D']=((dx,0,z),90,24 if f<2329 else 4,max(0,-z),'run' if f<2329 else 'air',u*6,(f-2302)/12,-8,None,roll)
  d['T']=((tx,0,track(f,[(2302,0),(2330,0),(2332,.05),(2388,.11),(2394,.15),(2402,1.2)])), -90,-10,track(f,[(2302,0),(2330,0),(2332,-13),(2388,-23),(2402,-50)]),.20,(.4,0,.8),0,0)
  cx=track(f,[(2302,-4.25),(2328,.0),(2332,2.3),(2394,2.6),(2402,2.6)],False)
  dist=track(f,[(2302,7.2),(2328,7.0),(2332,7.6),(2402,7.6)])
  loc=(cx-.4,-dist,.68);target=(cx-.1,0,1.65);lens=32
 elif id=='C12':
  x=track(f,[(2403,-2.5),(2415,.2),(2428,1.8),(2440,2.6),(2447,2.6)],False)
  z=track(f,[(2403,2.45),(2412,1.5),(2422,.65),(2434,.40),(2447,.28)])
  roll=track(f,[(2403,-60),(2410,-160),(2421,-220),(2430,-260),(2439,-270),(2447,-270)],False)
  d['T']=((x,0,z),-90,-9,roll,.12,(.4,0,.8),0,0)
  loc=(x+.25,-(7.2-3.1*s),1.2+1.7*s);target=(x-.65*s,0,z+.85);lens=36
 elif id=='C13':
  d['T']=((2.6,0,.28),-90,-12,-270+7*s,.05,(1,0,.2),0,0)
  loc=(.75,-2.65,.55);target=(.65,0,.83);lens=45
 elif id=='C14':
  d['T']=((3.05,.20,.28+.13*s),-90,-12,-263+18*s,.05,(1,0,.2),0,0)
  d['L']=((-.05,.25,0),65,5,0,'stand',u*2,0,-2,(-.5,0,.86),0)
  loc=(.9,-4.8,.67);target=(.9,0,1.05);lens=38
 else:raise ValueError(id)
 return d,loc,target,lens
# All cameras carry their own keyed transforms. Act only on visible characters; all inactive ones
# receive safe pose at first entry and constant hide keys, no A/T pose on camera.
last_hidden={tag:None for tag in ['T','E','L','D']}
receipt=[]
for q in shots:
 id=q['id'];a,b=q['a'],q['b']
 ks=sorted(set([a,b-1,*q['keys'],*range(a,b,4)]))
 # extra fast effect beats; exact hit/black timing and sword raise.
 if id=='C08':ks=sorted(set(ks+[2172,2179,2186,2199,2224]))
 if id=='C09':ks=sorted(set(ks+[2244,2261]))
 if id=='C11':ks=sorted(set(ks+[2329,2330,2331,2332,2395,2396,2397,2398]))
 print('BUILD',id,a,b,len(ks),flush=True)
 for f in ks:
  S.frame_set(f)
  d,loc,target,lens=shot_state(id,f,a,b)
  cam=cams[id];camkey(cam,f,loc,target,lens, -3 if id in ('C09','C11','C12') else 0)
  # At hard cut, constant visibility tracks; no flash by deleting characters.
  for tag in ['T','E','L','D']:
   hidden=tag not in d
   if f==a or last_hidden[tag]!=hidden:
    roots=[T,tw] if tag=='T' else [H[tag][0],H[tag][3]]
    for r in roots:viskey(r,f,hidden or (tag=='E' and r==ep))
    last_hidden[tag]=hidden
  if 'T' in d:tpose(f,*d['T'])
  for tag in ['E','L','D']:
   if tag in d:hero(tag,f,*d[tag])
  # FX vary continuously in world-space. Blue bolt is emitted energy rather than a detached rig prop.
  off=(0,0,-50)
  for o in [orb,orb2,*vr,*br,*rays,*sparks]:showfx(o,f,off,(.0001,.0001,.0001))
  pfx(PL,f,0,off);pfx(BL,f,0,off)
  if id=='C00' and f>=1904:
   w=tw.matrix_world.translation;ax=tw.matrix_world.to_quaternion()@V((0,1,0));shaft(rays[0],f,w-ax*1.05,w+ax*1.05,.026);pfx(PL,f,65,w)
  elif id=='C01':
   v=(f-a)/max(1,b-a-1);p=V((-4+9*v,0,5-3.3*v));shaft(rays[2],f,p-V((1.55,0,-.6)),p,.065);showfx(orb2,f,p,(.16,.16,.16))
  elif id in ('C02','C03','C04','C07'):
   pos=(tw.matrix_world.translation if id in ('C02','C04','C07') else V((0,0,1.6)))
   if id=='C07':pos=V((5,2.8,2.6))
   grow=.75+.15*math.sin((f-a)*.40)
   showfx(orb,f,pos,(.14*grow,.14*grow,.14*grow));pfx(PL,f,280,pos)
   # Three-dimensional front-facing rings and expanding wave arcs.
   for i,o in enumerate(vr):
    rr=(.45+i*.52)*grow*(2.8 if id=='C03' else 1.2 if id=='C04' else .85)
    showfx(o,f,pos,(rr,rr,rr),Q((1,0,0),math.pi/2))
   shaft(rays[0],f,pos-V((0,0,1.4)),pos+V((0,0,1.4)),.009)
   shaft(rays[1],f,pos-V((1.2,0,0)),pos+V((1.2,0,0)),.008)
   if id=='C07' and f>=2140:
    x=lp.matrix_world.translation;showfx(orb2,f,x,(.19,.19,.19));pfx(BL,f,150,x)
    showfx(br[0],f,x,(.85,.85,.85),Q((1,0,0),.35))
  elif id in ('C08','C09','C14'):
   x=lp.matrix_world.translation;tip=x+lp.matrix_world.to_quaternion()@V((-.8,0,0))
   if id=='C08':
    for i,o in enumerate(br):
     rr=.65+i*.18;showfx(o,f,tip,(rr,rr,rr),Q((1,0,0),1.0+.8*math.sin((f-a)*.19)))
    amp=max(pulse(f,x0,2.1) for x0 in [2172,2179,2186,2199,2222])
    showfx(orb2,f,tip,(.04+.44*amp,)*3);pfx(BL,f,100+650*amp,tip)
   elif id=='C09':
    amp=max(pulse(f,2244,2),pulse(f,2261,2));mid=(tip+tw.matrix_world.translation)/2
    if amp>.025:
     showfx(orb2,f,mid,(.08+.15*amp,)*3);pfx(BL,f,280*amp,mid)
     for j,o in enumerate(sparks):
      v=V((math.cos(j*2.4),.1*math.sin(j),math.sin(j*2.4)));shaft(o,f,mid+v*.18,mid+v*(.24+.5*amp),.012)
   else:
    showfx(br[0],f,tip,(.54,.54,.54),Q((1,0,0),math.pi/2));showfx(orb2,f,tip,(.10,.10,.10));pfx(BL,f,85,tip)
  elif id=='C11' and 2332<=f<=2340:
   x=dp.matrix_world@V((0,-.04,-.62870985));amp=math.exp(-(f-2332)/3);pfx(BL,f,90*amp,x)
  U()
  if f in q['keys']:
   receipt.append({'f':f,'shot':id,'camera':cam.name,'lens':lens,'loc':list(cam.location),'active':list(d),'root':{tag:list((T if tag=='T' else H[tag][0]).location) for tag in d}})
# ensure linear interpolation between dense key knots, constant hidden properties
for ac in bpy.data.actions:
 if ac.library:continue
 try:
  for fc in ac.fcurves:
   for k in fc.keyframe_points:k.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
 except Exception:pass
S.frame_set(1883);U()
assert not any(i.source in ('MOVIE','SEQUENCE') for i in bpy.data.images)
S.render.filepath=str(W/'frames/f_')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.make_paths_absolute()
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG4-blocking-prebronze.blend'))
(W/'build_receipt.json').write_text(json.dumps({'frames':[1883,2491],'shots':shots,'keyframes':receipt,'titan_override_count':sum(bool(o.override_library) for o in S.objects),'titan_library':bpy.path.abspath(ta.data.library.filepath),'titan_sword_constraint':tw.constraints[0].type,'hero_constraints':{tag:H[tag][3].constraints[0].type for tag in H},'visible_names':sorted(visible_names)},indent=2))
print('BUILT',len(receipt),flush=True)
