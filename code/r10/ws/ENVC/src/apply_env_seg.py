"""ENVC environment/lighting/compositor patch for SEG1 (f332-486) and SEG2 (f730-989), same style as CLASH apply_env.py.
Blender -b INPUT.blend --disable-autoexec --python-exit-code 1 --python apply_env_seg.py -- seg1|seg2 OUTPUT.blend [sampledir f,f,...]
Blender -b X.blend --disable-autoexec --python apply_env_seg.py -- seg1|seg2 verify
Cameras, characters, weapons, FX objects/lights, actions, markers and linked libraries are fingerprinted over every frame.
Per-shot values (sky glow direction, sun lamp direction, camera-side fill) are constants inside each shot, switched at cuts
with frame drivers. Rubble, fires and towers are placed procedurally *away* from every sampled actor bone and camera path.
"""
import bpy,sys,json,math,random,hashlib,array
from pathlib import Path
from mathutils import Vector,noise
args=sys.argv[sys.argv.index('--')+1:];SEG=args[0];assert SEG in ('seg1','seg2','seg5','seg3','seg4','seg6')
W=Path(__file__).resolve().parents[1];s=bpy.context.scene;source=bpy.data.filepath
CFG={
 'seg1':dict(range=(332,486),cuts=[332,363,405],
  old_lights=('SEG1 neutral back rim','SEG1 soft front'),ground=('SEG1 neutral floor',),rock_objs=(),hide_objs=(),outer=False,
  # (frame,u,v) of visible sky glow per shot; sun power, glow width, sky exposure, fill W
  sky=[(384,.18,.95),(384,.18,.95),(446,.20,.95)],power=[3,10,1.5],width=[.65,.65,.8],expo=[.8,.4,.6],fill=[420,360,520],cool=[0,0,1],towers=[(446,.86,46,22)],fog=.007,dust=.012,
  lamp_from=[1,1,2]),
 'seg2':dict(range=(730,989),cuts=[730,761,779,796,836,852,955],
  old_lights=('hero key','rim','warm backlight'),ground=('ground',),rock_objs=('debris scattered outside fighting area',),
  hide_objs=('far ridge','broken columns','broken cross beam','debris scattered outside fighting area'),outer=True,
  sky=[(745,.80,.80),(770,.25,.90),(787,.20,.90),(816,.30,.90),(844,.12,.85),(903,.20,.95),(972,.15,.85)],
  power=[8,5,5,5,10,2,7],width=[1.2,1.2,1.2,1.5,1.0,1.4,1.4],expo=[1.0,1.6,1.6,1.9,1.8,1.4,2.2],fill=[420,520,520,360,360,520,360],cool=[0,0,0,0,0,1,0],towers=[(760,.78,46,22),(903,.86,44,21)],fog=.010,dust=.012,
  lamp_from=[0,1,2,3,4,5,6]),
 'seg5':dict(range=(2492,2979),cuts=[2492,2536,2605,2685,2799,2888,2919],
  old_lights=('hero key','rim','warm backlight'),ground=('ground',),rock_objs=(),hide_objs=(),outer=True,
  sky=[(2514,.85,.85),(2540,.75,.90),(2645,.15,.90),(2742,.50,.95),(2843,.80,.90),(2903,.15,.90),(2949,.85,.90)],
  power=[8,8,3,2,7,3,3],width=[1.2,1.1,1.2,1.2,1.1,1.2,1.2],expo=[1.3,1.2,1.0,1.0,1.3,1.1,1.1],fill=[200,420,400,400,360,200,200],fill_dist=[3.0,7.5,7.5,7.5,7.5,3.0,3.0],cool=[0,0,0,0,0,0,0],
  towers=[(2843,.92,55,24)],fog=.010,dust=.015,lamp_from=[0,1,2,3,4,5,6]),
 'seg3':dict(range=(1384,1882),cuts=[1384,1433,1457,1584,1596,1617],
  old_lights=('hero key','rim','warm backlight'),ground=('ground',),rock_objs=(),
  hide_objs=('far ridge','broken columns','broken cross beam','debris scattered outside fighting area'),outer=False,clouds='strong',
  sky=[(1408,.80,.90),(1445,.42,.40),(1500,.10,.88),(1500,.10,.88),(1606,.15,.85),(1625,.50,.35)],
  power=[3,14,12,4,8,8],width=[1.0,.8,1.0,1.0,1.0,.8],expo=[.8,.8,.8,.8,.8,.8],fill=[400,520,520,400,400,420],cool=[0,0,0,0,0,0],
  towers=[(1470,.88,50,20),(1408,.70,55,16)],fog=.006,fog_top=6.0,lamp_zmin=[0,0,0,.8,0,0],fire_clear=11,dust=.02,lamp_from=[0,1,2,2,4,5]),
 'seg4':dict(range=(1883,2491),cuts=[1883,1923,1929,1961,2004,2041,2042,2105,2126,2159,2231,2269,2302,2403,2448,2460],
  old_lights=('SEG4 key','SEG4 neutral reverse','SEG4 rim'),ground=('SEG4 ground',),rock_objs=(),hide_objs=('SEG4 distant landmark',),outer=True,outer_r=44.5,clouds='strong',
  sky=[(1903,.12,.85),(1926,.50,.90),(1945,.50,.80),(1982,.50,.85),(2022,.50,.90),(2022,.50,.90),(2073,.80,.90),(2115,.80,.90),(2142,.50,.90),(2195,.50,.90),(2250,.15,.90),(2285,.15,.90),(2352,.50,.90),(2425,.40,.95),(2454,.50,.90),(2476,.10,.95)],
  power=[10,2,6,4,2,2,6,4,5,4,6,6,6,4,2,6],width=[1.1,1.0,1.1,1.0,1.0,1.0,1.1,1.0,1.0,1.0,1.1,1.1,1.3,1.1,1.0,1.1],
  expo=[.9,.6,.8,.7,.6,.6,.8,.7,.9,.8,.9,.9,.9,.8,.8,.9],
  fill=[400,400,400,400,400,400,200,200,400,420,420,200,420,420,420,520],fill_dist=[7.5]*6+[3.0,3.0]+[7.5]*3+[3.0]+[7.5]*4,
  tint=[(1,1,1)]*2+[(.66,.46,1.0)]*6+[(.84,.70,1.0)]+[(1,1,1)]*7,cool=[0]*16,ridge_hf=.035,
  towers=[(2195,.86,45,20),(1903,.15,50,16)],fog=.006,fog_top=8.0,dust=.016,fire_clear=8,lamp_from=list(range(16))),
 'seg6':dict(range=(2980,3381),cuts=[2980,3030,3090,3123,3244],
  old_lights=('cool fill','warm backlight'),ground=('ground',),rock_objs=(),hide_objs=('purple fog ',),outer=False,clouds='strong',
  center=(0.,0.),shot_center=[None,(60.,0.),None,None,(60.,0.)],env_skip=[0,1,0,0,1],ridge_hole=(60.,4.,30.),
  sky=[(3005,.80,.85),(3060,.50,.90),(3106,.78,.62),(3183,.82,.90),(3313,.50,.90)],
  power=[8,1,12,10,1],width=[1.1,1.0,1.0,1.2,1.0],expo=[.9,.35,.9,.9,.35],
  fill=[200,260,200,420,260],fill_dist=[3.0,3.0,3.0,7.5,3.0],
  tint=[(1,1,1),(.60,.36,1.0),(1,1,1),(1,1,1),(.60,.36,1.0)],cool=[0]*5,ridge_hf=.035,
  towers=[(3183,.88,45,20)],fog=.008,fog_top=8.0,dust=.015,fire_clear=8,lamp_from=[0,1,2,3,4],
  purple_fog=dict(center=(60.,5.,3.5),dim=(26.,22.,9.)))}[SEG]
