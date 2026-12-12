"""Environment-only patch for SHIELD R3/R4. Blender -b INPUT --python apply_env.py -- OUTPUT [verify].
All original actors, props, markers, cameras, FX, actions and linked data protected.
"""
import bpy,sys,json,math,random,hashlib,array,struct
from pathlib import Path
from mathutils import Vector,noise
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve(); W=Path(__file__).resolve().parents[1];s=bpy.context.scene
source=bpy.data.filepath
assert out!=Path(source).resolve()
assert (s.frame_start,s.frame_end)==(990,1383)
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
assert [(m.frame,m.camera.name) for m in sorted(s.timeline_markers,key=lambda x:x.frame) if m.camera]==[(cuts[i],f'B{i:02}') for i in range(15)]
# Existing environment names are a narrow whitelist. Do not touch linked/override IDs.
def old_env(o):
 return o.name in ('ground','debris scattered outside fighting area','warm backlight','hero key','rim') or o.name.startswith(('broken columns','broken cross beam','far ridge')) or o.name=='R3 B06 distant warm optical halo'
def new_env(o):return o.name.startswith('ENV14 ')
def protected():return sorted([o for o in s.objects if not (old_env(o) or new_env(o))],key=lambda o:o.name)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
def digest(x):return hashlib.sha256(repr(x).encode()).hexdigest()
def vals(x):
 try:return tuple(x) if hasattr(x,'__len__') and not isinstance(x,str) else x
 except:return str(x)
