from pathlib import Path
W=Path(__file__).resolve().parents[1]
s=(W/'src/rig_r1.py').read_text()
s=s.replace("W=pathlib.Path(__file__).resolve().parent.parent","W=pathlib.Path(__file__).resolve().parent.parent\nASSETS=W.parent/'assets'\nimport bmesh, numpy as np\nfrom mathutils.bvhtree import BVHTree")
s=s.replace("W/'assets/","ASSETS/'")
# use base native geometry, no old smoothing, prepare shells and mirrored hand before IK
a=s.index('# Targeted body shoulder')
b=s.index('# Separate main facial skin',a)
s=s[:a]+'''# Original body geometry, native groups. Explicit UV-based shell extraction and left mirror.
o=body[0];m=o.data
for g in body[1:3]:g.hide_render=True;g.hide_set(True)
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
# source world->rest x reflection, slight shift to match left hand bind center.
r=arm.data.bones[prefix('hand_r')].head_local;l=arm.data.bones[prefix('hand_l')].head_local
delta=l-Vector((-r.x,r.y,r.z))
for v in left.data.vertices:
 w=[(maps[g.group],g.weight) for g in v.groups];v.co.x=-v.co.x;v.co+=delta
 for g in list(v.groups):left.vertex_groups[g.group].remove([v.index])
 for g,x in w:left.vertex_groups[g].add([v.index],x,'ADD')
bm=bmesh.new();bm.from_mesh(left.data);bmesh.ops.reverse_faces(bm,faces=list(bm.faces));bm.to_mesh(left.data);bm.free()
# Gold mask sampled at native texture UV; shell selection grouped into left/right shoulder and chest.
im=bpy.data.images['Material.001_baseColor.png'];arr=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(arr);arr=arr.reshape(im.size[1],im.size[0],4)
uv=m.uv_layers.active.data;gold=set();skinbody=set();regions={'Chest':set(),'L':set(),'R':set()}
for p in m.polygons:
 pos=o.matrix_world@p.center;x,y,z=pos
 u=sum(uv[i].uv.x for i in p.loop_indices)/len(p.loop_indices);v=sum(uv[i].uv.y for i in p.loop_indices)/len(p.loop_indices)
 r,g,b=arr[int(v%1*(im.size[1]-1)),int(u%1*(im.size[0]-1)),:3]
 if b>r*1.12 and b>g*1.1:skinbody.add(p.index)
 if r>g*1.08 and g>b*1.09 and r>.08:
  gold.add(p.index)
  if 2.66<z<3.30 and .38<abs(x)<.94:regions['L' if x>0 else 'R'].add(p.index)
  elif 2.12<z<3.27 and abs(x)<.59 and y<.43:regions['Chest'].add(p.index)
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
gb=next(n for n in goldmat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');gb.inputs['Anisotropic IOR Level'].default_value=.25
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
liner=tint_material(base,'TITAN armor underlayer',(.35,.35,.36),.72)
o.data.materials.append(liner)
for k,ids in regions.items():
 if not ids:continue
 sh=extract('TITAN.shell.'+k,ids);shells[k]=sh
 for p in sh.data.polygons:p.material_index=2
 # Rigid shell thickness, outer surface unchanged; 8mm at the adopted scene scale.
 so=sh.modifiers.new('Rigid plate thickness','SOLIDIFY');so.thickness=.5;so.offset=-1
 for i in ids:o.data.polygons[i].material_index=3
# Lower liner only at fully enclosed gold patch vertices; keep shared boundary intact.
sel=set().union(*regions.values());used=defaultdict(set)
for p in m.polygons:
 for i in p.vertices:used[i].add(p.index)
for v in m.vertices:
 if used[v.index] and used[v.index]<=sel:
  v.co-=v.normal*.65
# Extend shoulder width by 15% locally, arm thickness by 10% normal to joint segments.
for obj in (o,left,*shells.values()):
 for v in obj.data.vertices:
  p=obj.matrix_world@v.co;x,y,z=p
  if 2.7<z<3.33 and .25<abs(x)<.95:
   k=min(1,(abs(x)-.25)/.35,(z-2.7)/.18);v.co.x*=1+.15*max(0,k)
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
for k,vv in enumerate(groups):
 if not region[k]:continue
 w={g:x for g,x in weights[k].items() if x>.001};total=sum(w.values())
 for i in vv:
  for g in list(m.vertices[i].groups):o.vertex_groups[g.group].remove([i])
  for g,x in w.items():o.vertex_groups[g].add([i],x/total,'REPLACE')
mask=o.vertex_groups.new(name='QA_ShoulderCorrective')
for v in m.vertices:
 p=o.matrix_world@v.co
 if .27<abs(p.x)<1.03 and 2.0<p.z<3.36:
  w=min(1,(abs(p.x)-.27)/.08,(1.03-abs(p.x))/.08,(p.z-2)/.10,(3.36-p.z)/.10)
  mask.add([v.index],w,'REPLACE')
cs=o.modifiers.new('Soft shoulder corrective','CORRECTIVE_SMOOTH');cs.factor=.75;cs.iterations=14;cs.vertex_group=mask.name;cs.rest_source='ORCO'
print('SHELL_FACES', {k:len(v) for k,v in regions.items()},'MIRROR_VERTS',len(left.data.vertices),flush=True)
''' +s[b:]
s=s.replace("(.1,.72,.9,1)","(.73,.40,.66,1)") if False else s.replace("(1,.72,.9,1)","(.70,.38,.66,1)")
# Add independent armor bones in edit mode before end.
needle="bpy.ops.object.mode_set(mode='OBJECT')\nbpy.context.view_layer.update()\n# Non-stretch"
s=s.replace(needle,'''for k in shells:
 parent=eb('spine_05') if k=='Chest' else eb('clavicle_'+k.lower())
 b=arm.data.edit_bones.new('CTRL_Armor.'+k);b.head=parent.head.copy();b.tail=parent.tail.copy();b.roll=parent.roll;b.parent=parent;b.use_deform=True
bpy.ops.object.mode_set(mode='OBJECT')
for k,obj in shells.items():
 for g in list(obj.vertex_groups):obj.vertex_groups.remove(g)
 vg(obj,'CTRL_Armor.'+k).add(list(range(len(obj.data.vertices))),1,'REPLACE')
bpy.context.view_layer.update()
# Non-stretch''')
# make handle longer at center, for two hands.
s=s.replace("o.data.transform(Matrix.Scale(factor,4)@Matrix.Translation(-grip)@mw)","o.data.transform(Matrix.Scale(factor,4)@Matrix.Translation(-grip)@mw)\n for v in o.data.vertices:\n  y=v.co.y;v.co.y=y*1.65 if abs(y)<.16 else y+math.copysign(.104,y)")
# replace palm and grip control. Coordinate frame defined by source skeleton.
a=s.index('def palm(side):');b=s.index('def reset():',a)
s=s[:a]+'''# Grip plane in hand-local rest space. A along index-to-pinky span, B along palm length, N points inward.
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
 bmid=(mi-hp).dot(B)-2.0
 window=ps[(abs(ps[:,1]-bmid)<4.5)&(abs(ps[:,0]-amid)<6)]
 if not len(window):window=ps
 surf=float(np.quantile(window[:,2],.85))
 center=hp+A*amid+B*bmid+N*(surf+2.2)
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
 wa,wb,wn=orient_hand(side,axis_world);get=lambda n:bone(n+'_'+side)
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
   target=tangent-radial*max(-.35,min(.65,(rr.length-4.3)/3.5))
   set_dir(p,ch,target)
  p=get(f'{name}_03');r=p.head-center;r-=wa*r.dot(wa)
  tangent=-r.dot(wn)*wb+r.dot(wb)*wn
  # distal direction from joint-to-finger tip in source mesh: approximate prior phalanx direction
  prev=get(f'{name}_02');old=(p.head-prev.head).normalized();tangent=tangent.normalized() if tangent.length>.001 else -wb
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
''' +s[b:]
# replace pose. Root vertical transform: reset root each, IK controls relative armature, pose crouch incl hips and forward.
a=s.index('def pose(label):');b=s.index('# Camera/light stage',a)
s=s[:a]+'''def pose(label):
 root.location=(0,0,0);update();reset()
 sword.hide_render=(label=='T')
 for ob in sword_mesh:ob.hide_render=(label=='T')
 if label=='T':
  for side,sg in [('l',1),('r',-1)]:
   u,l,h=[bone(x+'_'+side) for x in ('upperarm','lowerarm','hand')]
   set_dir(bone('clavicle_'+side),u,(sg,0,.15));set_dir(u,l,(sg,0,0));set_dir(l,h,(sg,0,0))
  return
 if label in ('f0','f60','blink','f248'):
  deep=label=='f248'
  move(bone('pelvis'),(0,13 if deep else 10,-34 if deep else -26))
  rot(bone('pelvis'),(1,0,0),10 if deep else 8)
  for i in range(1,6):rot(bone('spine_%02d'%i),(1,0,0),6.5 if deep else 4.6)
  for side,sg in [('r',-1),('l',1)]:
   f=bone('foot_'+side).bone.head_local
   control_to('CTRL_Foot_IK.'+side.upper(),world_from_local(f+Vector((sg*13,-12,0))))
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sg,-.58,.20))
   rot(arm.pose.bones['CTRL_Armor.'+side.upper()],(0,1,0),sg*5)
  rot(bone('neck_01'),(1,0,0),-14 if deep else -9)
  rot(bone('neck_02'),(1,0,0),-6)
  rot(bone('head'),(0,1,0),-12 if label=='f0' else (10 if deep else -2))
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
  orient_hand('l',(0,0,1))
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
   set_dir(bone('clavicle_'+side),bone('upperarm_'+side),(sg,-.20,.80))
   rot(arm.pose.bones['CTRL_Armor.'+side.upper()],(0,1,0),sg*16)
  axis=Vector((.92,.38,-.07)).normalized()
  u=bone('upperarm_r');arm_to('r',u.head+Vector((-12,5,48)),u.head+Vector((-38,-4,20)))
  grip_hand('r',axis);attach(axis,True)
  goal=sword.matrix_world.translation+axis*.115
  for _ in range(4):
   offset=palm('l')-(arm.matrix_world@bone('hand_l').head)
   arm_to('l',local_from_world(goal-offset),bone('upperarm_l').head+Vector((42,-4,23)))
   grip_hand('l',axis)
  arm.pose.bones['CTRL_Grip_L'].matrix=bone('hand_l').matrix.copy();update()
  arm['TwoHandGrip']=1.;sword['GripMode']=1;arm.update_tag();update()
 update()
''' +s[b:]
# camera independent but more source-like opening close, f248 low close, f1000 airborne shot
s=s.replace("(0,-4.9,2.7),(0,0,2.86),51","(-.10,-4.5,1.68),(-.12,-.28,2.10),47")
s=s.replace("(1.65,-4.65,2.65),(0,-.20,2.72),49","(.75,-3.9,1.45),(0,-.65,1.94),50")
s=s.replace("(2.4,-7.7,1.4),(0,0,2.35),39","(2.4,-6.8,1.1),(0,0,2.9),36")
s=s.replace("(.83,.85,1)","(.78,.71,.88)")
s=s.replace("850,3.5,(1,.85,.74)","650,4.2,(1,.85,.74)")
# QA per real visible hand surface; BVH evaluated cylinder triangles, count vertices and surface distance.
a=s.index('reset();rest=');b=s.index('# Each pose stored',a)
s=s[:a]+'''reset();root.location=(0,0,0);update()
qaobjs=[body[0],body[3],left,*shells.values()]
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
  ds=[tree.find_nearest(vs[i])[3] for i in ids]
  near=sum(d<=.01 for d in ds)
  results[group]={'n':len(ds),'min_m':min(ds) if ds else None,'within_1cm':near}
 return results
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
''' +s[b:]
# closeups positioned based on posed palm, shoulder/torso relative current body
s=s.replace("  scene.camera=cam_detail\n  scene.render.filepath", "  center=arm.matrix_world@bone('spine_04').head\n  cam_detail.location=center+Vector((1.0,-3.3,.2));cam_detail.rotation_euler=(center-cam_detail.location).to_track_quat('-Z','Y').to_euler()\n  scene.camera=cam_detail\n  scene.render.filepath")
s=s.replace("  scene.camera=cam_side\n  scene.render.filepath","  cam_side.location=center+Vector((3,-2.3,.15));cam_side.rotation_euler=(center-cam_side.location).to_track_quat('-Z','Y').to_euler()\n  scene.camera=cam_side\n  scene.render.filepath")
s=s.replace("pose('f0');scene.camera=cam_front"," if label!='T':\n  center=palm('r');handcam=camera('QA_grip_'+label,center+Vector((-.5,-1.15,.35)),center,70);scene.camera=handcam\n  scene.render.filepath=str(W/'renders'/f'{label}_grip.png');bpy.ops.render.render(write_still=True)\npose('f0');scene.camera=cam_front")
(W/'src/rig.py').write_text(s)