F0,F1=CFG['range'];CUTS=CFG['cuts']
assert (s.frame_start,s.frame_end)==(F0,F1)
assert sorted({m.frame for m in s.timeline_markers if m.camera and F0<=m.frame<=F1})==CUTS
def old_env(o):
 if o.library or o.override_library:return False
 if o.type=='LIGHT':return o.name in CFG['old_lights']
 if o.type!='MESH':return False
 return o.name in CFG['ground'] or o.name in CFG['rock_objs'] or o.name.startswith(CFG['hide_objs']) if CFG['hide_objs'] else (o.name in CFG['ground'] or o.name in CFG['rock_objs'])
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
 return [m.name_full,[(n.name,n.bl_idname,[(i.name,vals(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name_full if n.type=='TEX_IMAGE' and n.image else None) for n in sorted(nt.nodes,key=lambda n:n.name)],sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)]
def fp():
 acts=[]
 for a in sorted(bpy.data.actions,key=lambda a:a.name_full):
  if a.name.startswith('ENVC '):continue
  for la in a.layers:
   for st in la.strips:
    for bag in st.channelbags:
     for fc in sorted(bag.fcurves,key=lambda f:(f.data_path,f.array_index)):
      acts.append((a.name_full,bag.slot_handle,fc.data_path,fc.array_index,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in fc.keyframe_points]))
 s.frame_set(F0);objs=protected();g=[];mats={};seen=set();structure=[]
 for o in objs:
  structure.append((o.name_full,o.type,o.parent.name_full if o.parent else None,bool(o.override_library),o.data.name_full if o.data else None,[(c.name,c.type) for c in o.constraints]))
  if o.type=='MESH':
   me=o.data
   if me.as_pointer() not in seen:
    seen.add(me.as_pointer());a=array.array('f',[0])*(len(me.vertices)*3);me.vertices.foreach_get('co',a);b=array.array('i',[0])*len(me.loops);me.loops.foreach_get('vertex_index',b);g.append((me.name_full,len(me.vertices),hashlib.sha256(a.tobytes()+b.tobytes()).hexdigest(),[m.name_full if m else None for m in me.materials]))
   for m in me.materials:
    if m and m.name_full not in mats:mats[m.name_full]=msig(m)
 dyn=[o for o in objs if (o.type in ('CAMERA','ARMATURE') or (o.type=='EMPTY' and (o.animation_data or o.constraints)) or (o.type in ('MESH','LIGHT','CURVE') and (not o.hide_render or o.animation_data or o.constraints)))]
 ph=hashlib.sha256();ch=hashlib.sha256()
 for f in range(F0,F1+1):
  s.frame_set(f);c=s.camera;cd=c.data
  ch.update(repr((f,c.name_full,tuple(tuple(r) for r in c.matrix_world),cd.lens,cd.shift_x,cd.shift_y,cd.clip_start,cd.clip_end,cd.dof.use_dof,cd.dof.focus_distance)).encode())
  v0=array.array('f')
  for o in dyn:
   v0.extend(v for r in o.matrix_world for v in r);v0.append(float(o.hide_render))
   if o.type=='ARMATURE':
    for b in o.pose.bones:v0.extend(v for r in b.matrix for v in r)
   if o.type=='LIGHT':v0.append(o.data.energy)
  ph.update(v0.tobytes())
 return {'protected_objects':len(objs),'sampled_dynamic_objects':len(dyn),'material_count':len(mats),'structure':digest(structure),'mesh_data':digest(g),'materials':digest(sorted(mats.items())),'actions':digest(acts),'pose_all_frames':ph.hexdigest(),'camera_all_frames':ch.hexdigest(),'markers':digest(sorted((m.frame,m.name,m.camera.name_full if m.camera else None) for m in s.timeline_markers)),'linked_libraries':[(l.name,sha(bpy.path.abspath(l.filepath))) for l in bpy.data.libraries]}
if args[1]=='verify':
 print('ENVC_FINGERPRINT',json.dumps(fp(),sort_keys=True),flush=True);sys.exit(0)
out=Path(args[1]).resolve();out.parent.mkdir(parents=True,exist_ok=True);assert out!=Path(source).resolve()
col=bpy.data.collections.new('ENVC | backlit battlefield '+SEG);s.collection.children.link(col)
exec((W/'src/helpers.py').read_text())
rng=random.Random(332 if SEG=='seg1' else 730)
before=fp()
# ------------------------------------------------ actor / camera keep-out samples (read only)
keep=[];campts=[]
animesh=[o for o in s.objects if o.type in ('MESH','CURVE') and o.animation_data and not o.library and not old_env(o)]
arms=[o for o in s.objects if o.type=='ARMATURE' and not o.hide_render and any(not c.hide_render for c in o.users_collection)]
for f in range(F0,F1+1,4):
 s.frame_set(f);campts.append(s.camera.matrix_world.translation.copy())
 for a in arms:
  for b in list(a.pose.bones)[::4]:
   p=a.matrix_world@b.head
   if p.z<4:keep.append(Vector((p.x,p.y)))
 for o in animesh:
  if not o.hide_render:
   bb=[o.matrix_world@Vector(c) for c in o.bound_box];m=sum(bb,Vector())/8
   if m.z<4:keep.append(m.xy.copy())
def clear(x,y,r_actor,r_cam=1.4):
 q=Vector((x,y))
 return all((q-k).length>r_actor for k in keep) and all((q-c.xy).length>r_cam for c in campts)
def ray(f,u,v):
 s.frame_set(f);cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
 return (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized(),cam.matrix_world.translation.copy()
SKY=[];CAMS=[]
for (f,u,v) in CFG['sky']:
 d,_=ray(f,u,v);d.z=max(d.z,.12);SKY.append(d.normalized())
for a,b in zip(CUTS,CUTS[1:]+[F1+1]):
 d,c=ray((a+b)//2,.5,.5);CAMS.append((d,c))
LAMP=[]
for k,i in enumerate(CFG['lamp_from']):
 d=SKY[i].copy();d.z=min(max(d.z,.30),.45)
 # optional per-shot minimum sun elevation (SEG3 C3 overhead: low sun put the whole arena in ridge shadow)
 zmin=CFG.get('lamp_zmin',[0]*len(CUTS))[k]
 if zmin:h=Vector((d.x,d.y,0)).normalized()*math.sqrt(1-zmin*zmin);d=Vector((h.x,h.y,zmin))
 LAMP.append(d.normalized())
s.frame_set(F0)
def shot_expr(values):
 e=repr(float(values[-1]))
 for f,val in reversed(list(zip(CUTS[1:],values[:-1]))):e='(%r if frame<%d else %s)'%(float(val),f,e)
 return e
# Blender caps driver expressions at 256 chars; with many shots, use CONSTANT keyframes on ENVC-owned IDs instead.
USE_KEYS=len(CUTS)>8
def shot_keys(owner,target,path,index,values,label):
 for f,v in zip(CUTS,values):
  if index is None:setattr(target,path,float(v))
  else:getattr(target,path)[index]=float(v)
  target.keyframe_insert(path,index=-1 if index is None else index,frame=f)
 a=owner.animation_data.action
 if not a.name.startswith('ENVC '):
  assert a.users==1 and all(fc.data_path.startswith(('nodes[','rotation','location','energy','inputs')) or True for fc in a.fcurves);a.name='ENVC '+label
 for la in a.layers:
  for st in la.strips:
   for bag in st.channelbags:
    for fc in bag.fcurves:
     for k in fc.keyframe_points:k.interpolation='CONSTANT'
def shot_drive(idblock,path,index,values):
 if USE_KEYS:return shot_keys(idblock,idblock,path,index,values,idblock.name)
 d=idblock.driver_add(path,index) if index is not None else idblock.driver_add(path);d.driver.expression=shot_expr(values)
# ------------------------------------------------ hide / rematerial obsolete environment
hidden=[];remat=[]
for o in list(s.objects):
 if not old_env(o):continue
 if o.type=='LIGHT' or (CFG['hide_objs'] and o.name.startswith(CFG['hide_objs'])):
  if o.animation_data and o.animation_data.action:
   hcol=bpy.data.collections.get('ENVC disabled obsolete environment')
   if not hcol:hcol=bpy.data.collections.new('ENVC disabled obsolete environment');s.collection.children.link(hcol);hcol.hide_render=True
   for c0 in list(o.users_collection):c0.objects.unlink(o)
   hcol.objects.link(o)
  else:o.hide_render=True
  hidden.append(o.name)
src_txt=(W/'src/apply_env.py').read_text()
gstart=src_txt.index('def ground_mat(name):');gend=src_txt.index("gm=ground_mat(")
exec(src_txt[gstart:gend])
gm=ground_mat('scorched ash and rubble ground')
rock=simple('broken charcoal basalt',(.008,.009,.011),(.05,.046,.042),.0,3.5)
ruin_mid=simple('smoke stained masonry mid',(.016,.018,.022),(.055,.056,.060),.02,1.1)
ruin_far=simple('distant blue grey ruins',(.05,.06,.075),(.10,.11,.13),.10,.8)
for o in list(s.objects):
 if not old_env(o) or o.type!='MESH' or o.hide_render:continue
 assert not o.data.library and o.data.users==1,(o.name,o.data.users)
 o.data.materials.clear();o.data.materials.append(gm if o.name in CFG['ground'] else rock);remat.append(o.name)
# ------------------------------------------------ terrain continuation, mountains
if CFG['outer']:
 v=[];faces=[];N=96
 for i in range(N):
  a=i*math.tau/N;inner=CFG.get('outer_r',21.5)/max(abs(math.cos(a)),abs(math.sin(a)))
  for k,r in enumerate((inner,inner+8,48,70,96)):
   z=-.01 if k==0 else -.06+.25*k*noise.fractal(Vector((math.cos(a)*r*.12,math.sin(a)*r*.12,4)),1.0,2.,3)
   v.append((r*math.cos(a),r*math.sin(a),z))
 for i in range(N):
  j=(i+1)%N
  for k in range(4):faces.append((i*5+k,j*5+k,j*5+k+1,i*5+k+1))
 mesh('outer ground continuation',v,faces,gm)
def radial_ridge(name,r,amp,base,lo,hi,em,seed,sharp=1.0):
 mm=simple(name,lo,hi,em,.55);vs=[];fs=[];N=1440
 for i in range(N):
  a=i*math.tau/N;x=math.cos(a);y=math.sin(a)
  h=base+amp*max(0,.45+.55*noise.fractal(Vector((x*3.2,y*3.2,seed)),1.,2.,5)*sharp+.10*math.sin(a*13+seed)+CFG.get('ridge_hf',.12)*noise.fractal(Vector((x*40,y*40,seed)),1.,2.,3))
  if CFG.get('ridge_hole'):
   hx,hy,hr=CFG['ridge_hole']
   if math.hypot(x*r-hx,y*r-hy)<hr:h=-1.0      # keep ridges out of the separate father set
  for j in range(5):
   t=j/4;rr=r-9*(1-t);vs.append((x*rr,y*rr,-.5+(h+.5)*t**1.3))
 for i in range(N):
  k=(i+1)%N
  for j in range(4):fs.append((i*5+j,k*5+j,k*5+j+1,i*5+j+1))
 o=mesh(name,vs,fs,mm)
 return o
radial_ridge('dark rocky foothills',58,9,1.5,(.010,.011,.013),(.04,.04,.045),.0,3.3+len(SEG))
radial_ridge('middle hazy mountains',82,19,3,(.035,.042,.055),(.075,.085,.10),.05,7.1+len(SEG),1.25)
radial_ridge('far blue grey range',108,30,6,(.085,.10,.125),(.13,.15,.18),.25,5.4+len(SEG),1.35)
# ------------------------------------------------ towers: one ruined lattice tower right of frame per wide shot direction
tv=[];tf=[]
def beam(p0,p1,w):
 p0=Vector(p0);p1=Vector(p1);d=(p1-p0);L=d.length;q=d.to_track_quat('Z','Y');k=len(tv)
 for z in (0,L):
  for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):tv.append(tuple(p0+q@Vector((sx*w/2,sy*w/2,z))))
 for f in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:tf.append(tuple(k+i for i in f))
def lattice_tower(cx,cy,H,base,top,levels,seed):
 r=random.Random(seed);hw=lambda z:(base+(top-base)*z/H)/2
 legs=[(-1,-1),(1,-1),(1,1),(-1,1)];hs=[H*r.uniform(.72,1.0) for _ in legs]
 for (sx,sy),h in zip(legs,hs):beam((cx+sx*hw(0),cy+sy*hw(0),-.3),(cx+sx*hw(h),cy+sy*hw(h),h),.32)
 for lv in range(1,levels+1):
  z=H*lv/(levels+.6)
  for i in range(4):
   if r.random()<.18 or z>min(hs[i],hs[(i+1)%4]):continue
   (ax,ay),(bx,by)=legs[i],legs[(i+1)%4];w=hw(z);zz=z-H/(levels+.6)
   beam((cx+ax*w,cy+ay*w,z),(cx+bx*w,cy+by*w,z),.22)
   if r.random()<.7:beam((cx+ax*hw(zz),cy+ay*hw(zz),zz),(cx+bx*w,cy+by*w,z),.13)
 for i in range(3):
  z=H*r.uniform(.55,.95);a=r.uniform(0,math.tau);L=r.uniform(2,4.5)
  beam((cx,cy,z),(cx+L*math.cos(a),cy+L*math.sin(a),z+r.uniform(-1.2,1.0)),.18)
placed=[]
for k,(f,u,dist,H) in enumerate(CFG['towers']):
 d,c=ray(f,u,.5);h=Vector((d.x,d.y,0)).normalized()
 for extra in (0,8,16,24):
  p=c+h*(dist+extra)
  if clear(p.x,p.y,8,6):lattice_tower(p.x,p.y,H,6,3,8,k*31+7);placed.append(p.xy.copy());break
 else:print('ENVC tower skipped',f,u,flush=True)
s.frame_set(F0)
if tv:
 tw=mesh('ruined lattice towers',tv,tf,ruin_far)
 # SEG3 C3 looks straight down from 38 m: the low sun turned far towers into giant shadow wedges across the arena
 if SEG=='seg3':tw.visible_shadow=False
# ------------------------------------------------ rubble and boulders away from actors / camera paths
vr=[];fr=[]
def stone(x,y,rr):
 sx=rr*rng.uniform(.8,1.6);sy=rr*rng.uniform(.65,1.25);sz=rr*rng.uniform(.25,.7);k=len(vr);ang=rng.uniform(0,math.tau)
 for j in range(6):
  q=ang+j*math.tau/6;u=rng.uniform(.7,1.2);vr.append((x+sx*u*math.cos(q),y+sy*u*math.sin(q),-.03))
 for j in range(6):
  q=ang+j*math.tau/6+.22;vr.append((x+sx*.52*math.cos(q),y+sy*.52*math.sin(q),sz*rng.uniform(.5,1.1)))
 vr.append((x+.1*sx,y-.2*sy,sz*1.12))
 for j in range(6):
  h=(j+1)%6;fr.extend([(k+j,k+h,k+6+h,k+6+j),(k+6+j,k+6+h,k+12)])
cx0=sum((k.x for k in keep),0.)/max(1,len(keep));cy0=sum((k.y for k in keep),0.)/max(1,len(keep))
if 'center' in CFG:cx0,cy0=CFG['center']   # SEG6: off-screen actors park at y=200 and the father set is at x=60
n_ok=0
for i in range(2600):
 if n_ok>=650:break
 a=rng.uniform(0,math.tau);r=rng.uniform(2.5,30);x=cx0+r*math.cos(a);y=cy0+r*math.sin(a)
 rr=rng.uniform(.05,.28)*(1+.7*(r>12))
 if rng.random()<.06:rr=rng.uniform(.4,1.0)       # occasional boulder (source SEG1 overhead)
 if not clear(x,y,1.4+rr*2.2,1.0+rr*2):continue
 stone(x,y,rr);n_ok+=1
mesh('peripheral stones and boulders',vr,fr,rock)
# ------------------------------------------------ world sky (camera rays) + modest ambient
world=bpy.data.worlds.new('ENVC backlit storm sky '+SEG);world.use_nodes=True;s.world=world
nt=world.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord');n0=nt.nodes.new('ShaderNodeVectorMath');n0.operation='NORMALIZE';link(nt,tc.outputs['Normal'],n0.inputs[0])
direction=vm(nt,'MULTIPLY',n0.outputs[0],(-1.,-1.,-1.))
sep=nt.nodes.new('ShaderNodeSeparateXYZ');link(nt,direction,sep.inputs[0]);elev=sep.outputs['Z']
def shot_value(label,values):
 n=nt.nodes.new('ShaderNodeValue');n.label=label;n.name=label;n.outputs[0].default_value=float(values[0])
 if USE_KEYS:shot_keys(nt,n.outputs[0],'default_value',None,values,'world shot constants');return n.outputs[0]
 d=n.outputs[0].driver_add('default_value');d.driver.expression=shot_expr(values);return n.outputs[0]
comb=nt.nodes.new('ShaderNodeCombineXYZ')
for i,k in enumerate('XYZ'):link(nt,shot_value('sky dir '+k,[d[i] for d in SKY]),comb.inputs[i])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';link(nt,direction,dot.inputs[0]);link(nt,comb.outputs[0],dot.inputs[1])
dist=mul(nt,sub(nt,1,dot.outputs['Value']),2)
p0=vm(nt,'MULTIPLY',direction,(4.2,4.2,9.0));warp=texnoise(nt,p0,.8,2,.56)
q=vm(nt,'ADD',direction,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5)),(.09,.09,.05)))
large=texnoise(nt,vm(nt,'MULTIPLY',q,(4.0,4.0,9.5)),1,4,.58).outputs['Fac']
small=texnoise(nt,vm(nt,'MULTIPLY',q,(13.,13.,24.)),1,3,.6).outputs['Fac']
density=add(nt,mul(nt,large,.75),mul(nt,small,.25))
if CFG.get('clouds')=='strong':
 # planar cloud deck: project the view ray onto a layer, so clouds converge to the horizon with perspective
 dz=mathn(nt,'MAXIMUM',elev,.045);inv=mathn(nt,'DIVIDE',1.0,dz)
 sc=nt.nodes.new('ShaderNodeVectorMath');sc.operation='SCALE';link(nt,direction,sc.inputs[0]);link(nt,inv,sc.inputs['Scale'])
 uv=vm(nt,'MULTIPLY',sc.outputs[0],(.55,.55,0.));uv=vm(nt,'ADD',uv,(3.1,7.7,1.3))
 wp=texnoise(nt,vm(nt,'MULTIPLY',uv,(.35,.35,1)),1.0,3,.55)
 uvw=vm(nt,'ADD',uv,vm(nt,'MULTIPLY',vm(nt,'SUBTRACT',wp.outputs['Color'],(.5,.5,.5)),(1.2,1.2,0)))
 def deck(v):return texnoise(nt,v,1.15,9,.62).outputs['Fac']
 dA=deck(uvw)
 sunxy=nt.nodes.new('ShaderNodeVectorMath');sunxy.operation='MULTIPLY';link(nt,comb.outputs[0],sunxy.inputs[0]);sunxy.inputs[1].default_value=(.10,.10,0)
 dB=deck(vm(nt,'ADD',uvw,sunxy.outputs[0]))
 cover=smooth(nt,dA,.46,.54)                         # 1 inside cloud
 thick=smooth(nt,dA,.51,.62)
 rimv=mathn(nt,'MAXIMUM',sub(nt,dA,dB),0.)           # cloud side facing the sun
 gap=mix(nt,smooth(nt,elev,0.,.6),(.085,.115,.17,1),(.025,.045,.095,1))
 body=mix(nt,thick,(.055,.065,.085,1),(.008,.011,.018,1))
 lit_edge=mul(nt,add(nt,mul(nt,rimv,7.0),mul(nt,sub(nt,1,thick),.10)),add(nt,.04,mul(nt,mathn(nt,'EXPONENT',mul(nt,dist,-2.0)),1.6)))
 cl=mix(nt,1,body,mix(nt,1,(1.25,1.02,.78,1),lit_edge,'MULTIPLY'),'ADD')
 grey=mix(nt,cover,gap,cl)
 hz=smooth(nt,elev,.0,.16)
 grey=mix(nt,hz,(.12,.12,.13,1),grey)
 density=add(nt,mul(nt,thick,.7),mul(nt,cover,.3))