def msig(m):
 if not m:return None
 nt=m.node_tree
 if not nt:return [m.name_full,tuple(m.diffuse_color)]
 return [m.name_full,m.library.filepath if m.library else '',[(n.name,n.bl_idname,[(i.name,vals(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name_full if n.type=='TEX_IMAGE' and n.image else None) for n in sorted(nt.nodes,key=lambda n:n.name)],sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)]
def fp():
 # Full FCurves, including legacy actions; new environment animation uses drivers only.
 acts=[]
 for a in sorted(bpy.data.actions,key=lambda a:a.name_full):
  if a.name.startswith('ENV14 '):continue
  for la in a.layers:
   for st in la.strips:
    for bag in st.channelbags:
     for fc in sorted(bag.fcurves,key=lambda f:(f.data_path,f.array_index)):
      acts.append((a.name_full,bag.slot_handle,fc.data_path,fc.array_index,fc.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]))
 objs=protected();g=[];mats={};seen=set();structure=[]
 for o in objs:
  structure.append((o.name_full,o.type,o.parent.name_full if o.parent else None,o.library.filepath if o.library else None, bool(o.override_library),o.data.name_full if o.data else None,[(c.name,c.type,c.target.name_full if hasattr(c,'target') and c.target else None,getattr(c,'subtarget','')) for c in o.constraints]))
  if o.type=='MESH':
   me=o.data
   if me.as_pointer() not in seen:
    seen.add(me.as_pointer());a=array.array('f',[0])* (len(me.vertices)*3);me.vertices.foreach_get('co',a);b=array.array('i',[0])*len(me.loops);me.loops.foreach_get('vertex_index',b);g.append((me.name_full,me.library.filepath if me.library else '',len(me.vertices),len(me.polygons),hashlib.sha256(a.tobytes()+b.tobytes()).hexdigest(),[m.name_full if m else None for m in me.materials]))
   for m in me.materials:
    if m and (m.name_full,m.library.filepath if m.library else '') not in mats:mats[(m.name_full,m.library.filepath if m.library else '')]=msig(m)
 # Hash every rendered actor, armature (all bones), animated or constrained object, and cameras at every source frame.
 # Hidden, unanimated imported MMD physics helpers are kept in structure/mesh fingerprints.
 dyn=[o for o in objs if o.type in ('CAMERA','ARMATURE','EMPTY') and (o.type!='EMPTY' or o.animation_data or o.constraints or o.name.startswith(('TITAN','SB_','R2_'))) or (o.type in ('MESH','LIGHT') and (not o.hide_render or o.animation_data or o.constraints))]
 ph=hashlib.sha256();ch=hashlib.sha256()
 for f in range(s.frame_start,s.frame_end+1):
  s.frame_set(f);bpy.context.view_layer.update()
  c=s.camera; cd=c.data
  ch.update(repr((f,c.name_full,tuple(tuple(r) for r in c.matrix_world),cd.lens,cd.shift_x,cd.shift_y,cd.sensor_width,cd.sensor_height,cd.clip_start,cd.clip_end,cd.dof.use_dof,cd.dof.aperture_fstop,cd.dof.focus_distance,cd.dof.focus_object.name_full if cd.dof.focus_object else None)).encode())
  vals0=array.array('f')
  for o in dyn:
   vals0.extend(v for r in o.matrix_world for v in r);vals0.append(float(o.hide_render))
   if o.type=='ARMATURE':
    for b in o.pose.bones:vals0.extend(v for r in b.matrix for v in r)
   if o.type=='LIGHT':vals0.append(o.data.energy)
  ph.update(vals0.tobytes())
 return {'protected_objects':len(objs),'sampled_dynamic_objects':len(dyn),'material_count':len(mats),'structure':digest(structure),'mesh_data':digest(g),'materials':digest(sorted(mats.items())),'actions':digest(acts),'pose_all_394':ph.hexdigest(),'camera_all_394':ch.hexdigest(),'markers':digest(sorted((m.frame,m.name,m.camera.name_full if m.camera else None) for m in s.timeline_markers)),'linked_libraries':[(l.name,bpy.path.abspath(l.filepath),sha(bpy.path.abspath(l.filepath))) for l in bpy.data.libraries]}
if len(args)>1 and args[1]=='verify':
 print('ENV14_SHIELD_FINGERPRINT',json.dumps(fp(),sort_keys=True),flush=True);sys.exit(0)
# Shared helper code: native meshes, noise, color ramps, lights.
col=bpy.data.collections.new('ENV14 | Shield storm battlefield');s.collection.children.link(col)
exec((W/'src/helpers.py').read_text())
rng=random.Random(140399)
before=fp();s.frame_set(990);bpy.context.view_layer.update()
# Original ground/debris mesh data kept, replace their surface only; replace only obsolete environment.
hidden=[]
for o in list(s.objects):
 if old_env(o) and o.name not in ('ground','debris scattered outside fighting area'):
  assert not o.library and not o.override_library
  if o.name=='R3 B06 distant warm optical halo':
   # animated hide_render would override a direct boolean: move only the
   # known decorative halo into its own render-disabled collection.
   hcol=bpy.data.collections.new('ENV14 disabled obsolete halo');s.collection.children.link(hcol);hcol.hide_render=True
   for c0 in list(o.users_collection):c0.objects.unlink(o)
   hcol.objects.link(o)
  else:o.hide_render=True
  hidden.append(o.name)
ground=bpy.data.objects['ground']
debris=bpy.data.objects['debris scattered outside fighting area']
assert not ground.library and not ground.data.library and not debris.library and not debris.data.library
# Irregular ash, fine gravel and soot patches; no Voronoi/cellular boundary network.
gm,nt=mat('windblown charcoal and rubble');p,xyz=geom(nt)
warp=texnoise(nt,vm(nt,'MULTIPLY',p,(.38,.47,1)),1.0,3,.62)
q=vm(nt,'ADD',p,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(2.6,2.6,.18)))
broad=texnoise(nt,vm(nt,'MULTIPLY',q,(.38,.65,1)),.91,4,.68).outputs['Fac']
mid=texnoise(nt,q,3.5,4,.66).outputs['Fac']
fine=texnoise(nt,p,26,3,.70).outputs['Fac']
stone=texnoise(nt,vm(nt,'MULTIPLY',q,(1.0,.82,1)),12.4,2,.67).outputs['Fac']
base=ramp(nt,broad,[(.12,(.007,.007,.009,1)),(.32,(.015,.016,.018,1)),(.50,(.036,.033,.030,1)),(.66,(.085,.070,.056,1)),(.85,(.145,.124,.10,1))])
mottle=ramp(nt,mid,[(.12,(.45,.45,.48,1)),(.47,(.83,.80,.77,1)),(.72,(1.25,1.18,1.09,1)),(.90,(1.40,1.32,1.22,1))])
soil=mix(nt,1,base,mottle,'MULTIPLY')
chips=mul(nt,smooth(nt,stone,.62,.76),smooth(nt,mid,.30,.57))
soil=mix(nt,mul(nt,chips,.63),soil,(.12,.108,.093,1))
bank=smooth(nt,xyz['Y'],1.0,7.0);gain=add(nt,.37,mul(nt,bank,.93))
soil=mix(nt,1,soil,gain,'MULTIPLY')
bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nt,soil,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.96;bs.inputs['Specular IOR Level'].default_value=.095
ash_glow=ramp(nt,broad,[(.10,(.095,.082,.071,1)),(.48,(.15,.132,.119,1)),(.85,(.27,.235,.202,1))])
link(nt,ash_glow,bs.inputs['Emission Color']);link(nt,add(nt,.009,mul(nt,smooth(nt,xyz['Y'],2.0,9.0),.65)),bs.inputs['Emission Strength'])
b1=nt.nodes.new('ShaderNodeBump');link(nt,fine,b1.inputs['Height']);b1.inputs['Strength'].default_value=.45;b1.inputs['Distance'].default_value=.025
b2=nt.nodes.new('ShaderNodeBump');link(nt,add(nt,mul(nt,mid,.24),mul(nt,chips,.76)),b2.inputs['Height']);b2.inputs['Strength'].default_value=.61;b2.inputs['Distance'].default_value=.074;link(nt,b1.outputs[0],b2.inputs['Normal']);link(nt,b2.outputs[0],bs.inputs['Normal'])
o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,bs.outputs[0],o.inputs['Surface'])
ground.data.materials.clear();ground.data.materials.append(gm)
rock=simple('broken charcoal basalt',(.006,.008,.010),(.045,.041,.036),.08,3.5)
debris.data.materials.clear();debris.data.materials.append(rock)
# Extend terrain only outside the original 44m square, so no doubled central contact plane.
v=[];faces=[]
N=96
for i in range(N):
 a=i*math.tau/N;inner=22.0/max(abs(math.cos(a)),abs(math.sin(a)))
 for k,r in enumerate((inner,inner+8,53,83,108)):
  z=-.007 if k==0 else -.07+.07*noise.fractal(Vector((math.cos(a)*r*.12,math.sin(a)*r*.12,4)),1.0,2.,3)
  v.append((r*math.cos(a),r*math.sin(a),z))
