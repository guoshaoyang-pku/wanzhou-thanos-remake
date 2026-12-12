"""ENVC: environment/lighting/compositor-only patch for CLASH R4 (4K f487-f729).
Blender -b clash_R4_final.blend --disable-autoexec --python-exit-code 1 --python apply_env.py -- OUTPUT.blend [verify]
Never writes the input. Characters, weapons, cameras, actions, markers, FX objects and linked data are fingerprinted
before/after over all 243 frames and must be identical.
"""
import bpy,sys,json,math,random,hashlib,array
from pathlib import Path
from mathutils import Vector,noise
args=sys.argv[sys.argv.index('--')+1:]
W=Path(__file__).resolve().parents[1];s=bpy.context.scene
source=bpy.data.filepath
assert (s.frame_start,s.frame_end)==(487,729)
CUTS=[487,563,588,702,707]
assert [(m.frame) for m in sorted(s.timeline_markers,key=lambda x:x.frame) if m.camera]==CUTS
OLD_LIGHTS=('warm rear key','edge sky','cool weak camera fill','R2 warm rear sunset','R2 north sun edge','R3 warm sun through ruins','R2 face soft fill')
def old_env(o):
 if o.library or o.override_library:return False
 if o.type=='LIGHT':return o.name in OLD_LIGHTS
 if o.type!='MESH':return False
 return o.name=='stage plane flat z=0' or o.name.startswith(('R2 fractured rubble','R2 low moving dust','R2 world cloud dome','R3 ','R4 E far fractured tower'))
def new_env(o):return o.name.startswith('ENVC ')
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
 acts=[]
 for a in sorted(bpy.data.actions,key=lambda a:a.name_full):
  if a.name.startswith('ENVC '):continue
  for la in a.layers:
   for st in la.strips:
    for bag in st.channelbags:
     for fc in sorted(bag.fcurves,key=lambda f:(f.data_path,f.array_index)):
      acts.append((a.name_full,bag.slot_handle,fc.data_path,fc.array_index,fc.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in fc.keyframe_points]))
 s.frame_set(487);objs=protected();g=[];mats={};seen=set();structure=[]
 for o in objs:
  structure.append((o.name_full,o.type,o.parent.name_full if o.parent else None,o.library.filepath if o.library else None,bool(o.override_library),o.data.name_full if o.data else None,[(c.name,c.type,c.target.name_full if hasattr(c,'target') and c.target else None,getattr(c,'subtarget','')) for c in o.constraints]))
  if o.type=='MESH':
   me=o.data
   if me.as_pointer() not in seen:
    seen.add(me.as_pointer());a=array.array('f',[0])*(len(me.vertices)*3);me.vertices.foreach_get('co',a);b=array.array('i',[0])*len(me.loops);me.loops.foreach_get('vertex_index',b);g.append((me.name_full,len(me.vertices),len(me.polygons),hashlib.sha256(a.tobytes()+b.tobytes()).hexdigest(),[m.name_full if m else None for m in me.materials]))
   for m in me.materials:
    if m and (m.name_full,m.library.filepath if m.library else '') not in mats:mats[(m.name_full,m.library.filepath if m.library else '')]=msig(m)
 dyn=[o for o in objs if (o.type in ('CAMERA','ARMATURE') or (o.type=='EMPTY' and (o.animation_data or o.constraints)) or (o.type in ('MESH','LIGHT','CURVE') and (not o.hide_render or o.animation_data or o.constraints)))]
 ph=hashlib.sha256();ch=hashlib.sha256()
 for f in range(s.frame_start,s.frame_end+1):
  s.frame_set(f);c=s.camera;cd=c.data
  ch.update(repr((f,c.name_full,tuple(tuple(r) for r in c.matrix_world),cd.lens,cd.shift_x,cd.shift_y,cd.sensor_width,cd.clip_start,cd.clip_end,cd.dof.use_dof,cd.dof.focus_distance)).encode())
  v0=array.array('f')
  for o in dyn:
   v0.extend(v for r in o.matrix_world for v in r);v0.append(float(o.hide_render))
   if o.type=='ARMATURE':
    for b in o.pose.bones:v0.extend(v for r in b.matrix for v in r)
   if o.type=='LIGHT':v0.append(o.data.energy)
  ph.update(v0.tobytes())
 return {'protected_objects':len(objs),'sampled_dynamic_objects':len(dyn),'material_count':len(mats),'structure':digest(structure),'mesh_data':digest(g),'materials':digest(sorted(mats.items())),'actions':digest(acts),'pose_all_243':ph.hexdigest(),'camera_all_243':ch.hexdigest(),'markers':digest(sorted((m.frame,m.name,m.camera.name_full if m.camera else None) for m in s.timeline_markers)),'linked_libraries':[(l.name,bpy.path.abspath(l.filepath),sha(bpy.path.abspath(l.filepath))) for l in bpy.data.libraries]}