else:
 grey=ramp(nt,density,[(.18,(.12,.122,.13,1)),(.36,(.065,.068,.078,1)),(.52,(.030,.033,.040,1)),(.70,(.012,.014,.019,1))])
lit=ramp(nt,density,[(.14,(4.6,3.9,3.0,1)),(.30,(3.2,2.7,2.1,1)),(.42,(1.6,1.36,1.08,1)),(.52,(.42,.37,.32,1)),(.66,(.09,.085,.085,1))])
width=shot_value('sky glow width',CFG['width'])
zone=mathn(nt,'EXPONENT',mul(nt,dist,mathn(nt,'DIVIDE',-3.4,width)))
openmask=smooth(nt,add(nt,mul(nt,zone,.95),mul(nt,sub(nt,.50,density),1.0)),.12,.86)
if CFG.get('clouds')=='strong':openmask=mul(nt,mul(nt,mathn(nt,'POWER',zone,3.0),sub(nt,1,mul(nt,cover,.95))),.35)
c=mix(nt,openmask,grey,lit)
hb=mathn(nt,'EXPONENT',mul(nt,mathn(nt,'MAXIMUM',elev,0.),-9.))
hcol=mix(nt,smooth(nt,dot.outputs['Value'],-.2,.9),(.14,.15,.17,1),(1.25,1.05,.82,1))
c=mix(nt,mul(nt,hb,.30 if CFG.get('clouds')=='strong' else .55),c,hcol)
c=mix(nt,mul(nt,smooth(nt,elev,.35,.85),mul(nt,sub(nt,1,zone),.7)),c,(.02,.024,.03,1))
core=mathn(nt,'EXPONENT',mul(nt,dist,-140.));halo=mathn(nt,'EXPONENT',mul(nt,dist,-18.))
power=shot_value('sun power',CFG['power'])
sunrad=mul(nt,add(nt,core,mul(nt,halo,.08 if CFG.get('clouds')=='strong' else .22)),mul(nt,sub(nt,1,mul(nt,smooth(nt,density,.45,.8),.6)),power))
c=mix(nt,1,c,mix(nt,1,(1,.86,.66,1),sunrad,'MULTIPLY'),'ADD')
if 'tint' in CFG:
 tc3=nt.nodes.new('ShaderNodeCombineColor')
 for i,k in enumerate(('Red','Green','Blue')):link(nt,shot_value('sky tint '+k,[c[i] for c in CFG['tint']]),tc3.inputs[k])
 c=mix(nt,1,c,tc3.outputs[0],'MULTIPLY')
