import bpy, math, json, hashlib, sys, os, statistics
from pathlib import Path
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
W=Path(__file__).resolve().parents[1]; ROOT=W.parents[2]; P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6'
s=bpy.context.scene; O=bpy.data.objects
SRC=Path(bpy.data.filepath); L=ROOT/'r10/ws/TITAN/round2/TITAN_rigged.blend'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
input_sha={str(SRC):sha(SRC),str(L):sha(L)}
def U():bpy.context.view_layer.update()
def smooth(t):t=max(0,min(1,t));return t*t*(3-2*t)
def curve(f,ps,sm=True):
 if f<=ps[0][0]:return ps[0][1]
 for (a,x),(b,y) in zip(ps,ps[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=smooth(t) if sm else t
   return x+(y-x)*t
 return ps[-1][1]
def vc(f,keys,sm=True):return V(tuple(curve(f,[(i,v[j]) for i,v in keys],sm) for j in range(3)))
def key(o,f,props):
 for p in props:o.keyframe_insert(data_path=p,frame=f)
# Keep only the three imported PMX character collections and existing Eldreda prop.
keep={'SUNBRINGER_DRACAENE','SUNBRINGER_LINDVERNE','SUNBRINGER_ELDREDA','SUNBRINGER_ELDREDA_PROP'}
for c in list(s.collection.children):
 if c.name not in keep:s.collection.children.unlink(c)
for o in list(s.collection.objects):s.collection.objects.unlink(o)
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
s.frame_set(1);U()
pmx={k:O['SB_'+k.upper()] for k in ('dracaene','lindverne','eldreda')}
pa={k:next(o for o in pmx[k].children_recursive if o.type=='ARMATURE') for k in pmx}
meshes={k:[o for o in pmx[k].children_recursive if o.type=='MESH' and not o.hide_render] for k in pmx}
prop=O['SB_ELDREDA_PROP'];propmeshes=[o for o in prop.children_recursive if o.type=='MESH' and not o.hide_render]
# PMX dialogue is the real original rig, retimed so old local 1 maps to 4K f405.
# Retain existing body/face keyframes and refine manually below.
for ac in list(bpy.data.actions):
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   k.co.x+=404;k.handle_left.x+=404;k.handle_right.x+=404
  fc.update()
# The dialogue section does not show a free floating pole; make the existing
# prop rigidly follow its right palm. Keep it outside the tight two-person framing.
s.frame_set(405);U()
heroarm=pa['eldreda']
receipt=json.loads((P/'assets/sunbringer/eldreda/axes.json').read_text())
hand_name=receipt['axes']['hand.R']['bone']
hand=heroarm.pose.bones[hand_name]
prop.animation_data_clear();prop.rotation_mode='QUATERNION'
H=heroarm.matrix_world@hand.matrix
# keep canonical grip marker at palm, aim up in rest guard.
rot=V((-.16,-.12,1)).to_track_quat('Z','Y')
grip=V((.8240,0,1.3682));sc=prop.scale.x
prop.rotation_quaternion=rot;prop.location=heroarm.matrix_world@(hand.head+(hand.tail-hand.head)*.39)-rot@(grip*sc);U()
S0=prop.matrix_world.copy()
con=prop.constraints.new('CHILD_OF');con.name='SEG1 native right palm rigid prop';con.target=heroarm;con.subtarget=hand_name;con.inverse_matrix=H.inverted();U()
# Keep only the linked TITAN_ROOT tree and native grip; no QA objects.
names=json.loads((W/'src/link_names.json').read_text());wanted=[n for n in names['names'] if n!='Icosphere']
col=bpy.data.collections.new('SEG1 TITAN library assembly');s.collection.children.link(col)
with bpy.data.libraries.load(str(L),link=True) as (a,b):
 assert set(wanted)<=set(a.objects);b.objects=wanted
orig={o.name:o for o in b.objects}
for o in orig.values():col.objects.link(o)
U()
parents={k:(o.parent.name if o.parent else None) for k,o in orig.items()}
basis={k:o.matrix_basis.copy() for k,o in orig.items()}
inverse={k:o.matrix_parent_inverse.copy() for k,o in orig.items()}
over={}
for k,o in orig.items():
 x=o.override_create(remap_local_usages=True);over[k]=x
 if x.name not in col.objects:col.objects.link(x)
for o in list(col.objects):
 if o.library:col.objects.unlink(o)
for k,x in over.items():
 if parents[k] in over:
  x.parent=over[parents[k]];x.matrix_parent_inverse=inverse[k];x.matrix_basis=basis[k]
 for c in x.constraints:
  z=getattr(c,'target',None)
  if z and z.name in over:c.target=over[z.name]
 if x.type=='ARMATURE':
  for pb in x.pose.bones:
   for c in pb.constraints:
    for propname in ('target','pole_target'):
     z=getattr(c,propname,None)
     if z and z.name in over:setattr(c,propname,over[z.name])
 if x.type=='MESH':
  for m in x.modifiers:
   if m.type=='ARMATURE' and m.object and m.object.name in over:m.object=over[m.object.name]
 if x.animation_data:
  for fc in x.animation_data.drivers:
   for v in fc.driver.variables:
    for z in v.targets:
     if z.id and isinstance(z.id,bpy.types.Object) and z.id.name in over:z.id=over[z.id.name]
U()
root=over['TITAN_ROOT'];arm=over['TITAN_RIG'];sword=over['TITAN_SWORD_GRIP']
body=[over[n] for n in names['body_meshes'] if n!='Icosphere']
steel=[over[n] for n in ('Line001_Sable_0','Line003_Sable_0')]
all_sword=[over[n] for n in names['sword_meshes']]
assert sword.constraints[0].target==arm and over['TITAN.helmet'].hide_render
# Reuse Lor's bronze multiply on local object-slot material copies only;
# linked data/geometry/weights remain unchanged.
tint={'Sable':(.62,.46,.22,1),'Cobertor':(.50,.36,.17,1),'Empunadura':(.42,.30,.14,1)}
localm={};tint_errors=[]
for o in all_sword:
 for slot in o.material_slots:
  m=slot.material
  if m is None:continue
  k=next((k for k in tint if m.name.startswith(k)),None)
  if k is None and m.name.startswith('Mango'):k='Cobertor'
  if k is None or not m.use_nodes:continue
  if 'LOR_bronze' in m.node_tree.nodes:continue
  try:
   if m.name not in localm:
    q=m.copy();q.name='SEG1 '+m.name;nt=q.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');old=next((l for l in nt.links if l.to_node==bs and l.to_socket.name=='Base Color'),None)
    mix=nt.nodes.new('ShaderNodeMix');mix.name='LOR_bronze';mix.data_type='RGBA';mix.blend_type='MULTIPLY';mix.inputs['Factor'].default_value=1;mix.inputs[7].default_value=tint[k]
    if old:nt.links.new(old.from_socket,mix.inputs[6]);nt.links.remove(old)
    else:mix.inputs[6].default_value=bs.inputs['Base Color'].default_value
    nt.links.new(mix.outputs[2],bs.inputs['Base Color']);localm[m.name]=q
   slot.link='OBJECT';slot.material=localm[m.name]
  except Exception as e:tint_errors.append([o.name,str(e)])
print('TITAN_LINK',len(over),len(localm),tint_errors,flush=True)
# Neutral floor and light, no environment art.
def material(name,color,rough=.8):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return m
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0));floor=bpy.context.object;floor.name='SEG1 neutral floor';floor.data.materials.append(material('SEG1 neutral grey',(.115,.105,.097)))
# A low-contrast procedural floor grid merely improves phase-correlation/readability.
m=floor.data.materials[0];nt=m.node_tree;p=nt.nodes.get('Principled BSDF');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=2
r=nt.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(.080,.074,.070,1);r.color_ramp.elements[1].color=(.155,.142,.132,1)
tex=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tex.outputs['Object'],noise.inputs['Vector']);nt.links.new(noise.outputs['Fac'],r.inputs[0]);nt.links.new(r.outputs[0],p.inputs['Base Color'])
world=bpy.data.worlds.new('SEG1 neutral atmosphere');s.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.23,1);world.node_tree.nodes['Background'].inputs[1].default_value=.35
def aim(o,target):o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
def light(n,loc,target,power,size,color):
 d=bpy.data.lights.new(n,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color;o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=loc;aim(o,target)
light('SEG1 neutral back rim',(1,8,10),(0,0,1.5),4000,10,(1,.90,.78))
light('SEG1 soft front',(-4,-5,6),(0,0,1.5),1250,9,(.87,.92,1))
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
# Source native rig controls, retain finger closure and Child-Of grip.
def bone(n):return next(b for b in arm.pose.bones if b.name==n or b.name.startswith(n+'_'))
def rot(p,axis,deg):
 p.rotation_mode='QUATERNION';p.rotation_quaternion=Q(p.bone.matrix_local.to_3x3().inverted()@V(axis),math.radians(deg));U()
def move(p,xyz):p.location=p.bone.matrix_local.to_3x3().inverted()@V(xyz);U()
def set_dir(p,ch,direction):
 d=ch.head-p.head;direction=V(direction)
 if d.length<1e-8 or direction.length<1e-8:return
 q=d.normalized().rotation_difference(direction.normalized());m=p.matrix.copy();p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@m;U()
def arm_to(side,target,pole):
 u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
 a=u.head.copy();d=V(target)-a;L1=(l.head-a).length;L2=(h.head-l.head).length
 n=d.normalized();D=max(abs(L1-L2)+.1,min(d.length,L1+L2-.5))
 pp=V(pole)-a;perp=pp-n*pp.dot(n)
 if perp.length<.01:perp=V((0,1,0))-n*n.y
 perp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));el=a+n*x+perp*y
 set_dir(u,l,el-a);set_dir(l,h,a+n*D-l.head)
