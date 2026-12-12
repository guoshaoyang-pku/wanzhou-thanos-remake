import bpy, math, json, pathlib, re
from mathutils import Vector, Matrix, Quaternion
from math import radians as rad
from collections import defaultdict
W=pathlib.Path(__file__).resolve().parent.parent
ASSETS=W.parent/'assets'
import bmesh, numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
bpy.ops.import_scene.gltf(filepath=str(ASSETS/'character/scene.gltf'))
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
body=[o for o in bpy.data.objects if o.type=='MESH' and o.vertex_groups]
body.sort(key=lambda x:x.name)
for o,n in zip(body,['TITAN.body','TITAN.gauntlet','TITAN.gems','TITAN.face','TITAN.helmet']):
 o.name=n
 o.data.name=n
 for m in o.modifiers:
  if m.type=='ARMATURE':m.use_deform_preserve_volume=True
helmet=body[-1];helmet.hide_render=True;helmet.hide_set(True)
arm.name='TITAN_RIG'
# Asset is 21.35 Blender units tall; retain native rig/rest transforms, scale top-level hierarchy uniformly.
def empty(name,loc=(0,0,0)):
 o=bpy.data.objects.new(name,None);scene.collection.objects.link(o);o.location=loc;return o
root=empty('TITAN_ROOT')
orig=set(bpy.data.objects)-{root}
for o in orig:
 if o.parent is None:
  mw=o.matrix_world.copy();o.parent=root;o.matrix_world=mw
root.scale=(3.6/21.3494,)*3
bpy.context.view_layer.update()
# Original body geometry, native groups. Explicit UV-based shell extraction and left mirror.
o=body[0];m=o.data
# Story continuity hard invariant: there must be no Infinity Gauntlet or gem mesh in any delivered pose.
# The two source meshes are known exactly from the import, not merely hidden by a render flag.
removed=[]
for g in body[1:3]:
 mesh=g.data;removed.append((g.name,len(mesh.vertices)))
 bpy.data.objects.remove(g,do_unlink=True)
 if mesh.users==0:bpy.data.meshes.remove(mesh)
# Remove gauntlet-only material/texture datablocks when unused. Keep original archive unchanged.
for mat in list(bpy.data.materials):
 if mat.name.startswith('Material.003') and mat.users==0:bpy.data.materials.remove(mat)
for im in list(bpy.data.images):
 if im.name.startswith('Material.003_') and im.users==0:bpy.data.images.remove(im)
assert not any(o.name in ('TITAN.gauntlet','TITAN.gems') for o in bpy.data.objects)
assert not any(m.name in ('TITAN.gauntlet','TITAN.gems') for m in bpy.data.meshes)
print('REMOVED_GAUNTLET_MESHES',removed,flush=True)
def prefix(n):
 return next(p.name for p in arm.data.bones if p.name.startswith(n+'_'))