visible=nt.nodes.new('ShaderNodeBackground');visible.name='ENVC visible sky';link(nt,c,visible.inputs[0]);link(nt,shot_value('sky exposure',CFG['expo']),visible.inputs[1])
ambient=nt.nodes.new('ShaderNodeBackground');ambient.name='ENVC illumination';ambient.inputs[0].default_value=(.24,.235,.235,1);ambient.inputs[1].default_value=.55
lp=nt.nodes.new('ShaderNodeLightPath');mixsh=nt.nodes.new('ShaderNodeMixShader');link(nt,lp.outputs['Is Camera Ray'],mixsh.inputs[0]);link(nt,ambient.outputs[0],mixsh.inputs[1]);link(nt,visible.outputs[0],mixsh.inputs[2])
oo=nt.nodes.new('ShaderNodeOutputWorld');link(nt,mixsh.outputs[0],oo.inputs[0])
# ------------------------------------------------ lights: per-shot backlight sun + rim, camera-side fill
sunl=sun('low warm backlight sun',tuple(-LAMP[0]),3.2,(1,.80,.56),.06)
eul=[(-d).to_track_quat('-Z','Y').to_euler() for d in LAMP]
for i in range(3):shot_drive(sunl,'rotation_euler',i,[e[i] for e in eul])
rim=area('rear warm rim',(0,0,0),(0,0,1.3),2200,(1,.76,.48),3.0)
ctr=Vector((cx0,cy0,1.3))
SC=[Vector((sc[0],sc[1],1.3)) if sc else ctr for sc in CFG.get('shot_center',[None]*len(CUTS))]
rl_loc=[SC[k]+d*9+Vector((0,0,.6)) for k,d in enumerate(LAMP)];rl_rot=[(SC[k]-p).to_track_quat('-Z','Y').to_euler() for k,p in enumerate(rl_loc)]
fl_loc=[];fl_rot=[]
for k,(d,c) in enumerate(CAMS):
 h=Vector((d.x,d.y,0));h=h.normalized() if h.length>.2 else Vector((0,1,0))
 fd=CFG.get('fill_dist',[7.5]*len(CAMS))[k]
 # near fill aims at the camera's look point (face close-ups), far fill at the actor centroid
 tgt=c+d*1.2 if fd<5 else SC[k]
 p=tgt-h*fd+Vector((0,0,.8 if fd<5 else 2.0));fl_loc.append(p);fl_rot.append((tgt-p).to_track_quat('-Z','Y').to_euler());continue
 p=ctr-h*7.5+Vector((0,0,2.0));fl_loc.append(p);fl_rot.append((ctr-p).to_track_quat('-Z','Y').to_euler())