for i in range(N):
 j=(i+1)%N
 for k in range(4):faces.append((i*5+k,j*5+k,j*5+k+1,i*5+k+1))
mesh('outer ground continuation',v,faces,gm)
# 360-degree broken hill silhouettes. Near dark low slopes, distant cool low-contrast tiers.
def radial_ridge(name,r,amp,base,lo,hi,em,seed):
 mm=simple(name,lo,hi,em,.18);vs=[];fs=[];N=192
 for i in range(N):
  a=i*math.tau/N;x=math.cos(a);y=math.sin(a)
  h=base+amp*(.5+.42*noise.fractal(Vector((x*4,y*4,seed)),1.,2.,4)+.12*math.sin(a*17+seed))
  for j in range(5):
   t=j/4;rr=r-7*(1-t)
   vs.append((x*rr,y*rr,-.2+(h+.2)*t))
 for i in range(N):
  k=(i+1)%N
  for j in range(4):fs.append((i*5+j,k*5+j,k*5+j+1,i*5+j+1))
 return mesh(name,vs,fs,mm)
radial_ridge('low ruined ridge',29,4.1,.9,(.010,.012,.016),(.047,.050,.057),.10,4.1)
radial_ridge('middle dust ridge',47,7.0,1.6,(.033,.043,.057),(.081,.093,.108),.26,8.2)
radial_ridge('distant blue grey range',77,11,3.0,(.10,.126,.164),(.145,.17,.20),.43,6.7)
# Grouped irregular towers, broken walls, masonry posts with actual openings.
rm=simple('burnt masonry silhouette',(.009,.012,.017),(.039,.041,.045),.08,1.3)
vmv=[];fmv=[]
def block(x,y,z,w,d,h,a,ragged=.12):
 k=len(vmv);ca=math.cos(a);sa=math.sin(a)
 for j in range(8):
  xx=w*(.5 if j%4 in (1,2) else -.5);yy=d*(.5 if j%4>=2 else -.5);zz=z+(h*rng.uniform(1-ragged,1+ragged) if j>=4 else 0)
  vmv.append((x+xx*ca-yy*sa,y+xx*sa+yy*ca,zz))
 for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:fmv.append(tuple(k+i for i in f))