def vg(obj,n):return obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)
def extract(name,face_ids,source=o):
 cp=source.copy();cp.data=source.data.copy();scene.collection.objects.link(cp);cp.name=name;cp.data.name=name
 bm=bmesh.new();bm.from_mesh(cp.data);bm.faces.ensure_lookup_table()
 bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in face_ids],context='FACES')
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bm.to_mesh(cp.data);bm.free();return cp
# Weld by position only for source-component discovery, not UV destruction.
parent=list(range(len(m.vertices)));key={}
def find(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
def union(i,j):parent[find(j)]=find(i)
for v in m.vertices:
 k=tuple(round(x,3) for x in v.co)
 if k in key:union(v.index,key[k])
 else:key[k]=v.index
for e in m.edges:union(*e.vertices)
comp=defaultdict(list)
for i in range(len(parent)):comp[find(i)].append(i)
rv=set(next(vv for vv in comp.values() if len(vv)==1420))
right_faces={p.index for p in m.polygons if all(i in rv for i in p.vertices)}
left=extract('TITAN.left_bare_forearm',right_faces)
# Mirror the complete right hand and wrist cuff, map groups by native prefixes.
def mirror_name(n):
 for x in ('clavicle','upperarm','lowerarm','hand','weapon','index','middle','ring','pinky','thumb'):
  if n.startswith(x+'_'):
   if '_r_' in n:
    k=n.split('_r_')[0]+'_l'
    return next((b.name for b in arm.data.bones if b.name.startswith(k+'_')),n)
 return n
maps={g.index:vg(left,mirror_name(g.name)).index for g in list(left.vertex_groups)}
r=arm.data.bones[prefix('hand_r')].head_local;l=arm.data.bones[prefix('hand_l')].head_local
delta=l-Vector((-r.x,r.y,r.z))
saved=[[(maps[g.group],float(g.weight)) for g in v.groups] for v in left.data.vertices]
allids=list(range(len(left.data.vertices)))
for g in left.vertex_groups:g.remove(allids)
for v,w in zip(left.data.vertices,saved):
 v.co.x=-v.co.x;v.co+=delta
 for g,x in w:left.vertex_groups[g].add([v.index],x,'ADD')
bad=sum(g.weight for v in left.data.vertices for g in v.groups if '_r_' in left.vertex_groups[g.group].name)
print('MIRROR_RIGHT_WEIGHT',bad,'TOTAL',len(allids),'NONUNIT',sum(abs(sum(g.weight for g in v.groups)-1)>.001 for v in left.data.vertices),flush=True)
bm=bmesh.new();bm.from_mesh(left.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(left.data);bm.free()
# Gold mask sampled at native texture UV; shell selection grouped into left/right shoulder and chest.
im=bpy.data.images['Material.001_baseColor.png'];arr=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(arr);arr=arr.reshape(im.size[1],im.size[0],4)
uv=m.uv_layers.active.data;gold=set();skinbody=set();regions={'Chest':set(),'Abdomen':set(),'L':set(),'R':set()}
for p in m.polygons:
 pos=o.matrix_world@p.center;x,y,z=pos
 u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
 r,g,b=arr[int(v%1*(im.size[1]-1)),int(u%1*(im.size[0]-1)),:3]
 if b>r*1.12 and b>g*1.1:skinbody.add(p.index)
 if r>g*1.08 and g>b*1.09 and r>.08:
  gold.add(p.index)
  if 2.66<z<3.30 and .38<abs(x)<.94:regions['L' if x>0 else 'R'].add(p.index)
  elif 2.12<z<3.27 and abs(x)<.59 and y<.43:regions['Chest' if z>=2.57 else 'Abdomen'].add(p.index)
# Welded face adjacency on original geometry. Morphological close and connected component filtering.
vfaces=defaultdict(set)
for poly in m.polygons:
 for i in poly.vertices:vfaces[tuple(round(x,3) for x in m.vertices[i].co)].add(poly.index)
fadj=[set() for _ in m.polygons]
for fi in vfaces.values():
 for i in fi:fadj[i].update(fi-{i})
allsel=set()
for k,ids in regions.items():
 # fill near-gold dark facets; only within anatomically continuous plate region
 def allowed(i):
  x,y,z=o.matrix_world@m.polygons[i].center
  if k=='Chest':return 2.53<z<3.29 and abs(x)<.61 and y<.46
  if k=='Abdomen':return 2.08<z<2.60 and abs(x)<.52 and y<.45
  sg=1 if k=='L' else -1
  return 2.62<z<3.35 and .34<sg*x<.96
 for _ in range(2):
  add={j for i in ids for j in fadj[i] if allowed(j) and len(fadj[j]&ids)>=3}
  ids|=add
 ids-=allsel
 components=[];todo=set(ids)
 while todo:
  node=todo.pop();stack=[node];out={node}
  while stack:
   for j in fadj[stack.pop()]&todo:todo.remove(j);out.add(j);stack.append(j)
  components.append(out)
 # discard detached tiny gold facets; single main region plus large attached pieces
 print('SHELL_COMPONENTS',k,sorted(map(len,components),reverse=True),flush=True)
 ids=(max(components,key=len) if k in ('L','R') else set().union(*(c for c in components if len(c)>=45))) if components else set()
 regions[k]=ids;allsel|=ids
# Create material slots for darker purple skin and less shiny gold.
base=o.data.materials[0]
def tint_material(mat,name,mul,rough_floor=None):
 mat=mat.copy();mat.name=name;nt=mat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 bc=bs.inputs['Base Color'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(*mul,1)
 if bc.is_linked:nt.links.new(bc.links[0].from_socket,mix.inputs[1])
 else:mix.inputs[1].default_value=bc.default_value
 nt.links.new(mix.outputs[0],bc)
 if rough_floor:
  ri=bs.inputs['Roughness'];ma=nt.nodes.new('ShaderNodeMath');ma.operation='MAXIMUM';ma.inputs[1].default_value=rough_floor
  if ri.is_linked:nt.links.new(ri.links[0].from_socket,ma.inputs[0])
  else:ma.inputs[0].default_value=ri.default_value
  nt.links.new(ma.outputs[0],ri)
 return mat
skinbodymat=tint_material(base,'TITAN dark violet skin',(.73,.40,.66),.53)
goldmat=tint_material(base,'TITAN brushed bronze',(.80,.72,.57),.49)
gb=next(n for n in goldmat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');gb.inputs['Anisotropic'].default_value=.25
for obj in (o,left):
 obj.data.materials.append(skinbodymat);obj.data.materials.append(goldmat)
# mirror retains original UV but face indices change; sample again.
def recolor(obj):
 uv=obj.data.uv_layers.active.data
 for p in obj.data.polygons:
  u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
  r,g,b=arr[int(v%1*(im.size[1]-1)),int(u%1*(im.size[0]-1)),:3]
  if b>r*1.12 and b>g*1.1:p.material_index=1
  elif r>g*1.08 and g>b*1.09 and r>.08:p.material_index=2
recolor(o);recolor(left)
# Build rigid shell face patches. Gold selections cover actual mesh, not procedural replacement.
# Preserve an underlying nonmetal liner, lowered beneath each shell; no removed seam vertices.
shells={}
liner=tint_material(base,'TITAN armor underlayer',(.33,.28,.34),.78)
o.data.materials.append(liner)
for k,ids in regions.items():
 if not ids:continue
 sh=extract('TITAN.shell.'+k,ids);shells[k]=sh
 for p in sh.data.polygons:p.material_index=2
 # Rigid shell thickness, outer surface unchanged; 8mm at the adopted scene scale.
 so=sh.modifiers.new('Rigid plate thickness','SOLIDIFY');so.thickness=.5;so.offset=-1
 for i in ids:o.data.polygons[i].material_index=3
def inset_coherent(obj,ids,depth):
 mm=obj.data;used=defaultdict(set)
 for f in mm.polygons:
  for i in f.vertices:used[i].add(f.index)
 cl=defaultdict(list)
 for v in mm.vertices:cl[tuple(round(x,3) for x in v.co)].append(v.index)
 for vv in cl.values():
  faces=set().union(*(used[i] for i in vv))
  if not faces:continue
  ratio=len(faces&ids)/len(faces)
  if ratio<=0:continue
  normal=sum((mm.vertices[i].normal for i in vv),Vector())
  if normal.length<1e-7:continue
  normal.normalize()
  for i in vv:mm.vertices[i].co-=normal*(depth*ratio**1.5)
# Cuff patches: separate hard forearm armor from deforming palm; source plate remains as dark recessed underlayer.
# Store their geometry in same rig and keep weight groups independent.
cuffs={}
for side,ob in [('r',o),('l',left)]:
 ids=set();sg=-1 if side=='r' else 1
 for f in ob.data.polygons:
  x,y,z=ob.matrix_world@f.center
  if sg*x>.68 and 1.98<z<2.48 and f.material_index in (0,2):
   if side=='r' and f.index not in right_faces:continue
   ids.add(f.index)
 if ids:
  cp=extract('TITAN.cuff.'+side.upper(),ids,ob);cuffs[side.upper()]=cp
  # preserve source gold/dark material slots
  if len(ob.data.materials)<4:ob.data.materials.append(liner)
  for i in ids:ob.data.polygons[i].material_index=3
  inset_coherent(ob,ids,.8)
sel=set().union(*regions.values())
extra=set()
for f in m.polygons:
 x,y,z=o.matrix_world@f.center
 if 2.62<z<3.35 and .34<abs(x)<1.02 and f.material_index==2:extra.add(f.index)
for i in extra:o.data.polygons[i].material_index=3
inset_coherent(o,sel|extra,1.4)
# Extend shoulder width by 15% locally, arm thickness by 10% normal to joint segments.
for obj in (o,left,*shells.values()):
 for v in obj.data.vertices:
  p=obj.matrix_world@v.co;x,y,z=p
  if 2.7<z<3.33 and .25<abs(x)<.95:
   k=min(1,(abs(x)-.25)/.35,(z-2.7)/.18);v.co.x*=1+.15*max(0,k)
for ob in (o,*shells.values()):
 for v in ob.data.vertices:
  x,y,z=ob.matrix_world@v.co
  if 2.19<z<2.85 and abs(x)>.49:
   side='l' if x>0 else 'r'
   u=arm.data.bones[prefix('upperarm_'+side)].head_local;el=arm.data.bones[prefix('lowerarm_'+side)].head_local
   ax=el-u;t=(v.co-u).dot(ax)/ax.length_squared
   if 0<t<1:v.co+=(v.co-(u+ax*t))*(.10*math.sin(math.pi*t))
# soft body shoulder weight smoothing (not rigid shell)
groups=[];cl=defaultdict(list)
for v in m.vertices:cl[tuple(round(x,3) for x in v.co)].append(v.index)
groups=list(cl.values());idx={i:k for k,vv in enumerate(groups) for i in vv};adj=[set() for _ in groups]
for e in m.edges:
 i,j=map(idx.get,e.vertices)
 if i!=j:adj[i].add(j);adj[j].add(i)
weights=[];region=[]
for vv in groups:
 p=o.matrix_world@m.vertices[vv[0]].co
 w=defaultdict(float)
 for i in vv:
  for g in m.vertices[i].groups:w[g.group]+=g.weight/len(vv)
 weights.append(dict(w));region.append(.27<abs(p.x)<.98 and 2.05<p.z<3.34)
original=[w.copy() for w in weights]
for _ in range(12):
 result=[]
 for k,w in enumerate(weights):
  if not region[k] or not adj[k]:result.append(w);continue
  z=defaultdict(float)
  for g,x in w.items():z[g]+=.25*x
  for j in adj[k]:
   for g,x in weights[j].items():z[g]+=.67*x/len(adj[k])
  for g,x in original[k].items():z[g]+=.08*x
  result.append(dict(z))
 weights=result
repair_ids=[i for k,vv in enumerate(groups) if region[k] for i in vv]
for g in o.vertex_groups:g.remove(repair_ids)
for k,vv in enumerate(groups):
 if not region[k]:continue
 w={g:x for g,x in weights[k].items() if x>.001};total=sum(w.values())
 for g,x in w.items():o.vertex_groups[g].add(vv,x/total,'REPLACE')
print('BODY_WEIGHT_NONUNIT',sum(abs(sum(g.weight for g in v.groups)-1)>.002 for v in m.vertices),flush=True)
mask=o.vertex_groups.new(name='QA_ShoulderCorrective')
for v in m.vertices:
 p=o.matrix_world@v.co
 if .27<abs(p.x)<1.03 and 2.0<p.z<3.36:
  w=min(1,(abs(p.x)-.27)/.08,(1.03-abs(p.x))/.08,(p.z-2)/.10,(3.36-p.z)/.10)
  mask.add([v.index],w,'REPLACE')
cs=o.modifiers.new('Soft shoulder corrective','CORRECTIVE_SMOOTH');cs.factor=.75;cs.iterations=14;cs.vertex_group=mask.name;cs.rest_source='ORCO'
print('SHELL_FACES', {k:len(v) for k,v in regions.items()},'MIRROR_VERTS',len(left.data.vertices),flush=True)
# Separate main facial skin material from eyes and teeth using weighted surface connectivity.
fo=body[3];fm=fo.data
skinmat=fm.materials[0].copy();skinmat.name='TITAN Skin • warmer purple';fm.materials.append(skinmat)
# main head surface connected by coincident vertices / edges
parents=list(range(len(fm.vertices)));lookup={}
def find(i):
 while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
 return i
def join(i,j):parents[find(j)]=find(i)
for v in fm.vertices:
 key=tuple(round(x,3) for x in v.co)
 if key in lookup:join(v.index,lookup[key])
 else:lookup[key]=v.index
for e in fm.edges:join(*e.vertices)
parts=defaultdict(list)
for v in fm.vertices:parts[find(v.index)].append(v.index)
skin=set(max(parts.values(),key=len))
for f in fm.polygons:
 if all(i in skin for i in f.vertices):f.material_index=1
nt=skinmat.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
bc=bs.inputs['Base Color'];mix=nt.nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[2].default_value=(.70,.38,.66,1)
if bc.is_linked:nt.links.new(bc.links[0].from_socket,mix.inputs[1])
else:mix.inputs[1].default_value=bc.default_value
nt.links.new(mix.outputs[0],bc)
bs.inputs['Subsurface Weight'].default_value=.08
bs.inputs['Subsurface Scale'].default_value=.025
# no global change to eyes/teeth
# Weld source position duplicates after applying coherent deformation. UV remains a corner attribute.
def weld(obj,tol=.001):
 mm=obj.data;before=len(mm.vertices)
 bm=bmesh.new();bm.from_mesh(mm);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=tol)
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mm);bm.free();mm.update()
 print('WELD',obj.name,before,len(mm.vertices),flush=True)
for ob in (o,left,*shells.values(),*cuffs.values()):weld(ob)
# Prefix map, preserving original weighted joint names.
def bone(prefix):
 return next(p for p in arm.pose.bones if p.name.startswith(prefix+'_') or p.name==prefix)
def eb(prefix):
 return arm.data.edit_bones[bone_names[prefix]]
names=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head','C_jaw']
for side in 'lr':
 names += [f'{a}_{side}' for a in ('clavicle','upperarm','lowerarm','hand','weapon','thigh','calf','foot','ball')]
bone_names={n:bone(n).name for n in names}
# IK bones use original joint centers. Change leg rest axes only, no joint centers / weights.
bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
for side in 'lr':
 th,ca,fo=[eb(f'{a}_{side}') for a in ('thigh','calf','foot')]
 th.tail=ca.head.copy();ca.tail=fo.head.copy()
 # consistent bend plane: projected original knee-to-ankle direction
 axis=(ca.head-th.head).cross(fo.head-ca.head)
 if axis.length<.001:axis=Vector((1,0,0))
 th.align_roll(axis);ca.align_roll(axis)
 ca.use_connect=True
 for label,point in [('Foot_IK',fo.head.copy()),('Knee_Pole',ca.head.copy()+Vector((0,-80,0)))]:
  b=arm.data.edit_bones.new(f'CTRL_{label}.{side.upper()}')
  b.head=point;b.tail=point+Vector((0,0,8));b.use_deform=False
  b.parent=None
# For left-hand following, use two real joint-to-joint rest axes; right arm unchanged.
u,l,h=[eb(a+'_l') for a in ('upperarm','lowerarm','hand')]
u.tail=l.head.copy();l.tail=h.head.copy();l.use_connect=True
ax=(l.head-u.head).cross(h.head-l.head)
if ax.length>.001:u.align_roll(ax);l.align_roll(ax)
b=arm.data.edit_bones.new('CTRL_Grip_L');b.head=h.head.copy();b.tail=b.head+Vector((0,0,8));b.use_deform=False;b.parent=eb('hand_r')
for k in shells:
 par=eb('spine_05') if k=='Chest' else (eb('spine_03') if k=='Abdomen' else eb('clavicle_'+k.lower()))
 pivot=eb('upperarm_'+k.lower()).head if k in ('L','R') else par.head
 b=arm.data.edit_bones.new('CTRL_Armor.'+k);b.head=pivot.copy();b.tail=pivot+(par.tail-par.head);b.roll=par.roll;b.parent=par;b.use_deform=True
for k in cuffs:
 par=eb('lowerarm_'+k.lower());b=arm.data.edit_bones.new('CTRL_Cuff.'+k);b.head=par.head.copy();b.tail=par.tail.copy();b.roll=par.roll;b.parent=par;b.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
for k,obj in {**shells,**{('Cuff'+k):v for k,v in cuffs.items()}}.items():
 obj.vertex_groups.clear()
 name='CTRL_Cuff.'+k[-1] if k.startswith('Cuff') else 'CTRL_Armor.'+k
 vg(obj,name).add(list(range(len(obj.data.vertices))),1,'REPLACE')
bpy.context.view_layer.update()
# Non-stretch two-bone IK with explicit pole. Calibrate pole offset against rest knee.
ik={}
for side in 'lr':
 ca=bone('calf_'+side);c=ca.constraints.new('IK');c.name='Foot IK (2 bone, no stretch)'
 c.target=arm;c.subtarget='CTRL_Foot_IK.'+side.upper()
 c.pole_target=arm;c.pole_subtarget='CTRL_Knee_Pole.'+side.upper();c.chain_count=2;c.use_stretch=False
 c.influence=1
 for p in (bone('thigh_'+side),ca):p.ik_stretch=0
 target=ca.bone.head_local.copy()
 best=None
 for i in range(72):
  c.pole_angle=-math.pi+2*math.pi*i/72
  bpy.context.view_layer.update()
  e=(ca.head-target).length
  if best is None or e<best[0]:best=(e,c.pole_angle)
 c.pole_angle=best[1];ik[side]=c
 bpy.context.view_layer.update()
 print('IK_CAL',side,best,flush=True)
# Face sliders are bone drivers; rotation axes transformed from the armature X axis into bone local.
arm['JawOpen']=0.;arm['Blink']=0.;arm['Smirk']=0.;arm['FaceBrow']=0.
for n in ('JawOpen','Blink','Smirk','FaceBrow'):
 arm.id_properties_ui(n).update(min=0,max=1,soft_min=0,soft_max=1)
def driver(p,channel,i,prop,coef):
 f=p.driver_add(channel,i);d=f.driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=arm;v.targets[0].data_path='["'+prop+'"]';d.expression=f'v*({coef:.9f})'
def loc_driver(p,prop,xyz):
 v=p.bone.matrix_local.to_3x3().inverted()@Vector(xyz)
 for i,c in enumerate(v):driver(p,'location',i,prop,c)
jaw=bone('C_jaw');jaw.rotation_mode='XYZ'
axis=jaw.bone.matrix_local.to_3x3().inverted()@Vector((1,0,0))
for i,c in enumerate(axis):driver(jaw,'rotation_euler',i,'JawOpen',c*rad(14))
for s in 'LR':
 for p in arm.pose.bones:
  if p.name.startswith(s+'_eye_lid_upper_mid_'):loc_driver(p,'Blink',(0,0,-.48))
  if p.name.startswith(s+'_eye_lid_lower_mid_'):loc_driver(p,'Blink',(0,0,.20))
  if p.name.startswith(s+'_lip_corner_'):loc_driver(p,'Smirk',((.36 if s=='L' else -.36),.06,.82 if s=='R' else .29))
  if p.name.startswith(s+'_brow_mid_'):loc_driver(p,'FaceBrow',(0,-.13,-.23))
# Preserve full sword parts and textures. World-bake all sword meshes into a handle-centered local space.
pre=set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ASSETS/'sword/scene.gltf'))
bpy.context.view_layer.update()
added=set(bpy.data.objects)-pre
sword_mesh=[o for o in added if o.type=='MESH']
sword=empty('TITAN_SWORD_GRIP')
grip=Vector((0,0,8.16));factor=3.8/529.75
for o in sword_mesh:
 mw=o.matrix_world.copy()
 o.parent=sword;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4)
 o.data.transform(Matrix.Scale(factor,4)@Matrix.Translation(-grip)@mw)
 for v in o.data.vertices:
  y=v.co.y;v.co.y=y*1.65 if abs(y)<.16 else y+math.copysign(.104,y)