fill=area('camera side soft fill',(0,0,0),(0,0,1.3),520,(1,.93,.86),7.0)
for i in range(3):
 shot_drive(rim,'location',i,[p[i] for p in rl_loc]);shot_drive(rim,'rotation_euler',i,[e[i] for e in rl_rot])
 shot_drive(fill,'location',i,[p[i] for p in fl_loc]);shot_drive(fill,'rotation_euler',i,[e[i] for e in fl_rot])
shot_drive(fill.data,'energy',None,CFG['fill'])
area('cool overhead sky bounce',(cx0,cy0,9),(cx0,cy0,0),260,(.78,.84,1),9.0)
# ------------------------------------------------ volumes
def box(name,center,dim,mm):
 x,y,z=center;dx,dy,dz=[i/2 for i in dim]
 vs=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
mm,nt=mat('distance layered dust air');p,sp=geom(nt)
r=mathn(nt,'SQRT',add(nt,mul(nt,sub(nt,sp['X'],cx0),sub(nt,sp['X'],cx0)),mul(nt,sub(nt,sp['Y'],cy0),sub(nt,sp['Y'],cy0))));rampout=smooth(nt,r,6,30);zmask=sub(nt,1,smooth(nt,sp['Z'],1.0 if CFG.get('fog_top') else 1.5,CFG.get('fog_top',13)))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.12,.12,.3)),1.2,3,.66).outputs['Fac']
fac=mul(nt,mul(nt,rampout,zmask),add(nt,.35,mul(nt,n,.9)))
vs_=nt.nodes.new('ShaderNodeVolumeScatter');vs_.inputs['Color'].default_value=(.66,.67,.69,1);vs_.inputs['Anisotropy'].default_value=.35;link(nt,mul(nt,fac,CFG['fog']),vs_.inputs['Density'])
ab=nt.nodes.new('ShaderNodeVolumeAbsorption');ab.inputs['Color'].default_value=(.35,.33,.32,1);link(nt,mul(nt,fac,.0025),ab.inputs['Density'])
sh=nt.nodes.new('ShaderNodeAddShader');link(nt,vs_.outputs[0],sh.inputs[0]);link(nt,ab.outputs[0],sh.inputs[1])
oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,sh.outputs[0],oo.inputs['Volume']);box('far aerial dust',(cx0,cy0,10),(200,200,24),mm)
mm,nt=mat('low moving dust belt');p,sp=geom(nt)
rad=mathn(nt,'SQRT',add(nt,mul(nt,sub(nt,sp['X'],cx0),sub(nt,sp['X'],cx0)),mul(nt,sub(nt,sp['Y'],cy0),sub(nt,sp['Y'],cy0))))
zmask=sub(nt,1,smooth(nt,sp['Z'],.15,2.6));edge=mul(nt,smooth(nt,rad,3.0,8),sub(nt,1,smooth(nt,rad,22,28)))
n=texnoise(nt,vm(nt,'MULTIPLY',p,(.22,.22,.6)),1.3,3,.66);n.noise_dimensions='4D';dr=n.inputs['W'].driver_add('default_value');dr.driver.expression='frame*.014'
fac=mul(nt,mul(nt,zmask,edge),smooth(nt,n.outputs['Fac'],.25,.78))
vs_=nt.nodes.new('ShaderNodeVolumeScatter');vs_.inputs['Color'].default_value=(.74,.68,.60,1);vs_.inputs['Anisotropy'].default_value=.5;link(nt,mul(nt,fac,CFG['dust']),vs_.inputs['Density'])
oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,vs_.outputs[0],oo.inputs['Volume']);box('ground dust belt',(cx0,cy0,1.4),(60,60,3.2),mm)
fstart=src_txt.index('def fire(cx,cy,z,h,rr,j):');fend=src_txt.index('FIRES=[')
exec(src_txt[fstart:fend].replace('mul(nt,fac,30)','mul(nt,fac,6)'))
FIRES=[]
for i,(d,c) in enumerate(CAMS):
 if d.z<-.6 or CFG.get('env_skip',[0]*len(CUTS))[i]:continue
 h=Vector((d.x,d.y,0)).normalized();right=Vector((h.y,-h.x,0))
 for dist,side in ((18,-.35),(24,.30),(32,-.05)):
  p=c+h*dist+right*side*dist
  if clear(p.x,p.y,CFG.get('fire_clear',6),4) and all((p.xy-Vector(q[:2])).length>5 for q in FIRES):FIRES.append((p.x,p.y))