for i in range(18):
 a=i*math.tau/18+rng.uniform(-.12,.12);r=rng.uniform(13,23);cx=r*math.cos(a);cy=r*math.sin(a)
 t=a+math.pi/2;dx=math.cos(t);dy=math.sin(t)
 for j in range(rng.randint(5,12)):
  q=rng.uniform(-2.2,2.2);k=rng.uniform(-.75,.75);x=cx+q*dx+k*math.cos(a);y=cy+q*dy+k*math.sin(a)
  block(x,y,-.08,rng.uniform(.35,1.15),rng.uniform(.30,.85),rng.uniform(.35,2.75),t+rng.uniform(-.3,.3))
 # ruined tower/facade made from four uprights and uneven cross lintels; no opaque screen sheet
 if i%3!=1:
  h=rng.uniform(3.4,6.6);wd=rng.uniform(1.8,3.1)
  for off in (-wd*.5,wd*.5):
   block(cx+off*dx,cy+off*dy,-.10,.42,.58,h*rng.uniform(.78,1.12),t)
  for z in (h*.34,h*.65):
   block(cx,cy,z,wd+.35,.48,.33,t,rng.uniform(.12,.25))
  block(cx-.43*wd*dx,cy-.43*wd*dy,h*.81,.68,.75,h*.29,t)
for i in range(12):
 a=i*math.tau/12+.19;r=rng.uniform(28,36);x=r*math.cos(a);y=r*math.sin(a);t=a+math.pi/2
 h=rng.uniform(5,10.2);block(x,y,-.2,1.2,1.1,h,t,.22);block(x+.74*math.cos(t),y+.74*math.sin(t),-.2,.7,.95,h*.62,t,.18)
mesh('radial ruined towers and masonry',vmv,fmv,rm)
# Low rubble beyond safe 6.5m combat radius only. Ground contact surface inside unchanged.
vr=[];fr=[]
for i in range(460):
 a=rng.uniform(0,math.tau);r=rng.uniform(6.5,21);x=r*math.cos(a);y=r*math.sin(a)
 rr=rng.uniform(.055,.25);sx=rr*rng.uniform(.8,1.6);sy=rr*rng.uniform(.65,1.25);sz=rr*rng.uniform(.22,.62);k=len(vr);angle=rng.uniform(0,math.tau)
 for j in range(6):
  q=angle+j*math.tau/6;u=rng.uniform(.7,1.2);vr.append((x+sx*u*math.cos(q),y+sy*u*math.sin(q),-.02))
 for j in range(6):
  q=angle+j*math.tau/6+.22;vr.append((x+sx*.52*math.cos(q),y+sy*.52*math.sin(q),sz*rng.uniform(.5,1.1)))
 vr.append((x+.1*sx,y-.2*sy,sz*1.12))
 for j in range(6):
  h=(j+1)%6;fr.extend([(k+j,k+h,k+6+h,k+6+j),(k+6+j,k+6+h,k+12)])
