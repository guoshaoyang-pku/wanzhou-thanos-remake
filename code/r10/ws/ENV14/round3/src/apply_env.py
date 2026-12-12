"""ENV14: deterministic environment-only patch. Blender -b INPUT.blend --disable-autoexec --python-exit-code 1 --python apply_env.py -- A1|A4 OUTPUT.blend [sample-dir].
Do not execute on the source in place. No external images, actor/material/camera changes."""
import bpy, math, random, sys, json, hashlib, array
from pathlib import Path
from mathutils import Vector, noise
from bpy_extras.object_utils import world_to_camera_view
args=sys.argv[sys.argv.index('--')+1:]; shot=args[0]; out=Path(args[1]).resolve(); samples=Path(args[2]).resolve() if len(args)>2 else None
assert shot in ('A1','A4')
s=bpy.context.scene
source_path=bpy.data.filepath
assert out!=Path(bpy.data.filepath).resolve()
assert (s.frame_start,s.frame_end)==(1,106 if shot=='A1' else 103)
# Exact actor scope from protected root/rig/prop hierarchy AND actor collection.
def actor_objects():
 roots=[o for o in s.objects if o.name in ('TITAN_ROOT','TITAN_RIG','TITAN_SWORD_GRIP')]
 if not roots:raise RuntimeError('Missing TITAN hierarchy')
 objs=set(roots)
 for o in roots:objs.update(o.children_recursive)
 for c in bpy.data.collections:
  if c.name.startswith('TITAN |'):objs.update(c.all_objects)
 return sorted(objs,key=lambda o:o.name)
def mat_signature(m):
 if not m:return None
 def val(x):
  try:return tuple(x) if hasattr(x,'__len__') and not isinstance(x,str) else x
  except:return str(x)
 nt=m.node_tree
 if not nt:return [m.name,tuple(m.diffuse_color)]
 return [m.name,[(n.name,n.bl_idname,[(i.name,val(i.default_value)) for i in n.inputs if hasattr(i,'default_value')],n.image.name if n.type=='TEX_IMAGE' and n.image else None) for n in sorted(nt.nodes,key=lambda n:n.name)],sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)]
def digest(x):return hashlib.sha256(repr(x).encode()).hexdigest()
def fingerprint():
 acts=[]
 for a in sorted(bpy.data.actions,key=lambda x:x.name):
  if a.name.startswith('ENV14'):continue
  for la in a.layers:
   for st in la.strips:
    for bag in st.channelbags:
     for fc in sorted(bag.fcurves,key=lambda x:(x.data_path,x.array_index)):
      acts.append((a.name,bag.slot_handle,fc.data_path,fc.array_index,fc.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points]))
 objs=actor_objects(); geom=[]; mats={}
 for o in objs:
  if o.type=='MESH':
   me=o.data; coords=array.array('f',[0])* (len(me.vertices)*3);me.vertices.foreach_get('co',coords)
   loops=array.array('i',[0])*len(me.loops);me.loops.foreach_get('vertex_index',loops)
   geom.append((o.name,len(me.vertices),len(me.polygons),hashlib.sha256(coords.tobytes()+loops.tobytes()).hexdigest(),[m.name if m else None for m in me.materials]))
   for m in me.materials:
    if m:mats[m.name]=mat_signature(m)
 frames=[]; cameras=[]
 for f in range(s.frame_start,s.frame_end+1):
  s.frame_set(f);bpy.context.view_layer.update();c=s.camera
  cameras.append((f,c.name,tuple(tuple(r) for r in c.matrix_world),c.data.lens,c.data.shift_x,c.data.shift_y,c.data.sensor_width,c.data.sensor_height,c.data.clip_start,c.data.clip_end,c.data.dof.use_dof,c.data.dof.aperture_fstop,c.data.dof.focus_distance,c.data.dof.focus_object.name if c.data.dof.focus_object else None))
  frames.append((f,[(o.name,o.parent.name if o.parent else None,tuple(tuple(r) for r in o.matrix_world),o.hide_render,tuple((k,repr(o[k])) for k in sorted(o.keys()) if k!='_RNA_UI'),[(b.name,tuple(tuple(r) for r in b.matrix)) for b in o.pose.bones] if o.type=='ARMATURE' else None) for o in objs]))
 return {'actor_objects':len(objs),'actor_materials':len(mats),'actions':digest(acts),'camera_all_frames':digest(cameras),'actor_all_frames':digest(frames),'actor_geometry':digest(geom),'actor_material_nodes':digest(sorted(mats.items()))}