for j,(x,y) in enumerate(FIRES[:9]):
 fire(x,y,0.,.8+.25*(j%3),.42+.08*(j%2),j);smoke(x,y,0.,j,1.0+.25*(j%3))
 l=bpy.data.lights.new('ENVC fire light %d'%j,'POINT');l.color=(1,.28,.04);l.energy=40;l.shadow_soft_size=.6;o=obj('fire light %d'%j,l);o.location=(x,y,.4)
if CFG.get('purple_fog'):
 # SEG6 father set: screen-filling violet energy fog, swirling (4D noise), self-lit, thinner near the face height
 pf=CFG['purple_fog'];mm,nt=mat('violet energy fog');p,sp=geom(nt)
 n1=texnoise(nt,vm(nt,'MULTIPLY',p,(.55,.55,.9)),1.0,4,.62);n1.noise_dimensions='4D';d=n1.inputs['W'].driver_add('default_value');d.driver.expression='frame*.025'
 n2=texnoise(nt,vm(nt,'ADD',vm(nt,'MULTIPLY',p,(.7,.7,1.0)),vm(nt,'MULTIPLY',n1.outputs['Color'],(2,2,2))),1.0,3,.6);n2.noise_dimensions='4D';d=n2.inputs['W'].driver_add('default_value');d.driver.expression='frame*.04'
 wisps=mul(nt,smooth(nt,n1.outputs['Fac'],.50,.68),smooth(nt,n2.outputs['Fac'],.48,.66))
 cx,cy,cz=pf['center'];face=gauss(nt,sp,(cx,cy-5.0,1.7),(1.5,1.4,1.3))
 fac=mul(nt,wisps,sub(nt,1,mul(nt,face,.92)))
 v=nt.nodes.new('ShaderNodeVolumePrincipled')
 for a in ('Density Attribute','Color Attribute','Temperature Attribute'):
  if a in v.inputs:v.inputs[a].default_value=''
 v.inputs['Color'].default_value=(.30,.12,.55,1);v.inputs['Anisotropy'].default_value=.3;link(nt,mul(nt,fac,.16),v.inputs['Density'])
 v.inputs['Emission Color'].default_value=(.55,.12,1.0,1);link(nt,mul(nt,fac,6.0),v.inputs['Emission Strength'])
 oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,v.outputs[0],oo.inputs['Volume']);box('violet energy fog',pf['center'],pf['dim'],mm)