if args and args[0]=='verify':
 print('ENVC_FINGERPRINT',json.dumps(fp(),sort_keys=True),flush=True);sys.exit(0)
out=Path(args[0]).resolve();out.parent.mkdir(parents=True,exist_ok=True);assert out!=Path(source).resolve()
col=bpy.data.collections.new('ENVC | clash backlit battlefield');s.collection.children.link(col)
exec((W/'src/helpers.py').read_text())
rng=random.Random(48729)
before=fp();s.frame_set(487)
# ---------------------------------------------------------------- hide obsolete sky / lamps / volumes
hidden=[]
for o in list(s.objects):
 if not old_env(o):continue
 if o.type=='LIGHT' or o.name=='R2 world cloud dome' or o.name.startswith('R2 low moving dust') or o.name in ('R3 distant smoky air east','R3 low warm dust east','R3 mid dusty horizon north','R3 mid dusty horizon south'):
  assert not (o.animation_data and o.animation_data.action)
  o.hide_render=True;hidden.append(o.name)
SUN=Vector((.30,.88,.36)).normalized()   # direction TO the low sun (backlight for B/C/D/E, right-rear for A close-up)
# ---------------------------------------------------------------- materials
def ground_mat(name):
 gm,nt=mat(name);p,xyz=geom(nt)
 warp=texnoise(nt,vm(nt,'MULTIPLY',p,(.33,.41,1)),1.0,3,.62)
 q=vm(nt,'ADD',p,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(2.8,2.8,.2)))
 broad=texnoise(nt,vm(nt,'MULTIPLY',q,(.36,.55,1)),.9,4,.68).outputs['Fac']
 mid=texnoise(nt,q,3.3,4,.66).outputs['Fac']
 fine=texnoise(nt,p,27,3,.70).outputs['Fac']
 stone=texnoise(nt,vm(nt,'MULTIPLY',q,(1.0,.8,1)),12.,2,.67).outputs['Fac']
 scorch=texnoise(nt,vm(nt,'MULTIPLY',q,(.21,.27,1)),1.0,5,.72).outputs['Fac']
 base=ramp(nt,broad,[(.12,(.010,.010,.012,1)),(.33,(.020,.020,.022,1)),(.50,(.042,.039,.036,1)),(.68,(.085,.076,.066,1)),(.86,(.15,.14,.13,1))])
 mottle=ramp(nt,mid,[(.12,(.45,.45,.48,1)),(.47,(.83,.80,.77,1)),(.72,(1.25,1.18,1.09,1)),(.90,(1.55,1.48,1.40,1))])
 soil=mix(nt,1,base,mottle,'MULTIPLY')
 # pale ash drifts (source A shows light grey ash patches between dark rubble)
 ash=mul(nt,smooth(nt,mid,.62,.80),smooth(nt,broad,.45,.70))
 soil=mix(nt,mul(nt,ash,.75),soil,(.20,.195,.19,1))
 chips=mul(nt,smooth(nt,stone,.62,.76),smooth(nt,mid,.30,.57))
 soil=mix(nt,mul(nt,chips,.6),soil,(.012,.012,.013,1))
 # irregular burn scars: domain warped low-frequency blobs, soot black with faint ember rims
 burn=smooth(nt,scorch,.60,.70)
 soil=mix(nt,mul(nt,burn,.85),soil,(.006,.0055,.005,1))
 rim=mul(nt,smooth(nt,scorch,.585,.605),sub(nt,1,smooth(nt,scorch,.607,.63)))
 bs=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nt,soil,bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.96;bs.inputs['Specular IOR Level'].default_value=.10
 ember=mul(nt,mul(nt,rim,smooth(nt,fine,.55,.75)),1.0)
 bs.inputs['Emission Color'].default_value=(1,.22,.03,1);link(nt,mul(nt,ember,.9),bs.inputs['Emission Strength'])
 b1=nt.nodes.new('ShaderNodeBump');link(nt,fine,b1.inputs['Height']);b1.inputs['Strength'].default_value=.45;b1.inputs['Distance'].default_value=.025
 b2=nt.nodes.new('ShaderNodeBump');link(nt,add(nt,mul(nt,mid,.24),mul(nt,chips,.76)),b2.inputs['Height']);b2.inputs['Strength'].default_value=.6;b2.inputs['Distance'].default_value=.07;link(nt,b1.outputs[0],b2.inputs['Normal']);link(nt,b2.outputs[0],bs.inputs['Normal'])
 o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,bs.outputs[0],o.inputs['Surface']);return gm