for o in added:
 if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True)
sword['GripMode']=0 # right=0; two-hand =1
arm['TwoHandGrip']=0.
arm.id_properties_ui('TwoHandGrip').update(min=0,max=1)
# Parent-independent sword control: Child Of to actual right hand. On attach, calibrate inverse.
co=sword.constraints.new('CHILD_OF');co.name='Right hand / grip center';co.target=arm;co.subtarget=bone('hand_r').name;co.influence=0
# Left wrist follow in same armature, avoids object dependency cycle.
lc=bone('lowerarm_l').constraints.new('IK');lc.name='Two hand IK';lc.target=arm;lc.subtarget='CTRL_Grip_L';lc.chain_count=2;lc.use_stretch=False;lc.influence=0
hc=bone('hand_l').constraints.new('COPY_ROTATION');hc.name='Two hand wrist';hc.target=arm;hc.subtarget='CTRL_Grip_L';hc.target_space='POSE';hc.owner_space='POSE';hc.influence=0
for c in (lc,hc):
 fc=c.driver_add('influence');dr=fc.driver;dr.type='SCRIPTED';v=dr.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=arm;v.targets[0].data_path='["TwoHandGrip"]';dr.expression='v'
# Use world matrices for pose setting; armature local space is canonical.
def update():bpy.context.view_layer.update()
def rot(p,axis,degrees):
 p.rotation_mode='QUATERNION'
 a=p.bone.matrix_local.to_3x3().inverted()@Vector(axis)
 p.rotation_quaternion=Quaternion(a,rad(degrees));update()