# ------------------------------------------------ compositor: keep every existing node and key; insert ENVC grade
s.use_nodes=True;nt=s.node_tree
comp=next(n for n in nt.nodes if n.type=='COMPOSITE');rl=next(n for n in nt.nodes if n.type=='R_LAYERS')
glare=next((n for n in nt.nodes if n.type=='GLARE'),None)
if glare is None:
 glare=nt.nodes.new('CompositorNodeGlare');glare.name='ENVC optical glow';glare.glare_type='FOG_GLOW';glare.quality='HIGH';glare.inputs['Threshold'].default_value=1.6;glare.inputs['Size'].default_value=.7;glare.inputs['Strength'].default_value=.28
 for l in list(comp.inputs['Image'].links):nt.links.remove(l)
 nt.links.new(rl.outputs['Image'],glare.inputs['Image']);nt.links.new(glare.outputs[0],comp.inputs['Image'])
outs=[l for l in nt.links if l.from_node==glare];assert len(outs)==1;dst=outs[0].to_socket;nt.links.remove(outs[0])
grade=nt.nodes.new('CompositorNodeColorBalance');grade.name='ENVC grade';grade.correction_method='LIFT_GAMMA_GAIN'
grade.lift=(1.0,1.0,1.02);grade.gamma=(1.0,.99,.97);grade.gain=(1.02,1.0,.97)
desat=nt.nodes.new('CompositorNodeHueSat');desat.name='ENVC mild desaturation';desat.inputs['Saturation'].default_value=.80
cool=nt.nodes.new('CompositorNodeMixRGB');cool.name='ENVC cool grey shot tint';cool.blend_type='MULTIPLY';cool.inputs[2].default_value=(.90,.96,1.06,1)
if 'tint' in CFG:
 cool.name='ENVC per-shot grade tint';cool.inputs[0].default_value=1.0
 assert not (nt.animation_data and nt.animation_data.action),'compositor already animated'
 for i in range(3):shot_keys(nt,cool.inputs[2],'default_value',i,[.5+.5*c[i] for c in CFG['tint']],'compositor shot tint')