gm=ground_mat('scorched ash and rubble ground')
rock=simple('broken charcoal basalt',(.008,.009,.011),(.05,.046,.042),.0,3.5)
ruin_near=simple('burnt masonry near',(.010,.011,.013),(.045,.043,.041),.0,1.3)
ruin_mid=simple('smoke stained masonry mid',(.016,.018,.022),(.055,.056,.060),.02,1.1)
ruin_far=simple('distant blue grey ruins',(.05,.06,.075),(.10,.11,.13),.10,.8)
rebar=simple('dark oxidised rebar',(.02,.012,.008),(.06,.035,.02),.0,6)
def setmat(o,m):
 assert not o.data.library and o.data.users==1,(o.name,o.data.users)
 o.data.materials.clear();o.data.materials.append(m)
remat=[]
for o in list(s.objects):
 if not old_env(o) or o.type!='MESH' or o.hide_render and not (o.animation_data and o.animation_data.action):continue
 n=o.name;m0=o.data.materials[0].name if o.data.materials else ''
 if n in ('stage plane flat z=0','R3 foreground eroded earth'):m=gm
 elif 'rebar' in n:m=rebar
 elif n.startswith('R2 fractured rubble') or 'slab' in n:m=rock
 elif n.startswith('R4 E far'):m=ruin_far
 elif m0=='R3 basalt charcoal near':m=ruin_near
 elif m0=='R3 ruin silhouette mid':m=ruin_mid
 elif m0=='R3 dusty broken skyline far':m=ruin_far
 else:continue
 setmat(o,m);remat.append(n)
# ---------------------------------------------------------------- outer terrain and mountains (inside 120 m camera clip)
v=[];faces=[];N=96
for i in range(N):
 a=i*math.tau/N;inner=29.5/max(abs(math.cos(a)),abs(math.sin(a)))
 for k,r in enumerate((inner,inner+8,48,70,96)):
  z=-.01 if k==0 else -.06+.25*k*noise.fractal(Vector((math.cos(a)*r*.12,math.sin(a)*r*.12,4)),1.0,2.,3)
  v.append((r*math.cos(a),r*math.sin(a),z))
for i in range(N):
 j=(i+1)%N
 for k in range(4):faces.append((i*5+k,j*5+k,j*5+k+1,i*5+k+1))
mesh('outer ground continuation',v,faces,gm)
def radial_ridge(name,r,amp,base,lo,hi,em,seed,sharp=1.0):
 mm=simple(name,lo,hi,em,.55);vs=[];fs=[];N=240
 for i in range(N):
  a=i*math.tau/N;x=math.cos(a);y=math.sin(a)
  h=base+amp*max(0,.45+.55*noise.fractal(Vector((x*3.2,y*3.2,seed)),1.,2.,5)*sharp+.10*math.sin(a*13+seed))
  for j in range(5):
   t=j/4;rr=r-9*(1-t)
   vs.append((x*rr,y*rr,-.5+(h+.5)*t**1.3))
 for i in range(N):
  k=(i+1)%N
  for j in range(4):fs.append((i*5+j,k*5+j,k*5+j+1,i*5+j+1))
 return mesh(name,vs,fs,mm)
radial_ridge('dark rocky foothills',58,9,1.5,(.010,.011,.013),(.04,.04,.045),.0,3.3)
radial_ridge('middle hazy mountains',82,19,3,(.035,.042,.055),(.075,.085,.10),.05,7.1,1.25)
radial_ridge('far blue grey range',108,30,6,(.085,.10,.125),(.13,.15,.18),.25,5.4,1.35)
# ---------------------------------------------------------------- ruined lattice towers (source C/D/E right side)
tv=[];tf=[]
def beam(p0,p1,w):
 p0=Vector(p0);p1=Vector(p1);d=(p1-p0);L=d.length;q=d.to_track_quat('Z','Y');k=len(tv)
 for z in (0,L):
  for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):tv.append(tuple(p0+q@Vector((sx*w/2,sy*w/2,z))))
 for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:tf.append(tuple(k+i for i in f))
