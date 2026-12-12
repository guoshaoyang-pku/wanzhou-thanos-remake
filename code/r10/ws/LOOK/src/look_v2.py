"""R10 LOOK: only look development; no existing animation keys or camera edits."""
import bpy, math, random, sys, os, json, hashlib, struct
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
shot,root=args[:2]; root=Path(root); s=bpy.context.scene
rng=random.Random(206 if shot=='A2' else 354)
def fingerprint():
 h=hashlib.sha256()
 # Animation data across all existing actions: slot/layer/strip/key coordinates & handles.
 for a in sorted(bpy.data.actions,key=lambda a:a.name):
  h.update(a.name.encode())
  for la in a.layers:
   for st in la.strips:
    for bag in st.channelbags:
     h.update(str(bag.slot_handle).encode())
     for fc in sorted(bag.fcurves,key=lambda fc:(fc.data_path,fc.array_index)):
      h.update(repr((fc.data_path,fc.array_index,fc.extrapolation,[(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in fc.keyframe_points])).encode())
 return h.hexdigest()
def camera_fp():
 h=hashlib.sha256()
 for f in range(s.frame_start,s.frame_end+1):
  s.frame_set(f); c=s.camera
  h.update(repr((f,tuple(tuple(r) for r in c.matrix_world),c.data.lens,c.data.shift_x,c.data.shift_y,c.data.dof.use_dof,c.data.dof.aperture_fstop,c.data.dof.focus_distance,c.data.dof.focus_object.name if c.data.dof.focus_object else None)).encode())
 return h.hexdigest()
a0=fingerprint(); c0=camera_fp()
s.frame_set(15 if shot=='A2' else 47)
col=bpy.data.collections.new('LOOK • atmosphere and ruined terrain');s.collection.children.link(col)
def move(o):
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o);return o
def mat(name,color,rough=.9,em=None):
 m=bpy.data.materials.new('LOOK '+name);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=.22
 if em:p.inputs['Emission Color'].default_value=(*em[0],1);p.inputs['Emission Strength'].default_value=em[1]
 return m