if len(args)>3 and args[3]=='verify':
 print('ENV14_FINGERPRINT',json.dumps(fingerprint(),sort_keys=True));sys.exit(0)
before=fingerprint();s.frame_set(1);bpy.context.view_layer.update()
actors=set(actor_objects())
col=bpy.data.collections.new('ENV14 | R2 storm and ruined battlefield');s.collection.children.link(col)
rng=random.Random(140029 if shot=='A1' else 140032)
def obj(name,mesh):
 o=bpy.data.objects.new('ENV14 '+name,mesh);col.objects.link(o);return o
def mesh(name,verts,faces,material=None):
 me=bpy.data.meshes.new('ENV14 '+name);me.from_pydata(verts,[],faces);me.update();o=obj(name,me)
 if material:me.materials.append(material)
 return o
def mat(name):
 m=bpy.data.materials.new('ENV14 '+name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();return m,nt
def link(nt,v,inp):
 if isinstance(v,(float,int,tuple,list)):inp.default_value=v
 else:nt.links.new(v,inp)
def mathn(nt,op,a,b=0):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op;link(nt,a,n.inputs[0]);link(nt,b,n.inputs[1]);return n.outputs[0]
def mul(nt,a,b):return mathn(nt,'MULTIPLY',a,b)
def add(nt,a,b):return mathn(nt,'ADD',a,b)
def sub(nt,a,b):return mathn(nt,'SUBTRACT',a,b)
def vm(nt,op,a,b):
 n=nt.nodes.new('ShaderNodeVectorMath');n.operation=op;link(nt,a,n.inputs[0]);link(nt,b,n.inputs[1]);return n.outputs[0]
def mix(nt,f,a,b,op='MIX'):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type=op;link(nt,f,n.inputs[0]);link(nt,a,n.inputs[1]);link(nt,b,n.inputs[2]);return n.outputs[0]
def ramp(nt,x,stops):
 n=nt.nodes.new('ShaderNodeValToRGB');r=n.color_ramp;r.interpolation='EASE'
 r.elements[0].position=stops[0][0];r.elements[0].color=stops[0][1]
 r.elements[1].position=stops[-1][0];r.elements[1].color=stops[-1][1]
 for pos,c in stops[1:-1]:r.elements.new(pos).color=c
 link(nt,x,n.inputs[0]);return n.outputs[0]
def smooth(nt,x,a,b):
 n=nt.nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP';link(nt,x,n.inputs[0]);n.inputs['From Min'].default_value=a;n.inputs['From Max'].default_value=b;return n.outputs[0]
def geom(nt):
 g=nt.nodes.new('ShaderNodeNewGeometry');sp=nt.nodes.new('ShaderNodeSeparateXYZ');link(nt,g.outputs['Position'],sp.inputs[0]);return g.outputs['Position'],sp.outputs
def texnoise(nt,p,scale,detail=4,rough=.63):
 n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough;link(nt,p,n.inputs['Vector']);return n
def gauss(nt,coords,center,radii):
 terms=[]
 for i,a in enumerate('XYZ'):
  d=sub(nt,coords[a],center[i]);terms.append(mul(nt,mul(nt,d,d),1/(radii[i]**2)))
 return mathn(nt,'EXPONENT',mul(nt,add(nt,add(nt,terms[0],terms[1]),terms[2]),-1))
def simple(name,lo,hi,em=.18,scale=.7):
 m,nt=mat(name);g,_=geom(nt);n=texnoise(nt,g,scale,4).outputs['Fac']
 c=ramp(nt,n,[(.22,(*lo,1)),(.78,(*hi,1))]);p=nt.nodes.new('ShaderNodeBsdfPrincipled');link(nt,c,p.inputs['Base Color']);link(nt,c,p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=em;p.inputs['Roughness'].default_value=.92;p.inputs['Specular IOR Level'].default_value=.12
 bump=nt.nodes.new('ShaderNodeBump');link(nt,texnoise(nt,g,4,3).outputs['Fac'],bump.inputs['Height']);bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.06;link(nt,bump.outputs[0],p.inputs['Normal'])
 o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,p.outputs[0],o.inputs['Surface']);return m
def area(name,loc,aim,energy,color,size,sy=None):
 l=bpy.data.lights.new('ENV14 '+name,'AREA');l.energy=energy;l.color=color;l.shape='RECTANGLE' if sy else 'DISK';l.size=size
 if sy:l.size_y=sy
 o=obj(name,l);o.location=loc;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();return o
def sun(name,dir,energy,color,angle):
 l=bpy.data.lights.new('ENV14 '+name,'SUN');l.energy=energy;l.color=color;l.angle=angle;o=obj(name,l);o.rotation_euler=Vector(dir).to_track_quat('-Z','Y').to_euler();return o
# Hide only exact original environment objects, never the rig or a QA camera.
hidden=[]
for o in list(s.objects):
 if o in actors or o.type=='CAMERA':continue
 if o.name in ('Sun behind cloud opening','Warm bright terrain bounce','Cool reflected skylight','Narrow front fill','Raking sun') or o.name.startswith('intro/distant escarpment') or o.name=='intro/procedural layered sky cyclorama':
  if o.library:raise RuntimeError('Cannot hide linked environment '+o.name)
  o.hide_render=True;hidden.append(o.name)
# Keep original contact terrain geometry. Its data are not shared with actors.
ground=bpy.data.objects.get('intro/multi-frequency rubble ground');shards=bpy.data.objects.get('intro/seeded angular basalt shards')
for o,m in [(ground,simple('dark broken ash',(.008,.009,.011),(.028,.025,.022),.034,2.3)),(shards,simple('fractured scoria',(.004,.005,.007),(.015,.015,.016),.025,3.5))]:
 if o and o not in actors:
  assert not any(a.type=='MESH' and a.data==o.data for a in actors)
  o.data.materials.clear();o.data.materials.append(m)
# Separate world ambient and visible sky. Static left-rear solar direction throughout.
world=bpy.data.worlds.new('ENV14 neutral warm ambient');world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.20,.21,.24,1);bg.inputs[1].default_value=.095;s.world=world
# A large world-space cloud wall, with layered anisotropic noise and a shot-authored cloud opening.
# The opening drifts with the A4 composition; the true directional light stays stationary.
sm,nt=mat('layered storm cloud sky');pos,xyz=geom(nt)
# derive a world-space aperture center from the *read-only* camera ray at anchors.
def screen_at_y(f,u,v,y=85):
 s.frame_set(f);bpy.context.view_layer.update();cam=s.camera
 frame=cam.data.view_frame(scene=s);xs=[c.x for c in frame];ys=[c.y for c in frame];z=frame[0].z
 ray=cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),z))
 return cam.matrix_world.translation+ray*((y-cam.matrix_world.translation.y)/ray.y)