def set_control(name,world):
 p=bone(name);m=p.matrix.copy();m.translation=arm.matrix_world.inverted()@V(world);p.matrix=m;U()
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in e.data.vertices]
def bvh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices]
 return BVHTree.FromPolygons(v,[tuple(x.vertices) for x in m.loop_triangles],all_triangles=True)
def pbox(cam,points):
 u=[world_to_camera_view(s,cam,p) for p in points];u=[q for q in u if q.z>.02]
 if not u:return [0,0,0,0]
 return [float(max(0,min(1,min(x.x for x in u)))),float(max(0,min(1,1-max(x.y for x in u)))),float(max(0,min(1,max(x.x for x in u)))),float(max(0,min(1,1-min(x.y for x in u))))]
H0=arm.matrix_world@bone('hand_r').matrix;K=H0.inverted()@sword.matrix_world.copy()
fingers={p.name:p.matrix_basis.copy() for p in arm.pose.bones if any(n in p.name for n in ('index_','middle_','ring_','pinky_','thumb_','metacarpal_'))}
root.rotation_mode='QUATERNION'
# Exact native height ratio relative to dracaene (without hair accessories).
hm=max(meshes['dracaene'],key=lambda o:len(o.data.vertices))
hh=max((hm.matrix_world@v.co).z for v in hm.data.vertices)-min((hm.matrix_world@v.co).z for v in hm.data.vertices)
bp=[o.matrix_world@v.co for o in body for v in o.data.vertices];th=max(x.z for x in bp)-min(x.z for x in bp)
factor=2.30*hh/th;root.scale*=factor;U()
print('SCALE',hh,th,factor,root.scale[:],flush=True)
mb=over['TITAN.body'];feet={}
for side in 'lr':
 v=[]
 for ve in mb.data.vertices:
  wt=sum(g.weight for g in ve.groups if mb.vertex_groups[g.group].name.startswith(('foot_'+side+'_','ball_'+side+'_')))
  if wt>.45:v.append((ve.index,(mb.matrix_world@ve.co).z))
 mn=min(z for i,z in v);feet[side]=[i for i,z in v if z<mn+.085*factor]