else:
 d=cool.inputs[0].driver_add('default_value');d.driver.expression=shot_expr(CFG['cool'])
nt.links.new(glare.outputs[0],grade.inputs['Image']);nt.links.new(grade.outputs[0],desat.inputs['Image']);nt.links.new(desat.outputs[0],cool.inputs[1]);nt.links.new(cool.outputs[0],dst)
# ------------------------------------------------ render settings
s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
s.eevee.volumetric_samples=48;s.eevee.volumetric_tile_size='8';s.eevee.volumetric_end=130;s.eevee.use_volumetric_shadows=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath=str(out.parent/'render/f_')
after=fp()
assert before==after,(before,after)
orphans=[]
for a in bpy.data.actions:
 if a.users==0 and not a.use_fake_user and not a.library:orphans.append(a.name);a.use_fake_user=True
s.frame_set(F0);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
receipt={'segment':SEG,'input':source,'input_sha256':sha(source),'output':str(out),'fingerprint_before':before,'fingerprint_after':after,'hidden_old_env':hidden,'rematerialled_old_env':remat,'added_objects':len(col.objects),'towers_xy':[list(p) for p in placed],'fires_xy':FIRES[:9],'stones':n_ok,'keepout_samples':len(keep),'sky_dirs':[list(d) for d in SKY],'lamp_dirs':[list(d) for d in LAMP],'orphan_actions_preserved':orphans}
(out.parent/'logs').mkdir(exist_ok=True);(out.parent/'logs/build-receipt.json').write_text(json.dumps(receipt,indent=1,ensure_ascii=False))
print('ENVC_PATCH_OK',SEG,len(col.objects),flush=True)
if len(args)>2:
 sd=Path(args[2]);sd.mkdir(parents=True,exist_ok=True)
 for f in [int(x) for x in args[3].split(',')]:
  s.frame_set(f);s.render.filepath=str(sd/f'f_{f:04d}.png');bpy.ops.render.render(write_still=True)
 print('ENVC_SAMPLES_OK',flush=True)