def move(p,xyz):
 p.location=p.bone.matrix_local.to_3x3().inverted()@Vector(xyz);update()
def set_dir(p,child,direction):
 old=child.head-p.head;direction=Vector(direction)
 if old.length<1e-6 or direction.length<1e-6:return
 delta=old.normalized().rotation_difference(direction.normalized())
 m=p.matrix.copy();p.matrix=Matrix.Translation(p.head)@delta.to_matrix().to_4x4()@Matrix.Translation(-p.head)@m;update()
def arm_to(side,target,pole):
 u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
 a=u.head.copy();q=Vector(target);d=q-a;L1=(l.head-a).length;L2=(h.head-l.head).length
 n=d.normalized();D=min(d.length,L1+L2-.01);D=max(D,abs(L1-L2)+.01)
 pp=Vector(pole)-a;perp=pp-n*pp.dot(n)
 if perp.length<.001:perp=Vector((0,1,0))-n*n.y
 perp.normalize();x=(L1*L1-L2*L2+D*D)/(2*D);y=math.sqrt(max(0,L1*L1-x*x));el=a+n*x+perp*y
 set_dir(u,l,el-a);set_dir(l,h,a+n*D-l.head)
 return (h.head-q).length
# Palm center approximated by hand+weapon bone positions; orient local sword Y along grip axis.
# Grip plane in hand-local rest space. A along index-to-pinky span, B along palm length, N points inward.
handmesh={'r':body[0],'l':left}
handlocal={}
def grip_setup(side):
 h=bone('hand_'+side);get=lambda n:bone(n+'_'+side)
 hp=h.bone.head_local;ix=get('index_01').bone.head_local;pk=get('pinky_01').bone.head_local;mi=get('middle_01').bone.head_local
 A=(ix-pk).normalized();B=mi-hp;B=(B-A*B.dot(A)).normalized();C=A.cross(B).normalized();N=C*(1 if side=='r' else -1)
 # choose palm contact using rest palm vertices in metacarpal/hand groups
 obj=handmesh[side];pts=[]
 for v in obj.data.vertices:
  gs=[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups]
  if sum(w for n,w in gs if n.startswith('hand_'+side+'_') or ('metacarpal_'+side+'_') in n)>.65:
   p=obj.matrix_world@v.co;p=arm.matrix_world.inverted()@p-hp
   pts.append((p.dot(A),p.dot(B),p.dot(N)))
 # A midpoint of finger span, B just proximal to MCP, N inner palm surface plus handle radius.
 ps=np.array(pts);amid=float((np.quantile(ps[:,0],.2)+np.quantile(ps[:,0],.8))/2)
 bmid=(mi-hp).dot(B)-1.0
 window=ps[(abs(ps[:,1]-bmid)<4.5)&(abs(ps[:,0]-amid)<6)]
 if not len(window):window=ps
 surf=float(np.quantile(window[:,2],.85))
 center=hp+A*amid+B*bmid+N*(surf+(2.3 if side=='r' else 1.90))
 handlocal[side]=(h.bone.matrix_local.inverted()@center, A,B,C,N)
 print('GRIP_REST',side,'palm',len(pts),'coord',amid,bmid,surf,'center',tuple(center),flush=True)