anchors=[1,61,106] if shot=='A1' else [1,20,50,103]
centers=[screen_at_y(f,.14,.85) for f in anchors]
s.frame_set(1)
def driven_input(name,vs):
 n=nt.nodes.new('ShaderNodeValue');n.label=name;n.outputs[0].default_value=vs[0]
 # Pure frame-dependent art-direction of clouds only. No action datablock added.
 dr=n.outputs[0].driver_add('default_value'); expr=str(float(vs[-1]))
 for i in range(len(anchors)-2,-1,-1):
  a,b=anchors[i:i+2];x,y=vs[i:i+2];t='min(1,max(0,(frame-%d)/%d))'%(a,b-a)
  seg='(%0.7f+(%0.7f)*(%s))'%(x,y-x,t)
  expr='(%s if frame<=%d else %s)'%(seg,b,expr)
 dr.driver.expression=expr;return n.outputs[0]
cx=driven_input('Cloud opening drift X',[p.x for p in centers]);cz=driven_input('Cloud opening drift Z',[p.z for p in centers])
dx=sub(nt,xyz['X'],cx);dz=sub(nt,xyz['Z'],cz)
# Broad 3D domain-warped billows; cloud shape not tied to the camera.
p0=vm(nt,'MULTIPLY',pos,(.095,.05,.12))
warp=texnoise(nt,p0,.66,3,.59)
warpvec=vm(nt,'SUBTRACT',warp.outputs['Color'],(.5,.5,.5))
warpvec=vm(nt,'MULTIPLY',warpvec,(9.0,5.0,6.0))
q=vm(nt,'ADD',pos,warpvec)
q1=vm(nt,'MULTIPLY',q,(.103,.04,.19))
q2=vm(nt,'MULTIPLY',q,(.048,.04,.084))
billow=texnoise(nt,q1,1.0,4,.68).outputs['Fac']
large=texnoise(nt,q2,1.0,3,.58).outputs['Fac']
density=add(nt,mul(nt,billow,.70),mul(nt,large,.30))
# Dark bluish storm clouds, a lit scalloped edge, and soft occlusion.
cloudshade=ramp(nt,density,[(.13,(.033,.042,.060,1)),(.34,(.092,.112,.149,1)),(.43,(.065,.079,.108,1)),(.51,(.036,.043,.060,1)),(.65,(.012,.018,.029,1)),(.83,(.006,.010,.017,1))])
# A torn, elongated aperture in the left/upper bank. Distortion makes the
# visible boundary a cloud contour, not a smooth radial gradient.
bend=mul(nt,sub(nt,large,.5),10.)
dist=add(nt,mul(nt,mul(nt,add(nt,dx,bend),add(nt,dx,bend)),1/245),mul(nt,mul(nt,add(nt,dz,mul(nt,sub(nt,billow,.5),7.5)),add(nt,dz,mul(nt,sub(nt,billow,.5),7.5))),1/112))
zone=mathn(nt,'EXPONENT',mul(nt,dist,-1))
# The bright slit follows clear holes in overlapping cloud lobes.
opening=smooth(nt,sub(nt,add(nt,mul(nt,zone,.90),mul(nt,sub(nt,.58,density),1.65)),.05),.40,.76)
cloud_edge=mul(nt,smooth(nt,zone,.12,.75),mul(nt,smooth(nt,density,.30,.47),sub(nt,1,smooth(nt,density,.47,.66))))
# Sky radiance has cool dense clouds, warm rim and high dynamic range in holes.
c=mix(nt,mul(nt,cloud_edge,.70),cloudshade,(.45,.34,.23,1))
# A luminous cloud layer rather than a uniform white replacement.
bright=ramp(nt,density,[(.15,(3.6,2.95,2.32,1)),(.35,(2.55,2.15,1.72,1)),(.48,(1.45,1.20,.96,1)),(.62,(.82,.68,.54,1)),(.83,(.46,.39,.34,1))])
boost=1.33 if shot=='A4' else 1.13
bright=mix(nt,1,bright,(boost,boost,boost,1),'MULTIPLY')
c=mix(nt,opening,c,bright)
# White gold sun core peeks through the same cloud mask; restrict its extent.
halo=mathn(nt,'EXPONENT',mul(nt,add(nt,mul(nt,mul(nt,dx,dx),1/13),mul(nt,mul(nt,dz,dz),1/10)),-1))
sunrad=mul(nt,halo,mul(nt,smooth(nt,opening,.12,.76),5.0))
if shot=='A1':
 # Moving cloud shadow darkens the bank, while the narrow slit remains hot.
 v=nt.nodes.new('ShaderNodeValue');v.outputs[0].default_value=1.
 d=v.outputs[0].driver_add('default_value');d.driver.expression='1.0-0.0038*(frame-1)'
 sunrad=mul(nt,sunrad,v.outputs[0])