def sole(side):
 e=mb.evaluated_get(bpy.context.evaluated_depsgraph_get());p=[e.matrix_world@e.data.vertices[i].co for i in feet[side]]
 return min(q.z for q in p),sum(p,V())/len(p)
def foot_orientation(side,pitch=0):
 pb=bone('foot_'+side);m=(Q((1,0,0),pitch).to_matrix()@pb.bone.matrix_local.to_3x3()).to_4x4();m.translation=pb.head;pb.matrix=m;U()
def solvefoot(side,target,gap,anchor=None):
 t=V(target);best=None
 for _ in range(7):
  set_control('CTRL_Foot_IK.'+side.upper(),t);foot_orientation(side)
  g,c=sole(side);err=gap-g;dx=anchor.x-c.x if anchor is not None else 0;dy=anchor.y-c.y if anchor is not None else 0
  val=abs(err)+math.hypot(dx,dy)
  if best is None or val<best[0]:best=(val,t.copy())
  if abs(err)<.0018 and math.hypot(dx,dy)<.002:break
  t+=V((max(-.12,min(.12,dx)),max(-.12,min(.12,dy)),max(-.14,min(.14,err))))
  t.z=max(-.3,min(1.7,t.z))
 set_control('CTRL_Foot_IK.'+side.upper(),best[1]);foot_orientation(side);return sole(side)