def node_math(nt,op,x,y):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,v in enumerate((x,y)):
  if isinstance(v,(int,float)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
def ramp(nt,src,stops):
 n=nt.nodes.new('ShaderNodeValToRGB');r=n.color_ramp;r.interpolation='LINEAR'
 r.elements[0].position=stops[0][0];r.elements[0].color=stops[0][1]
 r.elements[1].position=stops[-1][0];r.elements[1].color=stops[-1][1]
 for pos,c in stops[1:-1]:r.elements.new(pos).color=c
 nt.links.new(src,n.inputs[0]);return n.outputs[0]
def mix(nt,fac,a,b,mode='MIX'):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type=mode
 for i,v in enumerate((fac,a,b)):
  if isinstance(v,(tuple,list,float,int)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs[0]
# Shader-based NPR, keeps source PMX textures and non-skin original shaders. No mesh normals/poses touched.
skins=[]
for m in bpy.data.materials:
 if not m.use_nodes or m.name.split('.')[0] not in ('颜','脖','肌上','肌下','手','脖肌+','体肌+','手肌+'):continue
 nt=m.node_tree; tex=nt.nodes.get('mmd_base_tex');out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'),None)
 if not tex or not out or not out.inputs['Surface'].is_linked:continue
 orig=out.inputs['Surface'].links[0].from_socket
 diff=nt.nodes.new('ShaderNodeBsdfDiffuse');diff.inputs[0].default_value=(.8,.8,.8,1)
 rgb=nt.nodes.new('ShaderNodeShaderToRGB');nt.links.new(diff.outputs[0],rgb.inputs[0])
 # Light response compressed into warm shadows and creamy light. No full-frame grading.
 stops=[(.02,(.46,.29,.22,1)),(.25,(.66,.46,.34,1)),(.45,(.98,.84,.66,1)),(.72,(1.,.97,.88,1))] if shot=='A3' else [(.02,(.34,.22,.18,1)),(.28,(.55,.42,.35,1)),(.47,(.95,.84,.70,1)),(.72,(1.,.99,.90,1))]
 # Blender ramp clamps to 1, use .99 for high value
 tone=ramp(nt,rgb.outputs['Color'],stops)
 result=mix(nt,1.,tex.outputs['Color'],tone,'MULTIPLY')
 em=nt.nodes.new('ShaderNodeEmission');nt.links.new(result,em.inputs[0]);em.inputs[1].default_value=1.30 if shot=='A3' else .92
 trans=nt.nodes.new('ShaderNodeBsdfTransparent');mask=nt.nodes.new('ShaderNodeMixShader');nt.links.new(tex.outputs['Alpha'],mask.inputs[0]);nt.links.new(trans.outputs[0],mask.inputs[1]);nt.links.new(em.outputs[0],mask.inputs[2])
 blend=nt.nodes.new('ShaderNodeMixShader');blend.inputs[0].default_value=(.97 if shot=='A3' else .86) if m.name.split('.')[0]=='颜' else .78
 nt.links.new(orig,blend.inputs[1]);nt.links.new(mask.outputs[0],blend.inputs[2]);nt.links.new(blend.outputs[0],out.inputs['Surface']);skins.append(m.name)
# Separate sky from lighting: an emissive world-space cloud wall, not image/video overlay.
cloud=bpy.data.objects.get('Cloud wall')
if cloud is None:
 bpy.ops.mesh.primitive_plane_add(size=2,location=(0,92,14),rotation=(math.pi/2,0,0))
 cloud=move(bpy.context.object);cloud.name='LOOK distant sky wall';cloud.scale=(85,26,1)
else:
 # existing wall positions kept, only material replace.
 pass
sky=bpy.data.materials.new('LOOK warm cloudscape');sky.use_nodes=True;nt=sky.node_tree;nt.nodes.clear()
tc=nt.nodes.new('ShaderNodeTexCoord');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Generated'],sep.inputs[0])
# world coords instead of generated on rotated plane, so same axis for both.
geo=nt.nodes.new('ShaderNodeNewGeometry');xyz=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Position'],xyz.inputs[0])
sx=xyz.outputs['X'];sz=xyz.outputs['Z']
target=-26 if shot=='A2' else 25
dx=node_math(nt,'SUBTRACT',sx,target);dx2=node_math(nt,'MULTIPLY',dx,dx)
dz=node_math(nt,'SUBTRACT',sz,17 if shot=='A2' else 14);dz2=node_math(nt,'MULTIPLY',dz,dz)
dist=node_math(nt,'ADD',node_math(nt,'DIVIDE',dx2,325 if shot=='A2' else 850),node_math(nt,'DIVIDE',dz2,200 if shot=='A2' else 330))
zone=node_math(nt,'EXPONENT',node_math(nt,'MULTIPLY',dist,-1),0)
# Noise in world space with elliptical billowing clouds.
scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';nt.links.new(geo.outputs['Position'],scale.inputs[0]);scale.inputs[1].default_value=(.07,.07,.15)
noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1.3;noise.inputs['Detail'].default_value=5.;noise.inputs['Roughness'].default_value=.68;nt.links.new(scale.outputs[0],noise.inputs['Vector'])
base=ramp(nt,noise.outputs['Fac'],[(.20,(.075,.085,.10,1)),(.46,(.18,.19,.20,1)),(.61,(.43,.40,.35,1)),(.80,(.72,.64,.52,1))])
warm=ramp(nt,noise.outputs['Fac'],[(.20,(.57,.37,.20,1)),(.42,(1.05,.70,.40,1)),(.56,(2.4,1.60,.85,1)),(.72,(5.6,3.7,1.85,1))])
c=mix(nt,zone,base,warm)
# local sun glow behind procedural clouds, fixed in world, not screen-space
glow=node_math(nt,'EXPONENT',node_math(nt,'MULTIPLY',dist,-3.4),0)
c=mix(nt,glow,c,(5.8,3.4,1.45,1))
em=nt.nodes.new('ShaderNodeEmission');nt.links.new(c,em.inputs[0]);em.inputs[1].default_value=1.35;out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(em.outputs[0],out.inputs['Surface'])
cloud.data.materials.clear();cloud.data.materials.append(sky)
# directional key & fill, no animated light channels.
if shot=='A2':
 key=bpy.data.objects['Low warm silhouette key'];key.data.energy=2500;key.data.color=(1,.84,.65);key.data.size=3.5
 fill=bpy.data.objects['Quiet blue camera bounce'];fill.data.energy=48;fill.data.color=(.83,.86,.93)
 fire=bpy.data.objects['Dust and orange fire'];fire.data.energy=9;fire.data.color=(1,.55,.27)
else:
 key=bpy.data.objects['Sun through dust'];key.data.energy=1.5;key.data.color=(1,.78,.55);key.data.angle=.12
 fill=bpy.data.objects['Face read'];fill.data.energy=170;fill.data.color=(1,.90,.82);fill.data.size=5.0
 rim=bpy.data.objects['Sun edge'];rim.data.energy=1150;rim.data.color=(1,.83,.60);rim.data.size=3.5
# Ground: dark shale plus sparse irregular emissive fissures evaluated on existing terrain.
ground=bpy.data.objects['Cinder ground' if shot=='A2' else 'Ground and integrated ridges']
gm=ground.active_material;nt=gm.node_tree;p=nt.nodes.get('Principled BSDF')
cr=nt.nodes.get('Color Ramp')
for e in cr.color_ramp.elements:
 rgb=e.color; avg=sum(rgb[:3])/3; fac=.16 if shot=='A2' else .78
 e.color=(fac*(avg*.62+rgb[0]*.38),fac*(avg*.62+rgb[1]*.38),fac*(avg*.62+rgb[2]*.38),1)
p.inputs['Roughness'].default_value=.9;p.inputs['Specular IOR Level'].default_value=.17
if nt.nodes.get('Bump'):nt.nodes['Bump'].inputs['Strength'].default_value=.47
g=nt.nodes.new('ShaderNodeNewGeometry')
v=nt.nodes.new('ShaderNodeTexVoronoi');v.feature='DISTANCE_TO_EDGE';v.inputs['Scale'].default_value=1.8;nt.links.new(g.outputs['Position'],v.inputs['Vector'])
n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.27;n.inputs['Detail'].default_value=2.;nt.links.new(g.outputs['Position'],n.inputs['Vector'])
edge=node_math(nt,'LESS_THAN',v.outputs['Distance'],.025)
gate=node_math(nt,'GREATER_THAN',n.outputs['Fac'],.68)
sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],sep.inputs[0])
behind=node_math(nt,'GREATER_THAN',sep.outputs['Y'],5 if shot=='A2' else 6)
low=node_math(nt,'LESS_THAN',sep.outputs['Z'],.4)
mask=node_math(nt,'MULTIPLY',edge,node_math(nt,'MULTIPLY',gate,node_math(nt,'MULTIPLY',behind,low)))
p.inputs['Emission Color'].default_value=(1,.095,.008,1);nt.links.new(node_math(nt,'MULTIPLY',mask,1.8),p.inputs['Emission Strength'])
# Real geometry layered slopes, dark ash textures; leave existing actors intact.
def terrainmat(name,lo,hi,fac=.12):
 m=mat(name,lo);nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 g=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=.28;n.inputs['Detail'].default_value=4.;nt.links.new(g.outputs['Position'],n.inputs[0])
 c=ramp(nt,n.outputs['Fac'],[(.21,(*lo,1)),(.78,(*hi,1))]);nt.links.new(c,p.inputs['Base Color']);nt.links.new(c,p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=fac;return m
def ridge(name,y,peaks,base,lo,hi):
 m=terrainmat(name,lo,hi,.4)
 verts=[];faces=[]
 for i in range(181):
  x=-43+i*.48
  h=base+sum(a*math.exp(-((x-c)/w)**2) for c,w,a in peaks)+.38*math.sin(x*.9+y)+.18*math.sin(x*3.1+y)
  for j in range(5):
   t=j/4;verts.append((x,y-(1-t)*7+.5*math.sin(x*.3),-.8+(h+.8)*t**1.4))
  if i:
   for j in range(4):
    a=(i-1)*5+j;faces.append((a,a+5,a+6,a+1))
 me=bpy.data.meshes.new('LOOK '+name);me.from_pydata(verts,[],faces);me.update();me.materials.append(m)
 ob=bpy.data.objects.new('LOOK '+name,me);col.objects.link(ob)
 for f in me.polygons:f.use_smooth=True
if shot=='A2':
 for o in s.objects:
  if o.name.startswith('Serrated ridge'):o.hide_render=True
 ridge('near fractured foothill',19,[(-11,5,3.7),(9,4,3.5),(-3,2,1.2)],.9,(.021,.020,.022),(.075,.063,.053))
 ridge('middle broken mountain',29,[(-13,9,6.2),(11,6,7.0),(-1,4,3.0)],2.2,(.055,.055,.06),(.13,.12,.11))
 ridge('far smoky range',40,[(-22,10,9),(-3,9,4),(16,12,8)],3.2,(.11,.12,.13),(.20,.19,.18))
else:
 ridge('far ash range',65,[(-23,14,8),(-5,7,5),(14,13,7)],4,(.055,.054,.052),(.13,.11,.09))
# Ruined walls: irregular blocks and leaning broken slabs, not identical fence posts.
stone=terrainmat('broken slate',(.024,.024,.026),(.105,.087,.070),.05)
iron=mat('oxidized rebar',(.047,.030,.020),.68)
def block(name,loc,dim,rot,material):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=move(bpy.context.object);o.name='LOOK '+name;o.dimensions=dim;o.rotation_euler=rot;o.data.materials.append(material)
 # Apply scale without altering any existing objects.
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 be=o.modifiers.new('fractured bevel','BEVEL');be.width=.07;be.segments=1
 return o
def height(x,y):
 inv=ground.matrix_world.inverted();hit,loc,norm,idx=ground.ray_cast(inv@Vector((x,y,20)),inv.to_3x3()@Vector((0,0,-1)))
 return (ground.matrix_world@loc).z if hit else 0
# Additional A2 foreground rubble outside actor route, broken shapes and varied scale.
if shot=='A2':
 for i in range(50):
  y=rng.uniform(3.4,15.5);x=rng.uniform(-7.5,7.5)
  if abs(x)<.8 and y<5:continue
  z=height(x,y);scale=rng.uniform(.09,.42)*(1.0 if y<8 else 1.4)
  bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,z+.25*scale))
  o=move(bpy.context.object);o.name='LOOK scattered fractured stone'
  for ve in o.data.vertices:ve.co*=rng.uniform(.72,1.21)
  o.scale=(scale*rng.uniform(.9,1.7),scale*rng.uniform(.65,1.2),scale*rng.uniform(.35,.7));o.rotation_euler=(rng.random(),rng.random(),rng.uniform(0,6.28))
  o.data.materials.append(stone)