c=mix(nt,1,c,mix(nt,1,(1,.91,.78,1),sunrad,'MULTIPLY'),'ADD')
em=nt.nodes.new('ShaderNodeEmission');link(nt,c,em.inputs[0]);em.inputs[1].default_value=1.15
o=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,em.outputs[0],o.inputs['Surface'])
sky=mesh('storm sky at y85',[(-160,85,-35),(160,85,-35),(160,85,100),(-160,85,100)],[(0,1,2,3)],sm)
# Atmospheric perspective: three independent irregular ridge meshes with subdued emission.
def ridge(name,y,zbase,amp,lo,hi,em):
 mm=simple(name,lo,hi,em,.20);vs=[];fs=[]
 for i in range(241):
  x=-100+i*200/240
  v=noise.fractal(Vector((x*.071,y*.071,3.7)),1.0,2.0,4)
  h=zbase+amp*(.5+.45*math.sin(x*.11+y)+.27*math.sin(x*.29-y*.4)+.45*v)+.25*math.sin(x*1.34)
  for j in range(4):
   t=j/3;vs.append((x,y-5*(1-t)+.7*math.sin(x*.18),-1+(h+1)*t))
  if i:
   for j in range(3):
    a=(i-1)*4+j;fs.append((a,a+4,a+5,a+1))
 return mesh(name,vs,fs,mm)
