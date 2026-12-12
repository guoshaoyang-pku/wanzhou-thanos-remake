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
col=bpy.data.collections.new('ENV14 | cloud break and ruined battlefield');s.collection.children.link(col)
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
for o,m in [(ground,simple('dark broken ash',(.013,.012,.012) if shot=='A4' else (.008,.008,.009),(.045,.038,.032) if shot=='A4' else (.030,.027,.025),.035,2.3)),(shards,simple('fractured scoria',(.007,.009,.012),(.025,.022,.022),.035,3.5))]:
 if o and o not in actors:
  assert not any(a.type=='MESH' and a.data==o.data for a in actors)
  o.data.materials.clear();o.data.materials.append(m)
# Separate world ambient and visible sky. Static left-rear solar direction throughout.
world=bpy.data.worlds.new('ENV14 neutral warm ambient');world.use_nodes=True
bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.23,.20,.18,1);bg.inputs[1].default_value=.31;s.world=world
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
centers=[screen_at_y(f,.065,.87) for f in anchors]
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
# Cloud illumination bank transitions from gold-white to slate over screen width.
zone=mathn(nt,'EXPONENT',mul(nt,add(nt,mul(nt,mul(nt,dx,dx),1/900),mul(nt,mul(nt,dz,dz),1/230)),-1))
left=smooth(nt,dx,3,39);left=sub(nt,1,left)
broad=mul(nt,zone,left)
p1=vm(nt,'MULTIPLY',pos,(.095,.025,.19))
p2=vm(nt,'MULTIPLY',pos,(.032,.023,.082))
large=texnoise(nt,p2,1,3.5,.64).outputs['Fac'];cloud=texnoise(nt,p1,1,5,.69).outputs['Fac']
n=add(nt,mul(nt,large,.55),mul(nt,cloud,.45))
dark=ramp(nt,n,[(.18,(.003,.006,.014,1)),(.38,(.011,.019,.041,1)),(.51,(.029,.042,.070,1)),(.64,(.095,.112,.151,1)),(.80,(.25,.25,.29,1))])
lit=ramp(nt,n,[(.16,(.20,.19,.18,1)),(.37,(.56,.47,.36,1)),(.48,(1.35,1.05,.75,1)),(.59,(3.1,2.56,1.92,1)),(.80,(6.2,5.4,4.5,1))])
c=mix(nt,broad,dark,lit)
# A wide luminous cloud bank, mostly on the left half. Keep internal cloud
# structure, do not replace it with a uniform bright rectangle.
wash=mathn(nt,'EXPONENT',mul(nt,add(nt,mul(nt,mul(nt,dx,dx),1/330),mul(nt,mul(nt,dz,dz),1/390)),-1))
wash=mul(nt,wash,add(nt,.75,mul(nt,smooth(nt,n,.24,.68),.65)))
wash=mul(nt,wash,6.2 if shot=='A4' else 3.6)
if shot=='A1':
 vv=nt.nodes.new('ShaderNodeValue');vv.outputs[0].default_value=1.
 dd=vv.outputs[0].driver_add('default_value');dd.driver.expression='max(0.08,1.92-0.0185*(frame-1))'
 wash=mul(nt,wash,vv.outputs[0])
c=mix(nt,1,c,mix(nt,1,(1,.87,.69,1),wash,'MULTIPLY'),'ADD')
# Distinct small sun core plus broad bloom behind irregular cloud opacity.
halo=mathn(nt,'EXPONENT',mul(nt,add(nt,mul(nt,mul(nt,dx,dx),1/52),mul(nt,mul(nt,dz,dz),1/40)),-1))
hole=smooth(nt,n,.35,.66)
sunrad=mul(nt,halo,add(nt,1.8,mul(nt,hole,5.3)))
if shot=='A1':
 # The source A1 darkens progressively under passing cloud.
 v=nt.nodes.new('ShaderNodeValue');v.outputs[0].default_value=1.;d=v.outputs[0].driver_add('default_value');d.driver.expression='1.08-0.0065*(frame-1)'
 c=mix(nt,1,c,v.outputs[0],'MULTIPLY');sunrad=mul(nt,sunrad,add(nt,.36,mul(nt,v.outputs[0],.64)))