groups=[(-6.8,10.5,2.9), (6.7,13.0,3.2),(-10,19,5.0)] if shot=='A2' else [(-6.2,12,3.5),(5.8,13.5,2.4),(9,22,3.1)]
for x,y,h in groups:
 z=height(x,y)
 for k in range(4):
  xx=x+(k-1.5)*.62;hh=h*rng.uniform(.34,1)
  block('fractured wall', (xx,y+rng.uniform(-.28,.28),z+hh/2),(.72,.42,hh),(rng.uniform(-.2,.2),rng.uniform(-.16,.16),rng.uniform(-.13,.13)),stone)
 # remnant broken horizontal lintel
 block('fallen lintel',(x-.15,y-.32,z+h*.48),(2.5,.34,.26),(.07,.24,.1),stone)
 for k in range(5):
  xx=x+rng.uniform(-2,2);yy=y+rng.uniform(-1.5,1.5);zz=height(xx,yy)
  block('collapsed rubble',(xx,yy,zz+.17),(rng.uniform(.3,.75),rng.uniform(.32,.7),rng.uniform(.19,.48)),(rng.random(),rng.random(),rng.random()),stone)
# Dust: spatially varying density, frame driver only on new material (no keyframes).
def fog(name,center,dim,density):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=move(bpy.context.object);o.name='LOOK '+name;o.dimensions=dim
 m=bpy.data.materials.new(o.name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 g=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=.27;n.inputs['Detail'].default_value=2.5
 nt.links.new(g.outputs['Position'],n.inputs[0]);d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*0.009'
 r=nt.nodes.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.30;r.inputs['From Max'].default_value=.75;r.inputs['To Min'].default_value=density*.16;r.inputs['To Max'].default_value=density;nt.links.new(n.outputs['Fac'],r.inputs[0])
 pv=nt.nodes.new('ShaderNodeVolumePrincipled');nt.links.new(r.outputs[0],pv.inputs['Density']);pv.inputs['Color'].default_value=(.64,.61,.56,1);pv.inputs['Anisotropy'].default_value=.35
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(pv.outputs['Volume'],out.inputs['Volume']);o.data.materials.append(m)
 return o
# Reduce pre-existing uniform haze (only if exact material exists).
for name in ('Layered light shafts','Dust density'):
 m=bpy.data.materials.get(name)
 if m:
  for n in m.node_tree.nodes:
   if n.type in ('PRINCIPLED_VOLUME','VOLUME_SCATTER'):n.inputs['Density'].default_value*=.42
fog('low moving dust',(0,10,1.1),(28,18,2.6),.012)
fog('far warm atmosphere',(0,26,5),(65,27,12),.009)
# Real 3D local fires, organic overlapping tapered shapes, static geometry with emissive flutter via driver.
flame=mat('fire core',(.5,.075,.01),.8,((1,.36,.065),2.2))
nt=flame.node_tree; p=nt.nodes.get('Principled BSDF');d=p.inputs['Emission Strength'].driver_add('default_value');d.driver.expression='2.4+0.45*sin(frame*0.63)+0.25*sin(frame*1.19)'
fires=[(.63,12.8),(-4.6,13.6),(5.2,16)] if shot=='A2' else [(5.4,9.6),(-4.2,11.4),(7.3,15)]
for x,y in fires:
 z=height(x,y)
 for k in range(4):
  xx=x+rng.uniform(-.22,.22);yy=y+rng.uniform(-.18,.18);hh=rng.uniform(.16,.40);w=rng.uniform(.045,.10)
  verts=[];faces=[]
  for j,(t,rad) in enumerate([(0,.65),(.32,1),(.66,.50),(1,.03)]):
   for i in range(7):
    a=i*math.tau/7;verts.append((xx+w*rad*math.cos(a)+.13*t*t,yy+w*rad*math.sin(a),z+.08+hh*t))
   if j:
    for i in range(7):a=(j-1)*7+i;b=(j-1)*7+(i+1)%7;faces.append((a,b,b+7,a+7))
  me=bpy.data.meshes.new('LOOK flame');me.from_pydata(verts,[],faces);me.update();me.materials.append(flame);o=bpy.data.objects.new('LOOK flame',me);col.objects.link(o)
 l=bpy.data.lights.new('LOOK small fire','POINT');l.energy=8;l.color=(1,.53,.22);l.shadow_soft_size=.34
 o=bpy.data.objects.new('LOOK small fire',l);col.objects.link(o);o.location=(x,y,z+.45)
# Rendering settings only. No camera transform, camera data, original action or original keys edited.
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
a1=fingerprint();c1=camera_fp()
assert a0==a1,(a0,a1);assert c0==c1,(c0,c1)
s.frame_set(15 if shot=='A2' else 47)
bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(root/'render'/shot/'f_')
bpy.ops.wm.save_as_mainfile(filepath=str(root/(shot+'_look.blend')),compress=True)
(root/'logs'/(shot+'-freeze.json')).write_text(json.dumps({'shot':shot,'actions_before':a0,'actions_after':a1,'camera_before':c0,'camera_after':c1,'skin_materials':skins,'new_environment_objects':len(col.objects),'range':[s.frame_start,s.frame_end]},indent=2))
for f in ([1,15,48] if shot=='A2' else [1,47,75]):
 s.frame_set(f);s.render.filepath=str(root/'samples'/f'{shot}_{f:04d}.png');bpy.ops.render.render(write_still=True)