ridge('far ash-blue range',69,2.8,6.0,(.12,.15,.20),(.18,.205,.25),.34)
ridge('middle smoke-grey ridge',43,1.5,4.3,(.026,.036,.052),(.070,.092,.119),.18)
ridge('near broken basalt horizon',25,.3,2.0,(.009,.012,.016),(.035,.039,.046),.12)
# Broken architectural silhouettes, in actual world space behind Titan; sparse and nonuniform.
ruin_mat=simple('burnt ruined masonry',(.007,.010,.014),(.028,.033,.040),.09,1.1)
verts=[];faces=[]
def fragment(x,y,z,wx,wy,h,ang):
 start=len(verts);c=math.cos(ang);sn=math.sin(ang)
 for k in range(8):
  xx=(.5 if k%4 in (1,2) else -.5)*wx;yy=(.5 if k%4>=2 else -.5)*wy
  zz=z+(h*rng.uniform(.67,1.13) if k>=4 else 0)
  verts.append((x+xx*c-yy*sn,y+xx*sn+yy*c,zz))
 for ff in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:faces.append(tuple(start+i for i in ff))
for cx0,cy0,count in [(-8,16,11),(-3.5,27,15),(6.1,17,14),(12,24,12),(-15,35,16),(-12,21,15),(2.5,31,12),(17,34,14)]:
 for j in range(count):
  x=cx0+rng.uniform(-2.0,2.0);y=cy0+rng.uniform(-1.7,1.7);h=rng.uniform(.28,2.8)
  fragment(x,y,-.3,rng.uniform(.22,.9),rng.uniform(.24,.7),h,rng.uniform(-.6,.6))
for x,y,h in [(-7.6,17.7,2.8),(5.9,18.2,2.0),(-13.2,25.4,3.3),(12.7,27.3,2.5)]:
 for k in range(4):
  fragment(x+k*.48,y,-.35,rng.uniform(.40,.62),.55,max(.35,h-.36*k),rng.uniform(-.2,.2))
 fragment(x+.36,y,h*.55,1.45,.47,.45,.18)
mesh('broken wall silhouettes',verts,faces,ruin_mat)
# Warm key from left/back and a soft frontal grey-warm bounce; nothing on actor nodes.
sun('directional sun from upper left',(0.38,-.94,-.58),3.5,(1,.76,.47),.060)
rim=area('large gold rim',(-4.8,3.7,6.2),(-.1,0,2.4),9100 if shot=='A1' else 9800,(1,.72,.40),1.6,3.0)
if shot=='A4':
 # Cloud opening gradually exposes the fixed rear-left source as the shot rises.
 dr=rim.data.driver_add('energy');dr.driver.expression='9800+4200*min(1,max(0,(frame-55)/48))'
area('high soft left edge',(-4.4,1.2,5.1),(0,-.2,2.5),1950,(1,.79,.48),1.35,3.0)
fill=area('muted camera-side bounce',(-1.5,-5.1,3.1),(0,-.2,2.3),125 if shot=='A1' else 130,(1,.88,.76),5.2)
if shot=='A1':
 dr=fill.data.driver_add('energy');dr.driver.expression='125-13*min(1,max(0,(frame-61)/45))'