c=mix(nt,1,c,mix(nt,1,(1,.87,.66,1),sunrad,'MULTIPLY'),'ADD')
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
ridge('far ash-blue range',69,2.8,6.0,(.11,.13,.16),(.26,.27,.29),.48)
ridge('middle smoke-grey ridge',43,1.5,4.3,(.060,.067,.075),(.145,.149,.152),.39)
ridge('near broken basalt horizon',25,.3,2.0,(.026,.028,.031),(.065,.061,.057),.21)
# Broken architectural silhouettes, in actual world space behind Titan; sparse and nonuniform.
ruin_mat=simple('burnt ruined masonry',(.018,.020,.023),(.068,.061,.058),.16,1.1)
verts=[];faces=[]
def fragment(x,y,z,wx,wy,h,ang):
 start=len(verts);c=math.cos(ang);sn=math.sin(ang)
 for k in range(8):
  xx=(.5 if k%4 in (1,2) else -.5)*wx;yy=(.5 if k%4>=2 else -.5)*wy
  zz=z+(h*rng.uniform(.67,1.13) if k>=4 else 0)
  verts.append((x+xx*c-yy*sn,y+xx*sn+yy*c,zz))
 for ff in [(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:faces.append(tuple(start+i for i in ff))
for cx0,cy0,count in [(-8,16,7),(-3.5,27,9),(6.1,17,9),(12,24,8),(-15,35,11)]:
 for j in range(count):
  x=cx0+rng.uniform(-2.0,2.0);y=cy0+rng.uniform(-1.7,1.7);h=rng.uniform(.35,2.3)
  fragment(x,y,-.3,rng.uniform(.22,.9),rng.uniform(.24,.7),h,rng.uniform(-.6,.6))
mesh('broken wall silhouettes',verts,faces,ruin_mat)
# Warm key from left/back and a soft frontal grey-warm bounce; nothing on actor nodes.
sun('directional sun from upper left',(0.60,-.74,-.66),2.7,(1,.82,.60),.075)
area('large gold rim',(-4.8,3.4,6.4),(-.1,0,2.0),5100 if shot=='A1' else 5600,(1,.78,.48),2.5,4.2)
area('high soft left edge',(-3.4,.6,5.6),(0,-.2,2.4),650,(1,.86,.68),3.0)
area('muted camera-side bounce',(-1.5,-5.1,3.1),(0,-.2,2.3),285 if shot=='A1' else 325,(1,.88,.76),4.8)
area('weak slate environment bounce',(4.3,2.0,5.3),(0,0,2.1),250,(.68,.76,.9),4.2)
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
volume('distant feathered dust air',(0,24,3.4),(62,41,10),.012,(.70,.72,.77),.005)
volume('warm light bank',(-7.2,14.5,4.2),(14,15,9),.014,(.79,.73,.65),.020)
# Real 3D emissive flame lobes; small distant fire and dark textured billowing plume.
fm,nt=mat('flame incandescent mantle');g,sp=geom(nt);nn=texnoise(nt,g,7.1,2,.64)
cc=ramp(nt,nn.outputs['Fac'],[(.15,(.75,.055,.006,1)),(.42,(3.8,.33,.024,1)),(.65,(10.,3.3,.38,1)),(.90,(14.,8.,2.0,1))]);e=nt.nodes.new('ShaderNodeEmission');link(nt,cc,e.inputs[0]);e.inputs[1].default_value=1.5;oo=nt.nodes.new('ShaderNodeOutputMaterial');link(nt,e.outputs[0],oo.inputs['Surface'])
def flame(cx,cy,z,h,r,j):
 vs=[];fs=[]
 for k in range(5):
  t=k/4;rr=r*(1-t)**.7+.003
  for i in range(8):
   a=i*math.tau/8;vs.append((cx+rr*math.cos(a)+.18*h*t*t,cy+rr*math.sin(a),z+h*t))
  if k:
   for i in range(8):ii=(i+1)%8;st=(k-1)*8;fs.append((st+i,st+ii,st+8+ii,st+8+i))
 o=mesh('fire lobe %d'%j,vs,fs,fm)
 # Use object-space mesh rooted at flame base to flicker without translating ground.
 for v in o.data.vertices:v.co-=Vector((cx,cy,z))
 o.location=(cx,cy,z);dr=o.driver_add('scale',2);dr.driver.expression='1+0.13*sin(frame*0.27+%s)+0.07*sin(frame*0.81+%s)'%(j,j*.8)
def groundheight(x,y):
 if not ground:return 0.
 inv=ground.matrix_world.inverted();hit,loc,_,_=ground.ray_cast(inv@Vector((x,y,10)),inv.to_3x3()@Vector((0,0,-1)))
 return (ground.matrix_world@loc).z if hit else 0
for j,(x,y) in enumerate([(5.5,14.8),(0.7,21.2),(9.3,27.0)]):
 z=groundheight(x,y)
 for k in range(6):flame(x+rng.uniform(-.45,.45),y+rng.uniform(-.22,.22),z,rng.uniform(.27,.75),rng.uniform(.10,.23),j*6+k)
 l=bpy.data.lights.new('ENV14 distant ember light','POINT');l.color=(1,.25,.035);l.energy=55;l.shadow_soft_size=.5;o=obj('distant ember light %d'%j,l);o.location=(x,y,z+.35)
 # A4 arc hides the shorter smoke behind the new actor. Raise the same
 # world-space plume, keeping fire bases fixed and all actor/camera data frozen.
 if shot=='A4':
  volume('dark rising smoke %d'%j,(x+.55,y,z+3.6),(2.65,2.45,7.6),.85,(.11,.10,.10),0,True)
 else:
  volume('dark rising smoke %d'%j,(x+.38,y,z+2.0),(2.2,2.1,4.4),.60,(.11,.10,.10),0,True)
# Native compositor optical glow only. No reference pixels or postprocessed character shader.
s.use_nodes=True;nt=s.node_tree;nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers');gl=nt.nodes.new('CompositorNodeGlare');gl.glare_type='FOG_GLOW';gl.quality='HIGH'
gl.inputs['Threshold'].default_value=1.8;gl.inputs['Strength'].default_value=.53;gl.inputs['Size'].default_value=.8
nt.links.new(rl.outputs['Image'],gl.inputs['Image']);comp=nt.nodes.new('CompositorNodeComposite');nt.links.new(gl.outputs[0],comp.inputs['Image'])
# Keep the shot contract. Existing actor/animation and camera remain untouched.
s.render.engine='BLENDER_EEVEE_NEXT';s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.eevee.volumetric_samples=32;s.eevee.volumetric_tile_size='8'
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