for side in 'rl':grip_setup(side)
def palm(side):
 h=bone('hand_'+side);return arm.matrix_world@h.matrix@handlocal[side][0]
def orient_hand(side,axis_world):
 h=bone('hand_'+side);_,A,B,C,N=handlocal[side]
 A0=h.matrix.to_3x3()@h.bone.matrix_local.to_3x3().inverted()@A
 B0=h.matrix.to_3x3()@h.bone.matrix_local.to_3x3().inverted()@B
 A0.normalize();B0=(B0-A0*B0.dot(A0)).normalized();C0=A0.cross(B0).normalized()
 wa=arm.matrix_world.to_3x3().inverted()@Vector(axis_world);wa.normalize()
 # forearm pointing from elbow toward wrist sets natural wrist alignment.
 wb=h.head-bone('lowerarm_'+side).head;wb=wb-wa*wb.dot(wa)
 if wb.length<.01:wb=Vector(((-1 if side=='r' else 1),0,0));wb=wb-wa*wb.dot(wa)
 wb.normalize();wc=wa.cross(wb).normalized()
 M=Matrix((wa,wb,wc)).transposed()@Matrix((A0,B0,C0)).transposed().inverted()
 h.matrix=Matrix.Translation(h.head)@M.to_4x4()@Matrix.Translation(-h.head)@h.matrix;update()
 return wa,wb,wc*(1 if side=='r' else -1)