def fit_caps():
 for side in 'lr':
  p=bone('CTRL_Armor.'+side.upper());cl=bone('clavicle_'+side);up=bone('upperarm_'+side)
  dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  du=(up.matrix.to_3x3()@up.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  q=dc.slerp(du,.42);p.matrix=M.Translation(up.head)@q.to_matrix().to_4x4()@M.Translation(-p.bone.head_local)@p.bone.matrix_local
 U()
# Traverse diagonally toward lower-left in the overhead view. First 15 frames
# hold offscreen then rapidly enter. Low angle follows same root continuously.
def pos(f):
 return vc(f,[(320,(8.1,8.0,0)),(332,(7.2,6.5,0)),(343,(5.8,5.8,0)),(352,(4.3,4.4,0)),(362,(2.5,2.3,0)),(374,(1.6,.15,0)),(388,(.3,-2.5,0)),(404,(-.25,-5.6,0)),(416,(-.7,-7.7,0))],False)
def yaw(f):
 d=pos(f+1)-pos(f-1);return math.atan2(d.x,-d.y)
def heading(f):
 return Q((0,0,1),yaw(f))
def footpath(f,side):
 period=16;offset=332+(0 if side=='l' else 8);st=offset+period*math.floor((f-offset)/period);ph=f-st
 def anchor(g):
  return pos(g+3.5)+heading(g+3.5)@V(((.56 if side=='l' else -.56)*factor,-.04,.26*factor))
 a=anchor(st)
 if ph<8:return a,0,True,st
 u=(ph-7)/9;return a.lerp(anchor(st+period),smooth(u)),.29*math.sin(math.pi*u)**1.35,False,st
anchors={};rows=[]
def pose(f):
 s.frame_set(f);arm['TwoHandGrip']=0.;arm.update_tag()
 for p in arm.pose.bones:
  if p.name not in ('CTRL_Grip_L',) and not any(k in p.name for k in ('C_jaw_','lip_corner_','eye_lid_','brow_mid_')):p.matrix_basis=M.Identity(4)
 U()
 phase=(f-332)*math.tau/16;drive=curve(f,[(332,.15),(342,.32),(351,.70),(362,1),(383,.90),(404,.70)])
 a=yaw(f)+math.radians(curve(f,[(332,23),(343,-9),(352,3),(362,0),(404,0)]));root.rotation_quaternion=Q((0,0,1),a)
 root.location=pos(f)+heading(f)@V((.055*math.sin(phase),0,0));U()
 drop=20+12*drive+6*math.cos(2*phase)
 move(bone('pelvis'),(0,5*drive,-drop));rot(bone('pelvis'),(1,0,0),3+8*drive)
 for j in range(1,6):rot(bone(f'spine_{j:02}'),(1,0,0),1.6+3.0*drive)
 for side,sign in [('l',1),('r',-1)]:set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sign,-.36,.08))
 rot(bone('neck_01'),(1,0,0),-5-8*drive);rot(bone('neck_02'),(1,0,0),-4);rot(bone('head'),(0,0,1),3*math.sin(phase))
 # Right hand positions remain physically reachable, near side not across torso.
 u=bone('upperarm_r');target=u.head+V((-39-3*math.sin(phase),-21+6*math.sin(phase),-34+6*math.cos(phase)))
 arm_to('r',target,u.head+V((-45,4,-31)))
 # Align blade fore-aft, keep hand actual pivot and native Child-Of.
 # Sword native longitudinal Y; projected blade rotates in a bounded arc.
 h=bone('hand_r');sdir=(heading(f)@V((0,-1,.13+.08*math.sin(phase)))).normalized()
 Z=(V((0,0,1))-sdir*sdir.z).normalized();X=sdir.cross(Z).normalized()
 swR=Q(sdir,math.radians(90))@M((X,sdir,Z)).transposed().to_quaternion()
 wr=(arm.matrix_world.to_quaternion().inverted()@swR@K.to_quaternion().inverted()).to_matrix().to_4x4();wr.translation=h.head;h.matrix=wr;U()
 for k,m in fingers.items():
  if '_r_' in k:arm.pose.bones[k].matrix_basis=m
 U()
 u=bone('upperarm_l');target=u.head+V((18,-25-26*math.sin(phase),-28+8*math.cos(phase)))
 arm_to('l',target,u.head+V((45,6,-35)))
 # Left hand half curl, preserve non-T pose and keep fingers together.
 for j in ['index','middle','ring','pinky','thumb']:
  for k in [1,2,3]:
   p=bone(f'{j}_{k:02d}_l');p.rotation_mode='QUATERNION';p.rotation_quaternion=Q((1,0,0),math.radians(16 if j=='thumb' else 28))
 fit_caps()
 fp={}
 for side in 'lr':
  p,lift,stance,idx=footpath(f,side);anch=anchors.get((side,idx)) if stance else None
  gap,c=solvefoot(side,p+V((0,0,lift)),.006+lift,anch)
  if stance and anch is None:anchors[(side,idx)]=c.copy()
  fp[side]={'gap_m':gap,'xy':list(c.xy),'stance':stance,'anchor':idx}
 arm['FaceBrow']=.75;arm['JawOpen']=.12+.24*max(0,math.sin(phase));arm['Smirk']=.20;arm['Blink']=max(0,1-abs(f-380)/2.5)*.85;arm.update_tag();U()
 key(root,f,('location','rotation_quaternion','scale'))
 for p in arm.pose.bones:
  if p.name.startswith(('CTRL_','pelvis_','spine_','neck_','head_','clavicle_','upperarm_','lowerarm_','hand_','foot_','index_','middle_','ring_','pinky_','thumb_','metacarpal_')):
   p.rotation_mode='QUATERNION';key(p,f,('location','rotation_quaternion','scale'))
 for k in ('FaceBrow','JawOpen','Smirk','Blink','TwoHandGrip'):arm.keyframe_insert(data_path='["'+k+'"]',frame=f)
 return fp