def lattice_tower(cx,cy,H,base,top,levels,seed):
 r=random.Random(seed);hw=lambda z:(base+(top-base)*z/H)/2
 legs=[(-1,-1),(1,-1),(1,1),(-1,1)];hs=[H*r.uniform(.72,1.0) for _ in legs]
 for (sx,sy),h in zip(legs,hs):
  beam((cx+sx*hw(0),cy+sy*hw(0),-.3),(cx+sx*hw(h),cy+sy*hw(h),h),.32)
 for lv in range(1,levels+1):
  z=H*lv/(levels+.6)
  for i in range(4):
   if r.random()<.18 or z>min(hs[i],hs[(i+1)%4]):continue
   (ax,ay),(bx,by)=legs[i],legs[(i+1)%4];w=hw(z);zz=z-H/(levels+.6)
   beam((cx+ax*w,cy+ay*w,z),(cx+bx*w,cy+by*w,z),.22)
   if r.random()<.7:beam((cx+ax*hw(zz),cy+ay*hw(zz),zz),(cx+bx*w,cy+by*w,z),.13)
 # snapped cantilever arms at the top
 for i in range(3):
  z=H*r.uniform(.55,.95);a=r.uniform(0,math.tau);L=r.uniform(2,4.5)
  beam((cx,cy,z),(cx+L*math.cos(a),cy+L*math.sin(a),z+r.uniform(-1.2,1.0)),.18)
lattice_tower(31,6,22,6.5,3.2,8,11)
lattice_tower(26,-24,15,5,2.6,6,12)
lattice_tower(-36,8,17,5.5,2.8,6,13)
lattice_tower(4,46,20,6,3,7,14)
mesh('ruined lattice towers',tv,tf,ruin_far)
tv.clear();tf.clear()
# broken scaffold frames at mid distance behind A close-up (-x side) and C right side
for cx,cy,h in [(-17,-5,7),(-21,3,9),(-15,9,6),(20,-3,6.5)]:
 lattice_tower(cx,cy,h,3.2,2.4,3,int(cx*7+cy))
mesh('mid distance broken scaffolds',tv,tf,ruin_mid)
# ---------------------------------------------------------------- rubble outside the combat lane
vr=[];fr=[]
for i in range(520):
 a=rng.uniform(0,math.tau);r=rng.uniform(6.0,26);x=r*math.cos(a);y=r*math.sin(a)
 if abs(y)<3.2 and -7<x<5:continue
 rr=rng.uniform(.06,.32)*(1+.6*(r>14));sx=rr*rng.uniform(.8,1.6);sy=rr*rng.uniform(.65,1.25);sz=rr*rng.uniform(.22,.62);k=len(vr);ang=rng.uniform(0,math.tau)
 for j in range(6):
  q=ang+j*math.tau/6;u=rng.uniform(.7,1.2);vr.append((x+sx*u*math.cos(q),y+sy*u*math.sin(q),-.02))
 for j in range(6):
  q=ang+j*math.tau/6+.22;vr.append((x+sx*.52*math.cos(q),y+sy*.52*math.sin(q),sz*rng.uniform(.5,1.1)))
 vr.append((x+.1*sx,y-.2*sy,sz*1.12))
 for j in range(6):
  h=(j+1)%6;fr.extend([(k+j,k+h,k+6+h,k+6+j),(k+6+j,k+6+h,k+12)])
mesh('peripheral stone chips',vr,fr,rock)
# ---------------------------------------------------------------- world: camera-ray sky + separate modest ambient
world=bpy.data.worlds.new('ENVC backlit storm sky');world.use_nodes=True;s.world=world
nt=world.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord')
n0=nt.nodes.new('ShaderNodeVectorMath');n0.operation='NORMALIZE';link(nt,tc.outputs['Normal'],n0.inputs[0])
direction=vm(nt,'MULTIPLY',n0.outputs[0],(-1.,-1.,-1.))   # ENV14 diagnostic: World Normal = -camera ray
sep=nt.nodes.new('ShaderNodeSeparateXYZ');link(nt,direction,sep.inputs[0]);elev=sep.outputs['Z']
def shot_value(label,values):
 n=nt.nodes.new('ShaderNodeValue');n.label=label;n.name=label;n.outputs[0].default_value=float(values[0])
 d=n.outputs[0].driver_add('default_value');e=str(float(values[-1]))
 for f,val in reversed(list(zip(CUTS[1:],values[:-1]))):e='(%s if frame<%d else %s)'%(float(val),f,e)
 d.driver.expression=e;return n.outputs[0]