def grip_hand(side,axis_world):
 get=lambda n:bone(n+'_'+side)
 for name in ('index','middle','ring','pinky','thumb'):
  for k in (1,2,3):get(f'{name}_{k:02d}').matrix_basis=Matrix.Identity(4)
 update()
 wa,wb,wn=orient_hand(side,axis_world)
 center=arm.matrix_world.inverted()@palm(side)
 # All four fingers bend toward the actual shaft, not toward the prior open-palm direction.
 # Segment target tangent around handle in cross section. Joint rotation is solved with real child centers.
 for name in ('index','middle','ring','pinky'):
  for k in (1,2):
   p=get(f'{name}_{k:02d}');ch=get(f'{name}_{k+1:02d}')
   rr=p.head-center;rr-=wa*rr.dot(wa)
   rb=rr.dot(wb);rn=rr.dot(wn)
   # tangent from palm dorsal side toward inward N then back along -B
   tangent=(-rn*wb+rb*wn)
   if tangent.length<.001:tangent=wn if k==1 else -wb
   tangent.normalize()
   # gently approach radius ~4 armature units = handle radius+finger pad.
   radial=rr.normalized() if rr.length else wb
   target=tangent-radial*max(-.2,min(1.6,(rr.length-3.5)/1.8))
   set_dir(p,ch,target)
  p=get(f'{name}_03');r=p.head-center;r-=wa*r.dot(wa)
  tangent=-r.dot(wn)*wb+r.dot(wb)*wn
  # distal direction from joint-to-finger tip in source mesh: approximate prior phalanx direction
  prev=get(f'{name}_02');rest_dir=(p.bone.head_local-prev.bone.head_local).normalized();old=(p.matrix.to_3x3()@p.bone.matrix_local.to_3x3().inverted()@rest_dir).normalized();tangent=(tangent.normalized()-r.normalized()*.70).normalized() if tangent.length>.001 and r.length>.001 else -wb
  q=old.rotation_difference(tangent);p.matrix=Matrix.Translation(p.head)@q.to_matrix().to_4x4()@Matrix.Translation(-p.head)@p.matrix;update()
 # Thumb opposes the index: bend both thumb joints toward shaft and across toward other fingers.
 for k in (1,2):
  p=get('thumb_%02d'%k);ch=get('thumb_%02d'%(k+1))
  rr=p.head-center;radial=rr-wa*rr.dot(wa);goal=center+radial.normalized()*4.0-wa*1.2 if radial.length>.001 else center
  set_dir(p,ch,goal-p.head)
def attach(axis,two=False):
 co.influence=0;update()
 p=palm('r');y=Vector(axis).normalized();x=Vector((0,-1,0));x=(x-y*x.dot(y)).normalized();z=x.cross(y).normalized()
 # right grasp on negative half when two hands are used
 sword.matrix_world=Matrix.Translation(p+y*(.115 if two else 0))@Matrix((x,y,z)).transposed().to_4x4()
 update();co.inverse_matrix=(arm.matrix_world@bone('hand_r').matrix).inverted();co.influence=1;update()
def reset():
 co.influence=0
 arm['TwoHandGrip']=0.;sword['GripMode']=0;arm.update_tag();update()
 for p in arm.pose.bones:
  if p.name!='CTRL_Grip_L':p.matrix_basis=Matrix.Identity(4)
 for k in ('JawOpen','Blink','Smirk','FaceBrow'):arm[k]=0.
 arm.update_tag();update()
def control_to(name,worldpos):
 p=arm.pose.bones[name];m=p.matrix.copy();m.translation=arm.matrix_world.inverted()@Vector(worldpos);p.matrix=m;update()