# Each hard cut has a distinct marker. The dialogue whip is one moving camera.
def camera(name,f,lens):
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);s.collection.objects.link(o);d.lens=lens;d.clip_start=.025;d.clip_end=250;d.sensor_width=36
 m=s.timeline_markers.new(name,frame=f);m.camera=o;return o
cA=camera('S1A high approach',332,31);cB=camera('S1B low tracking',363,39);cC=camera('S1C tilt / orbit / whip',405,65)
mask_data={int(x['file'][2:6]):x for x in map(json.loads,(W/'witness/source_masks.jsonl').read_text().splitlines())}
def source_box(f):
 p=max(mask_data[f]['instances'],key=lambda x:x['n'],default=None);return p['bbox'] if p else None
def setcam(cam,f,loc,target,lens,focus=None):
 cam.location=loc;aim(cam,target);cam.data.lens=lens
 if focus:cam.data.dof.use_dof=True;cam.data.dof.focus_distance=focus;cam.data.dof.aperture_fstop=4.0
 U()
 key(cam,f,('location','rotation_euler'));cam.data.keyframe_insert('lens',frame=f)
 if focus:cam.data.dof.keyframe_insert('focus_distance',frame=f)
# Measure bounding box of deformed vertices, adjust camera horizontally/vertically
# for the same framing with native geometry. The early far approach stays free.
def adjust_cam(cam,pts,tu,tv,tw,th=None,iterations=4):
 for _ in range(iterations):
  b=pbox(cam,pts);w=b[2]-b[0];h=b[3]-b[1];u=(b[0]+b[2])/2;v=(b[1]+b[3])/2
  # Size adjustment is focal length only, bounded (never a 2D resize).
  ratio=tw/max(.04,w)
  cam.data.lens=max(20,min(100,cam.data.lens*max(.80,min(1.22,ratio))))
  # Shift optical axis in camera space. Projected y uses top-down convention.
  z=max(.8,(sum(pts,V())/len(pts)-cam.location).dot(cam.rotation_euler.to_quaternion()@V((0,0,-1))))
  k=z*36/cam.data.lens
  q=cam.rotation_euler.to_quaternion();cam.location+=q@V(((u-tu)*k,-(v-tv)*k*9/16,0));U()
 return pbox(cam,pts)