area('weak slate environment bounce',(4.3,2.0,5.3),(0,0,2.1),60,(.68,.76,.9),4.2)
# Feathered spatial haze behind actor. Keep the near shot clear; physically illuminated volume.
def volume(name,center,dim,dens,colr,emission=0,smoke=False):
 x,y,z=center;dx,dy,dz=[i/2 for i in dim]
 vs=[(x+i*dx,y+j*dy,z+k*dz) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 mm,nt=mat(name);g,sp=geom(nt)
 # Noise from translated W rather than an image. Make plume taper and drift at top.
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(1.15,1.15,.75) if smoke else (.16,.16,.24)),1.3,3.5,.68);n.noise_dimensions='4D';n.inputs['W'].default_value=0;dr=n.inputs['W'].driver_add('default_value');dr.driver.expression='frame*0.016'
 profile=gauss(nt,sp,center,(dim[0]*.32,dim[1]*.32,dim[2]*.36))
 pattern=smooth(nt,n.outputs['Fac'],.26,.76)
 fac=mul(nt,profile,add(nt,.20,mul(nt,pattern,1.0)))
 oo=nt.nodes.new('ShaderNodeOutputMaterial')
 if smoke:
  # Avoid the Principled Volume attribute branch on Metal; smoke is absorption plus scattering.
  a=nt.nodes.new('ShaderNodeVolumeAbsorption');a.inputs['Color'].default_value=(.16,.145,.13,1);link(nt,mul(nt,fac,dens*1.25),a.inputs['Density'])
  b=nt.nodes.new('ShaderNodeVolumeScatter');b.inputs['Color'].default_value=(.24,.23,.22,1);b.inputs['Anisotropy'].default_value=.25;link(nt,mul(nt,fac,dens*.40),b.inputs['Density'])
  sh=nt.nodes.new('ShaderNodeAddShader');link(nt,a.outputs[0],sh.inputs[0]);link(nt,b.outputs[0],sh.inputs[1]);link(nt,sh.outputs[0],oo.inputs['Volume'])
 else:
  p=nt.nodes.new('ShaderNodeVolumePrincipled');p.inputs['Color'].default_value=(*colr,1);p.inputs['Anisotropy'].default_value=.48
  link(nt,mul(nt,fac,dens),p.inputs['Density']);p.inputs['Emission Color'].default_value=(.88,.78,.64,1)
  if emission:link(nt,mul(nt,fac,emission),p.inputs['Emission Strength'])
  link(nt,p.outputs[0],oo.inputs['Volume'])
 return mesh(name,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
volume('distant feathered dust air',(0,24,3.4),(62,41,10),.009,(.65,.69,.76),.006)
volume('warm light bank',(-7.2,14.5,4.2),(14,15,9),.007,(.72,.70,.68),.006)
# Turbulent hot-gas volume: no triangles or visible surface material.
def flame_volume(cx,cy,z,h,r,j):
 center=(cx,cy,z+h*.43);dim=(r*3.1,r*2.8,h*1.65)
 x,y,zz=center;dx,dy,dz=[v*.5 for v in dim]
 vs=[(x+i*dx,y+k*dy,zz+l*dz) for i,k,l in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 mm,nt=mat('hot gas volume %d'%j);g,sp=geom(nt)
 # normalized height, taper width, moving/turbulent billow envelope
 t=mathn(nt,'DIVIDE',sub(nt,sp['Z'],z),h)
 wind=mul(nt,mul(nt,t,t),r*.38)
 px=sub(nt,sub(nt,sp['X'],cx),wind);py=sub(nt,sp['Y'],cy)
 width=add(nt,.25,mul(nt,sub(nt,1,smooth(nt,t,.18,1.10)),.75))
 rad=mathn(nt,'DIVIDE',add(nt,mul(nt,px,px),mul(nt,py,py)),mul(nt,mul(nt,width,width),r*r))
 radial=mathn(nt,'EXPONENT',mul(nt,rad,-2.15))
 height=mul(nt,smooth(nt,t,-.06,.10),sub(nt,1,smooth(nt,t,.43,1.07)))
 n=texnoise(nt,vm(nt,'MULTIPLY',g,(4.0,4.0,4.8)),1.0,3.5,.66);n.noise_dimensions='4D';d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*0.17+%s'%(j*1.91)
 turbulence=smooth(nt,n.outputs['Fac'],.26,.71)
 fac=mul(nt,mul(nt,radial,height),mul(nt,turbulence,turbulence))
 # Emission in a volume closure, not an emissive surface. Use no named attrs.
 p=nt.nodes.new('ShaderNodeVolumePrincipled')
 for attr in ('Density Attribute','Color Attribute','Temperature Attribute'):
  if attr in p.inputs:p.inputs[attr].default_value=''
 p.inputs['Density'].default_value=0
 firecolor=ramp(nt,t,[(0,(1.0,.55,.17,1)),(.27,(1.0,.20,.025,1)),(.62,(1.0,.075,.006,1)),(1,(.42,.018,.001,1))])
 link(nt,firecolor,p.inputs['Emission Color'])
 link(nt,mul(nt,fac,24),p.inputs['Emission Strength'])
 oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,p.outputs[0],oo.inputs['Volume'])
 return mesh('soft turbulent fire %d'%j,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm)
def groundheight(x,y):
 if not ground:return 0.
 inv=ground.matrix_world.inverted();hit,loc,_,_=ground.ray_cast(inv@Vector((x,y,10)),inv.to_3x3()@Vector((0,0,-1)))
 return (ground.matrix_world@loc).z if hit else 0
for j,(x,y) in enumerate([(5.5,14.8),(0.7,21.2),(9.3,27.0)]):
 z=groundheight(x,y)
 flame_volume(x,y,z,.85 if j==0 else .72,.46 if j==0 else .36,j)
 l=bpy.data.lights.new('ENV14 distant ember light','POINT');l.color=(1,.25,.035);l.energy=26;l.shadow_soft_size=.5;o=obj('distant ember light %d'%j,l);o.location=(x,y,z+.35)
 # A4 arc hides the shorter smoke behind the new actor. Raise the same
 # world-space plume, keeping fire bases fixed and all actor/camera data frozen.
 if shot=='A4':
  volume('dark rising smoke %d'%j,(x+.55,y,z+3.6),(2.45,2.25,7.6),1.18,(.11,.10,.10),0,True)
 else:
  volume('dark rising smoke %d'%j,(x+.42,y,z+2.6),(2.15,2.1,5.8),1.12,(.11,.10,.10),0,True)
# Native compositor optical glow only. No reference pixels or postprocessed character shader.
s.use_nodes=True;nt=s.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');gl=nt.nodes.new('CompositorNodeGlare');gl.glare_type='FOG_GLOW';gl.quality='HIGH'
gl.inputs['Threshold'].default_value=2.6;gl.inputs['Strength'].default_value=.19;gl.inputs['Size'].default_value=.62
nt.links.new(rl.outputs['Image'],gl.inputs['Image']);comp=nt.nodes.new('CompositorNodeComposite');nt.links.new(gl.outputs[0],comp.inputs['Image'])
# Keep the shot contract. Existing actor/animation and camera remain untouched.
s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.eevee.volumetric_samples=48;s.eevee.volumetric_tile_size='4'
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=15
s.render.filepath=str(out.parent/'render'/shot/'f_')
after=fingerprint()
assert before==after,(before,after)
# Blender normally discards zero-user Actions on save. Preserve their key data
# too; fake-user metadata is the only change to those unbound legacy Actions.
orphan_actions=[a.name for a in bpy.data.actions if a.users==0 and not a.use_fake_user]
for a in bpy.data.actions:
 if a.name in orphan_actions:a.use_fake_user=True
s.frame_set(1);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
receipt={'shot':shot,'input':source_path,'before':before,'after':after,'hidden_environment':hidden,'added_objects':len(col.objects),'preserved_unbound_actions':orphan_actions,'cloud_aperture_world_anchors':[(f,list(p)) for f,p in zip(anchors,centers)],'render':[960,540,12],'frame_range':[s.frame_start,s.frame_end]}
(out.parent/'logs'/f'{shot}-freeze.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
print('ENV14_PATCH_OK',shot,receipt['added_objects'],before,flush=True)
if samples:
 samples.mkdir(parents=True,exist_ok=True)
 for f in ([1,61,106] if shot=='A1' else [20,50,103]):
  s.frame_set(f);s.render.filepath=str(samples/f'f{f-1 if shot=="A1" else f+228:04}.png');bpy.ops.render.render(write_still=True)