def local_from_world(v):return arm.matrix_world.inverted()@Vector(v)
def world_from_local(v):return arm.matrix_world@Vector(v)
def fit_caps(label):
 for k in ('L','R'):
  s=k.lower();b=arm.pose.bones.get('CTRL_Armor.'+k)
  if not b:continue
  cl=bone('clavicle_'+s);up=bone('upperarm_'+s)
  dc=(cl.matrix.to_3x3()@cl.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  du=(up.matrix.to_3x3()@up.bone.matrix_local.to_3x3().inverted()).to_quaternion()
  q=dc.slerp(du,.72 if label=='f1000' else .40)
  pivot=up.head.copy()
  if label=='f1000':pivot+=Vector((3.3 if k=='L' else -3.3,0,1.4))
  b.matrix=Matrix.Translation(pivot)@q.to_matrix().to_4x4()@Matrix.Translation(-b.bone.head_local)@b.bone.matrix_local
 update()
def pose(label):
 root.location=(0,0,0);update();reset()
 sword.hide_render=(label=='T')
 for ob in sword_mesh:ob.hide_render=(label=='T')
 if label=='T':
  for side,sg in [('l',1),('r',-1)]:
   u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
   set_dir(bone('clavicle_'+side),u,(sg,0,.15));set_dir(u,l,(sg,0,0));set_dir(l,h,(sg,0,0))
  fit_caps(label);return
 if label in ('f0','f60','blink','f248'):
  deep=label=='f248'
  move(bone('pelvis'),(0,13 if deep else 10,-34 if deep else -26))
  rot(bone('pelvis'),(1,0,0),16 if deep else 13)
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),8.0 if deep else 6.3)
  for side,sg in [('r',-1),('l',1)]:
   f=bone('foot_'+side).bone.head_local
   control_to('CTRL_Foot_IK.'+side.upper(),world_from_local(f+Vector((sg*13,-12,0))))
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sg,-.58,.20))
   rot(arm.pose.bones['CTRL_Armor.'+side.upper()],(0,1,0),sg*5)
  rot(bone('neck_01'),(1,0,0),-14 if deep else -9)
  rot(bone('neck_02'),(1,0,0),-6)
  rot(bone('head'),(0,1,0),-12 if label=='f0' else (10 if deep else -2))
  if label=='f60':rot(bone('neck_02'),(1,0,0),-10)
  arm['Smirk']=.88 if label=='f0' else (.85 if deep else .32)
  arm['JawOpen']=.62 if label=='f60' else (.7 if deep else 0)
  arm['Blink']=1. if label=='blink' else 0.
  arm['FaceBrow']=.45
  arm.update_tag();update()
  for side,sg in [('r',-1),('l',1)]:
   u=bone('upperarm_'+side)
   off=Vector((sg*(31 if side=='r' else 24),-28 if side=='r' else -24,-32 if side=='r' else -49))
   arm_to(side,u.head+off,u.head+Vector((sg*46,5,-23)))
  grip_hand('r',(-.10,0,1));attach((-.10,0,1))
  # Relax left fist at flank, without a weapon.
  # retain natural forearm-aligned wrist
  for name in ('index','middle','ring','pinky'):
   p=bone(name+'_01_l');ch=bone(name+'_02_l');d=ch.head-p.head;set_dir(p,ch,d+Vector((-3,0,1)))
 else:
  # Airborne pose. Root 0.95m up; feet pulled up and back, bent knees.
  root.location.z=.95;update()
  move(bone('pelvis'),(0,0,-5))
  for side,sg in [('r',-1),('l',1)]:
   f=bone('foot_'+side).bone.head_local
   control_to('CTRL_Foot_IK.'+side.upper(),world_from_local(f+Vector((sg*7,48 if side=='r' else 36,35 if side=='r' else 48))))
   rot(bone('foot_'+side),(1,0,0),-24 if side=='r' else -36)
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),-3.2)
  rot(bone('head'),(1,0,0),10);arm['JawOpen']=.48;arm['FaceBrow']=.8;arm.update_tag();update()
  for side,sg in [('r',-1),('l',1)]:
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sg,-.25,.52))
   rot(arm.pose.bones['CTRL_Armor.'+side.upper()],(0,1,0),sg*8)
  axis=Vector((.78,.60,-.18)).normalized()
  u=bone('upperarm_r');arm_to('r',u.head+Vector((-20,-10,47)),u.head+Vector((-43,-18,15)))
  grip_hand('r',axis);attach(axis,True)
  goal=sword.matrix_world.translation+axis*.115
  for _ in range(4):
   offset=palm('l')-(arm.matrix_world@bone('hand_l').head)
   arm_to('l',local_from_world(goal-offset),bone('upperarm_l').head+Vector((43,-18,15)))
   grip_hand('l',axis)
  arm.pose.bones['CTRL_Grip_L'].matrix=bone('hand_l').matrix.copy();update()
  arm['TwoHandGrip']=1.;sword['GripMode']=1;arm.update_tag();update()
 fit_caps(label);update()
# Camera/light stage independent of old master.
def camera(name,pos,at,lens):
 data=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(at)-o.location).to_track_quat('-Z','Y').to_euler();data.lens=lens;return o
cam_full=camera('QA_full',(4.8,-10,4.2),(0,0,1.85),43)
cam_front=camera('QA_front',(-.08,-4.9,1.60),(-.10,-.30,2.20),45)
cam_detail=camera('QA_detail',(1.25,-3.4,2.95),(0,0,2.91),53)
cam_f248=camera('QA_f248',(.58,-4.6,1.45),(0,-.72,2.13),45)
cam_side=camera('QA_side',(3.4,-2.8,2.75),(0,0,2.58),50)
cam_over=camera('QA_overhead',(1.8,-7.6,1.05),(0,0,2.85),33)
def light(name,loc,power,size,color,target):
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;d.color=color
 o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