mesh('safe peripheral stone chips',vr,fr,rock)
# Ambient world not the visible sky. True key is fixed in world, no camera-follow lamps.
world=bpy.data.worlds.new('ENV14 shield cool ambient');world.use_nodes=True;bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.20,.22,.27,1);bg.inputs[1].default_value=.16;s.world=world
sun('shield low warm solar key',(.43,-.85,-.40),2.8,(1,.83,.62),.085)
area('shield rear warm silhouette',(-3.8,5.6,5.3),(0,.7,1.5),2150,(1,.78,.46),2.1,3.5)
area('shield quiet front grey bounce',(-2.2,-4.6,3.2),(0,.7,1.6),150,(1,.91,.83),4.2)
area('shield cool lateral bounce',(4.5,1.8,4.8),(0,0,1.5),180,(.83,.87,1),4.0)
# Geometry-free sky, evaluated from normalized world ray.  Warm white sky bank
# remains bright even beyond the solar aperture; clouds are soft grey shapes.
nt=world.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord')
# Native Raw diagnostic f994 proves World Normal = negative camera ray.
n0=nt.nodes.new('ShaderNodeVectorMath');n0.operation='NORMALIZE';link(nt,tc.outputs['Normal'],n0.inputs[0]);direction=vm(nt,'MULTIPLY',n0.outputs[0],(-1.,-1.,-1.))
def ray(f,u,v):
 s.frame_set(f);bpy.context.view_layer.update();cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
 return (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized()
keys=[994,1006,1013,1052,1095,1108,1135,1160,1175,1203,1229,1249,1275,1312,1360]
# B00/B07/B14 broad overhead bank; B03/B06 halo left; B05 sky on right.
uvs=[(.23,.75),(.13,.77),(.23,.77),(.16,.77),(.72,.8),(.80,.76),(.16,.77),(.43,.82),(.25,.87),(.16,.72),(.8,.82),(.18,.78),(.22,.85),(.77,.78),(.29,.76)]
fixed=Vector((-.43,.85,.48)).normalized()
dirs=[]
for f,(u,v0) in zip(keys,uvs):
 d=ray(f,u,v0);dirs.append(d if d.z>.12 else fixed.copy())
s.frame_set(990);bpy.context.view_layer.update()
def shot_value(label,values):
 n=nt.nodes.new('ShaderNodeValue');n.label=label;n.outputs[0].default_value=float(values[0])
 for f,v in zip(cuts,values):
  n.outputs[0].default_value=float(v);n.outputs[0].keyframe_insert('default_value',frame=f)
 action=nt.animation_data.action;action.name='ENV14 sky aperture shot constants'
 for la in action.layers:
  for st in la.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='CONSTANT'
 return n.outputs[0]
combine=nt.nodes.new('ShaderNodeCombineXYZ')
for i,k in enumerate('XYZ'):link(nt,shot_value('Slit direction '+k,[d[i] for d in dirs]),combine.inputs[i])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';link(nt,direction,dot.inputs[0]);link(nt,combine.outputs[0],dot.inputs[1])
dist=mul(nt,sub(nt,1,dot.outputs['Value']),2)
# Very broad, low contrast storm clouds: layered billows rather than marble.
p0=vm(nt,'MULTIPLY',direction,(5.0,5.0,7.2));warp=texnoise(nt,p0,.73,2,.56)
q=vm(nt,'ADD',direction,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(.075,.075,.06)))
large=texnoise(nt,vm(nt,'MULTIPLY',q,(4.7,4.7,6.2)),1,3,.56).outputs['Fac']
small=texnoise(nt,vm(nt,'MULTIPLY',q,(12.5,12.5,15.5)),1,2,.56).outputs['Fac']
density=add(nt,mul(nt,large,.78),mul(nt,small,.22))
grey=ramp(nt,density,[(.10,(.21,.216,.23,1)),(.33,(.33,.337,.35,1)),(.48,(.18,.185,.20,1)),(.64,(.075,.085,.102,1)),(.83,(.038,.045,.06,1))])
lit=ramp(nt,density,[(.12,(3.9,3.48,3.03,1)),(.30,(3.25,2.94,2.59,1)),(.46,(2.4,2.18,1.94,1)),(.62,(1.05,1.02,.98,1)),(.84,(.42,.43,.45,1))])
# Sky luminance is broad and softly blended; avoid the prior ring/disc contour.
width=shot_value('sky broadness',[1.65,1.15,1.25,1.25,.72,1.1,1.0,1.65,.73,1.15,.7,1.20,.55,.85,1.70])
zone=mathn(nt,'EXPONENT',mul(nt,dist,mathn(nt,'DIVIDE',-2.8,width)))
openmask=smooth(nt,add(nt,mul(nt,zone,.87),mul(nt,sub(nt,.60,density),.68)),.10,.84)
c=mix(nt,openmask,grey,lit)
# Warm low solar core is a radiance lobe only, not an occulting object.
core=mathn(nt,'EXPONENT',mul(nt,dist,-86.))
power=shot_value('native solar glow B03/B06',[4.,5.,4.,9.,1.5,3.,5.2,4.5,1.2,4.,1.,3.2,.6,1.2,4.5])
sunrad=mul(nt,core,mul(nt,sub(nt,1,mul(nt,smooth(nt,density,.43,.8),.50)),power))
c=mix(nt,1,c,mix(nt,1,(1,.91,.78,1),sunrad,'MULTIPLY'),'ADD')
# A camera-only World color in Eevee, ambient light remains modest.
visible=nt.nodes.new('ShaderNodeBackground');visible.name='ENV14 visible sky';link(nt,c,visible.inputs[0]);visible.inputs[1].default_value=1.0
ambient=nt.nodes.new('ShaderNodeBackground');ambient.name='ENV14 illumination';ambient.inputs[0].default_value=(.26,.26,.28,1);ambient.inputs[1].default_value=.22
lp=nt.nodes.new('ShaderNodeLightPath');mixsh=nt.nodes.new('ShaderNodeMixShader');link(nt,lp.outputs['Is Camera Ray'],mixsh.inputs[0]);link(nt,ambient.outputs[0],mixsh.inputs[1]);link(nt,visible.outputs[0],mixsh.inputs[2])
oo=nt.nodes.new('ShaderNodeOutputWorld');link(nt,mixsh.outputs[0],oo.inputs[0])
# Feathered, spatial haze. Keep central combat air transparent and create distant aerial perspective.
def box(name,center,dim,mm):
 x,y,z=center;dx,dy,dz=[i/2 for i in dim]
 vs=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