def ray(f,u,v):
 s.frame_set(f);cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
 return (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized()
# Sky glow direction is the fixed sun except in B, where the actor covers the true sun position: there the visible
# solar opening is authored just left of her head (source f585 puts it beside the head). C/D: glow pulled to
# the upper-left frame area where the source shows the bright sky (f640/f690/f704); the sun lamp itself never moves.
SKY=[SUN,ray(580,.40,.74),ray(690,.30,.92),ray(704,.12,.78),SUN];s.frame_set(487)
comb=nt.nodes.new('ShaderNodeCombineXYZ')
for i,k in enumerate('XYZ'):link(nt,shot_value('sky dir '+k,[d[i] for d in SKY]),comb.inputs[i])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';link(nt,direction,dot.inputs[0]);link(nt,comb.outputs[0],dot.inputs[1])
dist=mul(nt,sub(nt,1,dot.outputs['Value']),2)        # 0 at sun, 4 opposite
p0=vm(nt,'MULTIPLY',direction,(4.2,4.2,9.0));warp=texnoise(nt,p0,.8,2,.56)
q=vm(nt,'ADD',direction,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(.09,.09,.05)))
large=texnoise(nt,vm(nt,'MULTIPLY',q,(4.0,4.0,9.5)),1,4,.58).outputs['Fac']
small=texnoise(nt,vm(nt,'MULTIPLY',q,(13.,13.,24.)),1,3,.6).outputs['Fac']
density=add(nt,mul(nt,large,.75),mul(nt,small,.25))
grey=ramp(nt,density,[(.18,(.12,.122,.13,1)),(.36,(.065,.068,.078,1)),(.52,(.030,.033,.040,1)),(.70,(.012,.014,.019,1))])
grey=mix(nt,1,grey,(1.,1.,1.,1),'MULTIPLY')
lit=ramp(nt,density,[(.14,(4.6,3.9,3.0,1)),(.30,(3.2,2.7,2.1,1)),(.42,(1.6,1.36,1.08,1)),(.52,(.42,.37,.32,1)),(.66,(.09,.085,.085,1))])
width=shot_value('sky glow width',[.55,.62,1.5,1.6,1.3])
zone=mathn(nt,'EXPONENT',mul(nt,dist,mathn(nt,'DIVIDE',-3.4,width)))
openbias=shot_value('cloud opening bias',[.55,.40,.55,.55,.55])
openmask=smooth(nt,add(nt,mul(nt,zone,mul(nt,openbias,1.727)),mul(nt,sub(nt,openbias,density),1.1)),.12,.86)
c=mix(nt,openmask,grey,lit)
# low horizon haze band: bright warm-grey near the sun side, cool slate elsewhere
hb=mathn(nt,'EXPONENT',mul(nt,mathn(nt,'MAXIMUM',elev,0.),-9.))
hcol=mix(nt,smooth(nt,dot.outputs['Value'],-.2,.9),(.14,.15,.17,1),(1.25,1.05,.82,1))
c=mix(nt,mul(nt,hb,.55),c,hcol)
# zenith darkening (dark storm ceiling in A, as in source)
c=mix(nt,mul(nt,smooth(nt,elev,.35,.85),mul(nt,sub(nt,1,zone),.7)),c,(.02,.024,.03,1))
core=mathn(nt,'EXPONENT',mul(nt,dist,-140.))
halo=mathn(nt,'EXPONENT',mul(nt,dist,-18.))
power=shot_value('sun power',[2.,16.,7.,5.,8.])
sunrad=mul(nt,add(nt,core,mul(nt,halo,.22)),mul(nt,sub(nt,1,mul(nt,smooth(nt,density,.45,.8),.6)),power))
c=mix(nt,1,c,mix(nt,1,(1,.86,.66,1),sunrad,'MULTIPLY'),'ADD')
visible=nt.nodes.new('ShaderNodeBackground');visible.name='ENVC visible sky';link(nt,c,visible.inputs[0]);link(nt,shot_value('sky exposure',[1.0,.62,1.2,2.6,1.45]),visible.inputs[1])
ambient=nt.nodes.new('ShaderNodeBackground');ambient.name='ENVC illumination';ambient.inputs[0].default_value=(.24,.235,.235,1);ambient.inputs[1].default_value=.55
lp=nt.nodes.new('ShaderNodeLightPath');mixsh=nt.nodes.new('ShaderNodeMixShader');link(nt,lp.outputs['Is Camera Ray'],mixsh.inputs[0]);link(nt,ambient.outputs[0],mixsh.inputs[1]);link(nt,visible.outputs[0],mixsh.inputs[2])
oo=nt.nodes.new('ShaderNodeOutputWorld');link(nt,mixsh.outputs[0],oo.inputs[0])
# ---------------------------------------------------------------- lights (world fixed, no camera-follow)
sunl=sun('low warm backlight sun',tuple(-SUN),3.2,(1,.80,.56),.06)
area('rear warm rim',tuple(SUN*9+Vector((0,0,1.6))),(0,0,1.3),2200,(1,.76,.48),3.0)
fill=area('camera side soft fill',(-4.5,-7.5,3.2),(0,0,1.4),520,(1,.93,.86),7.0)
# per-shot fill: full for A/B (Eldreda face), lower for C/E backlit chase, D keeps Thanos face readable
d=fill.data.driver_add('energy');d.driver.expression='520.0 if frame<588 else (300.0 if frame<702 else (420.0 if frame<707 else 230.0))'
area('left soft fill for A close-up',(-9,-1.5,2.6),(-3,.5,1.3),260,(1,.94,.88),5.0)
area('cool overhead sky bounce',(1,-1,9),(0,0,0),260,(.78,.84,1),9.0)
# ---------------------------------------------------------------- volumes: aerial perspective, sun-side haze, low dust
def box(name,center,dim,mm):
 x,y,z=center;dx,dy,dz=[i/2 for i in dim]
 vs=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