# Titan motion and geometry camera; source masks at a few anchors are used as
# targets but never as image inputs. Avoid noisy per-frame camera jitter.
target_A=[(332,(1.16,.25,.12)),(343,(.96,.25,.13)),(347,(.805,.28,.17)),(352,(.805,.225,.19)),(357,(.79,.305,.26)),(360,(.515,.625,.53)),(362,(.5,.57,.95))]
target_B=[(363,(.55,.55,.58)),(367,(.56,.52,.70)),(377,(.53,.5,.85)),(387,(.525,.50,.88)),(397,(.59,.52,.82)),(404,(.605,.53,.73))]
for f in range(332,405):
 fp=pose(f);pts=[p for o in body for p in verts(o)[::12]]
 p=pos(f);cm=cA if f<363 else cB
 if f<363:
  # Approaching high-view: fixed arena baseline, then genuine push toward actor.
  loc=vc(f,[(332,(1,-1.8,16)),(347,(1,-1.5,14)),(357,(2.4,-1.1,10.4)),(362,(2.9,-.6,6.4))])
  tar=vc(f,[(332,(.2,1.3,0)),(347,(.6,1.6,0)),(357,(2.0,2.0,.9)),(362,(2.5,2.3,1.7))])
  lens=31
  setcam(cm,f,loc,tar,lens)
  t=vc(f,target_A)
  if f>=347:adjust_cam(cm,pts,*t,iterations=5)
 else:
  loc=p+V((2.15,-5.7,1.04));tar=p+V((-.13,0,2.35));setcam(cm,f,loc,tar,42)
  t=vc(f,target_B);adjust_cam(cm,pts,*t,iterations=6)
 key(cm,f,('location','rotation_euler'));cm.data.keyframe_insert('lens',frame=f)
 s.camera=cm
 # Real steel triangles versus native body (no invisible placeholder).
 bts=[bvh(o) for o in body];st=[bvh(o) for o in steel]
 hits=sum(len(x.overlap(y)) for x in st for y in bts)
 ground=min(v.z for o in steel for v in verts(o))
 rows.append({'f':f,'camera':cm.name,'body_projection':pbox(cm,pts),'feet':fp,'steel_body_pairs':hits,'steel_lowest_z':ground,'lens':cm.data.lens,'root':list(root.location)})
 if f%10==2:print('BOSS',json.dumps(rows[-1]),flush=True)
# Animate PMX visibility at actual boundaries; retain importer-hidden helpers.
visible_pmx=[o for v in meshes.values() for o in v]+propmeshes
for o in visible_pmx:
 o.hide_render=True;o.keyframe_insert('hide_render',frame=332);o.keyframe_insert('hide_render',frame=404)
 o.hide_render=False;o.keyframe_insert('hide_render',frame=405)
for o in body+all_sword:
 o.hide_render=False;o.keyframe_insert('hide_render',frame=332);o.keyframe_insert('hide_render',frame=404)
 o.hide_render=True;o.keyframe_insert('hide_render',frame=405)
# Keep Eldreda and pole in the background but the visible primary actors are
# small and middle. End the camera pan with the middle figure exiting screen right.
def mesh_primary(k):return max(meshes[k],key=lambda o:len(o.data.vertices))
# Key gesture and shape-key performance already exists in source; add hair lag
# via low-amplitude rotation on the physical hair-chain bones where named.
hair=[]
for k in ('dracaene','lindverne'):
 for p in pa[k].pose.bones:
  n=p.name.lower()
  if ('hair' in n or '髪' in n or '发' in n) and not any(t in n for t in ('ik','end','tip','ctrl')):
   if len(hair)<24:hair.append((k,p,p.rotation_quaternion.copy()))
def pmxheight(k):
 return max(p.z for p in verts(mesh_primary(k)))-min(p.z for p in verts(mesh_primary(k)))