mm,nt=mat('distance layered blue-grey dust');p,sp=geom(nt)
rad2=add(nt,mul(nt,sp['X'],sp['X']),mul(nt,sp['Y'],sp['Y']))
r=mathn(nt,'SQRT',rad2);rampout=smooth(nt,r,5,26);zmask=sub(nt,1,smooth(nt,sp['Z'],1.8,13))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.15,.15,.33)),1.2,3,.66).outputs['Fac']
fac=mul(nt,mul(nt,rampout,zmask),add(nt,.35,mul(nt,n,.9)))
v=nt.nodes.new('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(.63,.68,.75,1);v.inputs['Anisotropy'].default_value=.40;link(nt,mul(nt,fac,.0085),v.inputs['Density'])
a=nt.nodes.new('ShaderNodeVolumeAbsorption');a.inputs['Color'].default_value=(.24,.25,.28,1);link(nt,mul(nt,fac,.0017),a.inputs['Density'])
addsh=nt.nodes.new('ShaderNodeAddShader');link(nt,v.outputs[0],addsh.inputs[0]);link(nt,a.outputs[0],addsh.inputs[1])
oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,addsh.outputs[0],oo.inputs['Volume']);box('far aerial dust',(0,0,6),(178,178,18),mm)
# Local ground dust beyond fighting center, low faint warm emission; no geometry crosses combat.
mm,nt=mat('low moving dust belt');p,sp=geom(nt);rad=mathn(nt,'SQRT',add(nt,mul(nt,sp['X'],sp['X']),mul(nt,sp['Y'],sp['Y'])))
zmask=sub(nt,1,smooth(nt,sp['Z'],.18,2.2));edge=mul(nt,smooth(nt,rad,4.0,9),sub(nt,1,smooth(nt,rad,17,24)))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.26,.26,.72)),1.3,3,.66);n.noise_dimensions='4D';dr=n.inputs['W'].driver_add('default_value');dr.driver.expression='frame*.012'
fac=mul(nt,mul(nt,zmask,edge),smooth(nt,n.outputs['Fac'],.23,.78))
v=nt.nodes.new('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(.76,.68,.56,1);v.inputs['Anisotropy'].default_value=.38;link(nt,mul(nt,fac,.022),v.inputs['Density']);oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,v.outputs[0],oo.inputs['Volume']);box('ground dust belt',(0,0,1.1),(50,50,3.0),mm)
# Reuse native soft hot-gas technique, but put fires beyond the fighting area.
def fire(cx,cy,z,h,r,j):
 mm,nt=mat('soft hot gas %d'%j);g,sp=geom(nt)
 t=mathn(nt,'DIVIDE',sub(nt,sp['Z'],z),h);wind=mul(nt,mul(nt,t,t),r*.38)
 px=sub(nt,sub(nt,sp['X'],cx),wind);py=sub(nt,sp['Y'],cy);width=add(nt,.25,mul(nt,sub(nt,1,smooth(nt,t,.18,1.10)),.75))
 rad=mathn(nt,'DIVIDE',add(nt,mul(nt,px,px),mul(nt,py,py)),mul(nt,mul(nt,width,width),r*r))
 radial=mathn(nt,'EXPONENT',mul(nt,rad,-2.15));height=mul(nt,smooth(nt,t,-.06,.10),sub(nt,1,smooth(nt,t,.43,1.07)))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(4.,4.,4.8)),1,3.5,.66);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*.17+%s'%(j*1.91)
 turb=smooth(nt,n.outputs['Fac'],.26,.71);fac=mul(nt,mul(nt,radial,height),mul(nt,turb,turb))
 v=nt.nodes.new('ShaderNodeVolumePrincipled')
 for a in ('Density Attribute','Color Attribute','Temperature Attribute'):
  if a in v.inputs:v.inputs[a].default_value=''
 v.inputs['Density'].default_value=0;link(nt,ramp(nt,t,[(0,(1,.55,.17,1)),(.27,(1,.20,.025,1)),(.62,(1,.075,.006,1)),(1,(.42,.018,.001,1))]),v.inputs['Emission Color']);link(nt,mul(nt,fac,25),v.inputs['Emission Strength'])
 oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,v.outputs[0],oo.inputs['Volume']);box('soft fire %d'%j,(cx,cy,z+h*.43),(r*3.1,r*2.8,h*1.65),mm)