mm,nt=mat('distance layered dust air');p,sp=geom(nt)
r=mathn(nt,'SQRT',add(nt,mul(nt,sp['X'],sp['X']),mul(nt,sp['Y'],sp['Y'])));rampout=smooth(nt,r,6,30);zmask=sub(nt,1,smooth(nt,sp['Z'],1.5,13))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.12,.12,.3)),1.2,3,.66).outputs['Fac']
fac=mul(nt,mul(nt,rampout,zmask),add(nt,.35,mul(nt,n,.9)))
vs_=nt.nodes.new('ShaderNodeVolumeScatter');vs_.inputs['Color'].default_value=(.72,.70,.68,1);vs_.inputs['Anisotropy'].default_value=.55;link(nt,mul(nt,fac,.019),vs_.inputs['Density'])
ab=nt.nodes.new('ShaderNodeVolumeAbsorption');ab.inputs['Color'].default_value=(.35,.33,.32,1);link(nt,mul(nt,fac,.0025),ab.inputs['Density'])
sh=nt.nodes.new('ShaderNodeAddShader');link(nt,vs_.outputs[0],sh.inputs[0]);link(nt,ab.outputs[0],sh.inputs[1])
oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,sh.outputs[0],oo.inputs['Volume']);box('far aerial dust',(0,0,10),(200,200,24),mm)
mm,nt=mat('low moving dust belt');p,sp=geom(nt);rad=mathn(nt,'SQRT',add(nt,mul(nt,sp['X'],sp['X']),mul(nt,sp['Y'],sp['Y'])))
zmask=sub(nt,1,smooth(nt,sp['Z'],.15,2.6));edge=mul(nt,smooth(nt,rad,3.5,8),sub(nt,1,smooth(nt,rad,22,28)))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.22,.22,.6)),1.3,3,.66);n.noise_dimensions='4D';dr=n.inputs['W'].driver_add('default_value');dr.driver.expression='frame*.014'
fac=mul(nt,mul(nt,zmask,edge),smooth(nt,n.outputs['Fac'],.25,.78))
vs_=nt.nodes.new('ShaderNodeVolumeScatter');vs_.inputs['Color'].default_value=(.74,.68,.60,1);vs_.inputs['Anisotropy'].default_value=.5;link(nt,mul(nt,fac,.045),vs_.inputs['Density'])
oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,vs_.outputs[0],oo.inputs['Volume']);box('ground dust belt',(0,0,1.4),(60,60,3.2),mm)
# fires + dark smoke well outside combat area (A background on -x side; C/E background on +x/+y side)
def fire(cx,cy,z,h,rr,j):
 mm,nt=mat('soft hot gas %d'%j);g,sp=geom(nt)
 t=mathn(nt,'DIVIDE',sub(nt,sp['Z'],z),h);wind=mul(nt,mul(nt,t,t),rr*.38)
 px=sub(nt,sub(nt,sp['X'],cx),wind);py=sub(nt,sp['Y'],cy);wd=add(nt,.25,mul(nt,sub(nt,1,smooth(nt,t,.18,1.10)),.75))
 rad=mathn(nt,'DIVIDE',add(nt,mul(nt,px,px),mul(nt,py,py)),mul(nt,mul(nt,wd,wd),rr*rr))
 radial=mathn(nt,'EXPONENT',mul(nt,rad,-2.15));height=mul(nt,smooth(nt,t,-.06,.10),sub(nt,1,smooth(nt,t,.43,1.07)))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(4.,4.,4.8)),1,3.5,.66);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*.17+%s'%(j*1.91)
 turb=smooth(nt,n.outputs['Fac'],.26,.71);fac=mul(nt,mul(nt,radial,height),mul(nt,turb,turb))
 v=nt.nodes.new('ShaderNodeVolumePrincipled')
 for a in ('Density Attribute','Color Attribute','Temperature Attribute'):
  if a in v.inputs:v.inputs[a].default_value=''
 v.inputs['Density'].default_value=0;link(nt,ramp(nt,t,[(0,(1,.55,.17,1)),(.27,(1,.20,.025,1)),(.62,(1,.075,.006,1)),(1,(.42,.018,.001,1))]),v.inputs['Emission Color']);link(nt,mul(nt,fac,30),v.inputs['Emission Strength'])
 oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,v.outputs[0],oo.inputs['Volume']);box('soft fire %d'%j,(cx,cy,z+h*.43),(rr*3.1,rr*2.8,h*1.65),mm)