light('Warm rim',(-3,2.5,5),1200,3.0,(1,.74,.46),(0,0,2.2))
light('Soft key',(-3,-4,5),650,4.2,(1,.85,.74),(0,0,2.3))
light('Cool fill',(4,-2,3.6),500,4,(.78,.71,.88),(0,0,2.0))
scene.world=bpy.data.worlds.new('QA ambient');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.13,.16,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
scene.render.engine='BLENDER_EEVEE_NEXT';scene.eevee.taa_render_samples=16
scene.render.resolution_x=960;scene.render.resolution_y=540;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
scene.view_settings.view_transform='AgX';scene.render.fps=30
# Save reusable blend with pose keys for T + samples; no raw reference images loaded.
# Evaluate and record original weight retention, IK residual, face movement and extreme edge strain.
def vertices(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 arr=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return arr
reset();root.location=(0,0,0);update()
qaobjs=[body[0],body[3],left,*shells.values(),*cuffs.values()]
rest={obj.name:vertices(obj) for obj in qaobjs}
records={}
def grip_surface(side):
 obj=handmesh[side];vs=vertices(obj);handle=next(o for o in sword_mesh if o.name.startswith('Cylinder001'))
 ev=handle.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
 results={}
 for group in ['palm','index','middle','ring','pinky','thumb']:
  ids=[]
  for v in obj.data.vertices:
   ww=0
   for g in v.groups:
    n=obj.vertex_groups[g.group].name
    if group=='palm':ok=n.startswith('hand_'+side+'_') or 'metacarpal_'+side+'_' in n
    else:ok=n.startswith(group+'_') and ('_'+side+'_') in n and 'metacarpal' not in n
    if ok:ww+=g.weight
   if ww>.60:ids.append(v.index)
  hits=[(vs[i],tree.find_nearest(vs[i])) for i in ids]
  ds=[h[3] for p,h in hits]
  near=sum(d<=.01 for d in ds)
  signed=[(p-h[0]).dot(h[1]) for p,h in hits]
  results[group]={'n':len(ds),'min_m':min(ds) if ds else None,'within_1cm':near,'negative_gt3mm':sum(d<-.003 for d in signed),'negative_max_m':max(0,-min(signed)) if signed else None}
 return results
def refine_grip(side):
 obj=handmesh[side];handle=next(o for o in sword_mesh if o.name.startswith('Cylinder001'))
 ev=handle.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 tree=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
 wa=arm.matrix_world.to_3x3().inverted()@(sword.matrix_world.to_3x3()@Vector((0,1,0)));wa.normalize()
 for name in ('index','middle','ring','pinky','thumb'):
  ids=[]
  for v in obj.data.vertices:
   w=sum(g.weight for g in v.groups if obj.vertex_groups[g.group].name.startswith(name+'_') and ('_'+side+'_') in obj.vertex_groups[g.group].name and 'metacarpal' not in obj.vertex_groups[g.group].name)
   if w>.60:ids.append(v.index)
  if not ids:continue
  ids=ids[::2]
  def score():
   v=vertices(obj);hits=[(v[i],tree.find_nearest(v[i])) for i in ids]
   ds=np.array([h[3] for p,h in hits]);signed=np.array([(p-h[0]).dot(h[1]) for p,h in hits])
   pen=np.maximum(0,-signed-.002)
   # Mean and extreme penetration, then surface proximity; favor exterior contact.
   ext=ds[signed>=-.002]
   near=np.sort(ext)[:max(1,min(6,len(ext)))] if len(ext) else np.array([.08])
   return float(np.mean(pen**2)*10+np.max(pen)**2*3+np.mean(near**2)*2)
  base=score()
  for step in (22,14,7,3,1.5):
   for k in (1,2,3):
    b=bone(f'{name}_{k:02d}_{side}');m=b.matrix.copy();p=b.head.copy()
    best=base;bm=m.copy()
    axes=[wa]
    if name=='thumb':
     w=(b.head-arm.matrix_world.inverted()@palm(side));w-=wa*w.dot(wa)
     if w.length>.01:axes.extend([w.normalized(),wa.cross(w).normalized()])
    for axis in axes:
     for sign in (-1,1):
      q=Quaternion(axis,rad(step*sign));b.matrix=Matrix.Translation(p)@q.to_matrix().to_4x4()@Matrix.Translation(-p)@m;update()
      cost=score()
      if cost<best:best=cost;bm=b.matrix.copy()
    b.matrix=bm;update();base=best
 print('GRIP_REFINED',side,flush=True)
def qa(label):
 r={}
 for obj in qaobjs:
  a=rest[obj.name];b=vertices(obj);ratios=[];big=0
  # solidify adds vertices but original mesh edge ids remain valid, compare source surface vertex order.
  for e in obj.data.edges:
   i,j=e.vertices;den=(a[i]-a[j]).length
   if den>.002:
    d=(b[i]-b[j]).length;ratios.append(d/den);big+=d-den>.05 and d/den>2
  ratios.sort();r[obj.name]={'verts':len(b),'edge_p99':ratios[int(.99*(len(ratios)-1))],'edges_gt2':sum(x>2 for x in ratios),'gt2_and_growth_gt5cm':big}
 r['IK']={s:round((arm.matrix_world@bone('foot_'+s).head-arm.matrix_world@arm.pose.bones['CTRL_Foot_IK.'+s.upper()].head).length,6) for s in 'lr'}
 r['pelvis']=list(arm.matrix_world@bone('pelvis').head)
 v=arm.matrix_world@bone('neck_01').head-arm.matrix_world@bone('pelvis').head
 r['torso_tilt_deg']=math.degrees(math.atan2(-v.y,v.z))
 if label!='T':
  r['grip_surface_r']=grip_surface('r')
  if label=='f1000':r['grip_surface_l']=grip_surface('l')
 return r
# Each pose stored via named timeline markers; Child Of inverse changes per pose so use separate pose .blend snapshots, main f0.
for label,cam in [('T',cam_full),('f0',cam_front),('f60',cam_front),('blink',cam_detail),('f248',cam_f248),('f1000',cam_over)]:
 pose(label)
 if label!='T':
  refine_grip('r')
  if label=='f1000':refine_grip('l')
 scene.camera=cam;records[label]=qa(label);print('POSE_QA',label,json.dumps(records[label]),flush=True)
 scene.render.filepath=str(W/'renders'/f'{label}.png')
 bpy.ops.file.pack_all()
 bpy.ops.wm.save_as_mainfile(filepath=str(W/f'pose_{label}.blend'),compress=True)
 bpy.ops.render.render(write_still=True)
 if label in ('f60','f248','f1000'):
  # close view on torso, front and side, for material/weight review
  center=arm.matrix_world@bone('spine_04').head
  cam_detail.location=center+Vector((1.0,-3.3,.2));cam_detail.rotation_euler=(center-cam_detail.location).to_track_quat('-Z','Y').to_euler()
  scene.camera=cam_detail
  scene.render.filepath=str(W/'renders'/f'{label}_detail.png')
  bpy.ops.render.render(write_still=True)
  cam_side.location=center+Vector((3,-2.3,.15));cam_side.rotation_euler=(center-cam_side.location).to_track_quat('-Z','Y').to_euler()
  scene.camera=cam_side
  scene.render.filepath=str(W/'renders'/f'{label}_side.png')
  bpy.ops.render.render(write_still=True)
 if label!='T':
  center=palm('r');handcam=camera('QA_grip_'+label,center+Vector((-.5,-1.15,.35)),center,70);scene.camera=handcam
  scene.render.filepath=str(W/'renders'/f'{label}_grip.png');bpy.ops.render.render(write_still=True)
# Full-resolution alpha masks for actual visible model occupancy, not joint projection; same camera as each pose.
for label in ('f0','f60','f248','f1000'):
 bpy.ops.wm.open_mainfile(filepath=str(W/f'pose_{label}.blend'))
 sc=bpy.context.scene;sc.render.film_transparent=True;sc.render.image_settings.color_mode='RGBA'
 for ob in bpy.data.objects:
  if ob.parent and ob.parent.name=='TITAN_SWORD_GRIP':ob.hide_render=True
 sc.render.filepath=str(W/'renders'/f'{label}_bodymask.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.open_mainfile(filepath=str(W/'pose_f0.blend'))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'TITAN_rigged.blend'),compress=True)
(W/'qa.json').write_text(json.dumps(records,indent=2))
print('BUILD_DONE',flush=True)