def smoke(cx,cy,z,j):
 mm,nt=mat('dark rising dust smoke %d'%j);g,sp=geom(nt);center=(cx+.45,cy,z+2.7);dim=(2.5,2.3,5.6)
 profile=gauss(nt,sp,center,(.85,.78,1.9))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(1.15,1.15,.75)),1.3,3.5,.68);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*.018'
 fac=mul(nt,profile,add(nt,.20,mul(nt,smooth(nt,n.outputs['Fac'],.26,.76),1.0)))
 a=nt.nodes.new('ShaderNodeVolumeAbsorption');a.inputs['Color'].default_value=(.15,.14,.13,1);link(nt,mul(nt,fac,.90),a.inputs['Density'])
 b=nt.nodes.new('ShaderNodeVolumeScatter');b.inputs['Color'].default_value=(.24,.23,.22,1);b.inputs['Anisotropy'].default_value=.25;link(nt,mul(nt,fac,.27),b.inputs['Density'])
 sh=nt.nodes.new('ShaderNodeAddShader');link(nt,a.outputs[0],sh.inputs[0]);link(nt,b.outputs[0],sh.inputs[1]);oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,sh.outputs[0],oo.inputs['Volume']);box('smoke %d'%j,center,dim,mm)
for j,(x,y) in enumerate([(7.3,10.8),(-9.4,15.5),(10.1,-9.2)]):
 fire(x,y,.01,.86,.45,j);smoke(x,y,.01,j)
 l=bpy.data.lights.new('ENV14 fire light %d'%j,'POINT');l.color=(1,.25,.035);l.energy=24;l.shadow_soft_size=.6;o=obj('fire light %d'%j,l);o.location=(x,y,.35)
# Preserve contact sparks and original compositor. Add a modest native optical glow
# to original output, intensified in B03/B06 only, using environment driver.
if s.node_tree:
 nt=s.node_tree;comp=next(n for n in nt.nodes if n.type=='COMPOSITE')
 old=comp.inputs['Image'].links[0].from_socket
 glow=nt.nodes.new('CompositorNodeGlare');glow.name='ENV14 optical glow';glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.inputs['Threshold'].default_value=3.1;glow.inputs['Size'].default_value=.68;glow.inputs['Strength'].default_value=.22
 dr=glow.inputs['Strength'].driver_add('default_value');dr.driver.expression='.48 if 1015<=frame<1089 else (.34 if 1116<=frame<1154 else .18)'
 nt.links.new(old,glow.inputs['Image']);nt.links.new(glow.outputs[0],comp.inputs['Image'])
# Exact range and 12 spp; no camera/pose writes.
s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
s.render.filepath=str(out.parent/'render/f')
after=fp()
assert before==after,(before,after)
orphans=[]
for a in bpy.data.actions:
 if a.users==0 and not a.use_fake_user and not a.library:
  orphans.append(a.name);a.use_fake_user=True
s.frame_set(990);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
receipt={'input':source,'output':str(out),'before':before,'after':after,'hidden_env':hidden,'added_objects':len(col.objects),'orphan_actions_preserved':orphans,'cloud_slit_anchor_world_dirs':[(f,list(d)) for f,d in zip(keys,dirs)],'frame_range':[990,1383],'resolution':[960,540],'samples':12}
(W/'logs/build-receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False))
print('ENV14_SHIELD_PATCH_OK',len(col.objects),before,flush=True)