def smoke(cx,cy,z,j,scale=1.):
 mm,nt=mat('dark rising smoke %d'%j);g,sp=geom(nt);center=(cx+.5*scale,cy,z+2.9*scale);dim=(2.8*scale,2.5*scale,6.2*scale)
 profile=gauss(nt,sp,center,(.9*scale,.8*scale,2.0*scale))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(1.1/scale,1.1/scale,.7/scale)),1.3,3.5,.68);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*.018+%s'%j
 fac=mul(nt,profile,add(nt,.2,smooth(nt,n.outputs['Fac'],.26,.76)))
 a=nt.nodes.new('ShaderNodeVolumeAbsorption');a.inputs['Color'].default_value=(.15,.14,.13,1);link(nt,mul(nt,fac,.7/scale),a.inputs['Density'])
 b=nt.nodes.new('ShaderNodeVolumeScatter');b.inputs['Color'].default_value=(.3,.29,.28,1);b.inputs['Anisotropy'].default_value=.3;link(nt,mul(nt,fac,.25/scale),b.inputs['Density'])
 sh=nt.nodes.new('ShaderNodeAddShader');link(nt,a.outputs[0],sh.inputs[0]);link(nt,b.outputs[0],sh.inputs[1]);oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,sh.outputs[0],oo.inputs['Volume']);box('smoke %d'%j,center,dim,mm)
FIRES=[(-13.5,-4.0,.9,.5),(-11.0,5.5,.7,.42),(-19.0,1.0,1.1,.6),(15.0,7.5,1.0,.55),(11.5,14.0,.8,.45),(19.0,-6.0,.9,.5),(6.0,-12.0,.7,.4)]
for j,(x,y,h,rr) in enumerate(FIRES):
 fire(x,y,0.,h,rr,j);smoke(x,y,0.,j,1.0+.25*(j%3))
 l=bpy.data.lights.new('ENVC fire light %d'%j,'POINT');l.color=(1,.28,.04);l.energy=40;l.shadow_soft_size=.6;o=obj('fire light %d'%j,l);o.location=(x,y,.4)