# Real local scene coordinates from the official PMX rig (not screen stickers).
for f in range(405,487):
 s.frame_set(f);U()
 A=pmx['dracaene'].matrix_world.translation.copy();B=pmx['lindverne'].matrix_world.translation.copy()
 # Low two-person opening then tilt to upper-body, small actor foreground.
 if f<=418:
  loc=vc(f,[(405,(.01,-2.05,.48)),(411,(-.10,-1.75,1.00)),(418,(-.47,-1.78,1.35))])
  tar=vc(f,[(405,(.05,.20,.47)),(411,(-.06,.13,.92)),(418,(-.23,.13,1.31))])
  lens=curve(f,[(405,58),(411,62),(418,69)])
 elif f<=441:
  loc=vc(f,[(418,(-.47,-1.78,1.35)),(427,(-.83,-1.76,1.41)),(441,(-1.15,-1.49,1.43))])
  tar=vc(f,[(418,(-.23,.13,1.31)),(427,(-.24,.10,1.35)),(441,(-.30,.12,1.30))]);lens=curve(f,[(418,69),(427,75),(441,75)])
 elif f<=457:
  # Whip around the pair, not a spurious hard cut at the scene-score spikes.
  loc=vc(f,[(441,(-1.15,-1.49,1.43)),(449,(.08,-1.87,1.41)),(457,(.82,-1.67,1.42))])
  tar=vc(f,[(441,(-.30,.12,1.30)),(449,(.05,.17,1.31)),(457,(.27,.32,1.30))])
  lens=curve(f,[(441,75),(449,66),(457,69)])
 else:
  loc=vc(f,[(457,(.82,-1.67,1.42)),(472,(.68,-1.70,1.41)),(479,(.47,-1.68,1.39)),(486,(.43,-1.80,1.31))])
  tar=vc(f,[(457,(.27,.32,1.30)),(472,(.25,.31,1.30)),(479,(.10,.23,1.31)),(486,(-.72,.22,1.26))])
  lens=curve(f,[(457,69),(472,70),(479,68),(486,61)])
 # Hair secondary movement staggered; real rig rotations, no texture animation.
 for i,(k,p,basis) in enumerate(hair):
  p.rotation_mode='QUATERNION';p.rotation_quaternion=basis@Q((0,0,1),math.radians((4+2*(i%3))*math.sin((f-405)*.18+i*.37)));p.keyframe_insert('rotation_quaternion',frame=f)
 U();setcam(cC,f,loc,tar,lens,(tar-loc).length);s.camera=cC
 k='dracaene' if f<449 else 'lindverne'
 pts=verts(mesh_primary(k))[::6]
 # Camera motion is deliberately smooth; no silhouette-driven framewise jumps.
 rows.append({'f':f,'camera':cC.name,'subject':k,'body_projection':pbox(cC,pts),'lens':cC.data.lens,'prop_constraint':con.type})
 if f%12==9:print('DIALOGUE',json.dumps(rows[-1]),flush=True)
# Set all hide keys as discrete and preserve native source facial/pose key curves.
for o in visible_pmx+body+all_sword:
 if o.animation_data and o.animation_data.action:
  for fc in o.animation_data.action.fcurves:
   if fc.data_path=='hide_render':
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
for o in (root,arm,cA,cB,cC):
 if o.animation_data and o.animation_data.action:
  for fc in o.animation_data.action.fcurves:
   for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_start=332;s.frame_end=486;s.render.fps=30;s.render.fps_base=1
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=12;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
s.render.filepath=str(W/'render/f_');s.render.use_sequencer=False;s.use_nodes=False
s.frame_set(332);s.camera=cA;U()
bpy.context.preferences.filepaths.save_version=0
out=W/'SEG1-R10-linked.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out))
(W/'witness/build.json').write_text(json.dumps({'input_sha256':input_sha,'source_range':[332,486],'markers':[332,363,405],'link_overrides':len(over),'height_ratio':2.30,'height_small':hh,'titan_rest_height':th*factor,'sword_tint_errors':tint_errors,'hair_bones':[(k,p.name) for k,p,_ in hair],'foot_ids':feet,'rows':rows},indent=2))
print('SAVED',out,flush=True)