# ---------------------------------------------------------------- compositor: grade, glow, per-frame negative / mono / flash events
# The R4 timing-proxy nodes (linear-light invert etc.) stay in the tree with their keys untouched but are no longer
# wired to Composite; ENVC re-implements f666-671, f680 and the source's second burst f693-696 with frame drivers.
nt=s.node_tree;comp=next(n for n in nt.nodes if n.type=='COMPOSITE');rl=next(n for n in nt.nodes if n.type=='R_LAYERS')
for l in list(comp.inputs['Image'].links):nt.links.remove(l)
def drv(sock,expr):d=sock.driver_add('default_value');d.driver.expression=expr
glow=nt.nodes.new('CompositorNodeGlare');glow.name='ENVC optical glow';glow.glare_type='FOG_GLOW';glow.quality='HIGH';glow.inputs['Threshold'].default_value=1.6;glow.inputs['Size'].default_value=.7;glow.inputs['Strength'].default_value=.28
grade=nt.nodes.new('CompositorNodeColorBalance');grade.name='ENVC grade';grade.correction_method='LIFT_GAMMA_GAIN'
grade.lift=(1.0,1.0,1.02);grade.gamma=(1.0,.99,.97);grade.gain=(1.02,1.0,.97)
desat=nt.nodes.new('CompositorNodeHueSat');desat.name='ENVC mild desaturation';desat.inputs['Saturation'].default_value=.80
nt.links.new(rl.outputs['Image'],glow.inputs['Image']);nt.links.new(glow.outputs[0],grade.inputs['Image']);nt.links.new(grade.outputs[0],desat.inputs['Image'])
NEG='frame in (666,667,693,694)';MONO='frame in (668,669,670,695,696)';FLASH='frame in (671,680)'
# photographic negative: invert in a Reinhard-like perceptual space, x/(x+k) -> 1-t, which is k*k/x in linear light
K=.15
div=nt.nodes.new('CompositorNodeMixRGB');div.name='ENVC perceptual negative';div.blend_type='DIVIDE';div.use_clamp=True;div.inputs[0].default_value=1;div.inputs[1].default_value=(K*K,K*K,K*K,1)
nt.links.new(desat.outputs[0],div.inputs[2])
nsat=nt.nodes.new('CompositorNodeHueSat');nsat.name='ENVC negative desaturate';nsat.inputs['Saturation'].default_value=.2;nsat.inputs['Value'].default_value=1.0
nt.links.new(div.outputs[0],nsat.inputs['Image'])
ntint=nt.nodes.new('CompositorNodeMixRGB');ntint.name='ENVC cold negative tint';ntint.blend_type='MULTIPLY';ntint.inputs[0].default_value=1;ntint.inputs[2].default_value=(.62,.82,1.08,1)
nt.links.new(nsat.outputs[0],ntint.inputs[1])
negmix=nt.nodes.new('CompositorNodeMixRGB');negmix.name='ENVC negative frames f666-667 f693-694';drv(negmix.inputs[0],'1.0 if %s else 0.0'%NEG)
nt.links.new(desat.outputs[0],negmix.inputs[1]);nt.links.new(ntint.outputs[0],negmix.inputs[2])
mono=nt.nodes.new('CompositorNodeHueSat');mono.name='ENVC high-key mono f668-670 f695-696'
drv(mono.inputs['Saturation'],'0.0 if %s else 1.0'%MONO);drv(mono.inputs['Value'],'2.15 if %s else 1.0'%MONO)
nt.links.new(negmix.outputs[0],mono.inputs['Image'])
flash=nt.nodes.new('CompositorNodeMixRGB');flash.name='ENVC white flash f671 f680';flash.inputs[2].default_value=(12,12,12,1);drv(flash.inputs[0],'1.0 if %s else 0.0'%FLASH)
nt.links.new(mono.outputs[0],flash.inputs[1]);nt.links.new(flash.outputs[0],comp.inputs['Image'])
# ---------------------------------------------------------------- render settings
s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.eevee.volumetric_samples=48;s.eevee.volumetric_tile_size='8';s.eevee.volumetric_end=130;s.eevee.use_volumetric_shadows=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.filepath=str(W/'render/f_')
after=fp()
assert before==after,(before,after)
orphans=[]
for a in bpy.data.actions:
 if a.users==0 and not a.use_fake_user and not a.library:orphans.append(a.name);a.use_fake_user=True
s.frame_set(487);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
receipt={'input':source,'input_sha256':sha(source),'output':str(out),'fingerprint_before':before,'fingerprint_after':after,'hidden_old_env':hidden,'rematerialled_old_env':remat,'added_objects':len(col.objects),'orphan_actions_preserved':orphans,'sun_direction':list(SUN),'sky_dirs_per_shot':[list(d) for d in SKY],'frame_range':[487,729],'resolution':[960,540],'samples':12}
(W/'logs').mkdir(exist_ok=True);(W/'logs/build-receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False))
print('ENVC_PATCH_OK',len(col.objects),flush=True)
if len(args)>1:
 sd=Path(args[1]);sd.mkdir(parents=True,exist_ok=True)
 for f in [int(x) for x in args[2].split(',')]:
  s.frame_set(f);s.render.filepath=str(sd/f'f_{f:04d}.png');bpy.ops.render.render(write_still=True)
 print('ENVC_SAMPLES_OK',flush=True)
