"""LOOK round2: static environment/material and optical changes; all original animation/camera frozen."""
import bpy,sys,math,random,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils import noise as mnoise
args=sys.argv[sys.argv.index('--')+1:]
shot,w=args[0],Path(args[1]); s=bpy.context.scene
src=(w.parent/'src/look_v2.py').read_text()
exec(src[src.index('def fingerprint():'):src.index('a0=fingerprint()')])
exec(src[src.index('def node_math('):src.index('# Shader-based NPR')])
rng=random.Random(20261209)
a0=fingerprint();c0=camera_fp()
s.frame_set(15 if shot=='A2' else 47)
col=bpy.data.collections.new('LOOK2 · lighting and relief');s.collection.children.link(col)
def move(o):
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o);return o
def smooth(nt,src,lo,hi):
 n=nt.nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHERSTEP';n.inputs['From Min'].default_value=lo;n.inputs['From Max'].default_value=hi;nt.links.new(src,n.inputs[0]);return n.outputs[0]
def mul(nt,a,b):return node_math(nt,'MULTIPLY',a,b)
def sub(nt,a,b):return node_math(nt,'SUBTRACT',a,b)
def add(nt,a,b):return node_math(nt,'ADD',a,b)
def vm(nt,op,a,b):
 n=nt.nodes.new('ShaderNodeVectorMath');n.operation=op
 for i,v in enumerate((a,b)):
  if isinstance(v,(tuple,list)):n.inputs[i].default_value=v
  else:nt.links.new(v,n.inputs[i])
 return n.outputs['Value'] if op=='DOT_PRODUCT' else n.outputs[0]
def light(name,loc,aim,power,color,size,sy=None):
 l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.shape='RECTANGLE' if sy else 'DISK';l.size=size
 if sy:l.size_y=sy
 o=bpy.data.objects.new(name,l);col.objects.link(o);o.location=loc;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();return o
def geo_xyz(nt):
 g=nt.nodes.new('ShaderNodeNewGeometry');p=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],p.inputs[0]);return g,p
def gaussian(nt,p,cent,radii,k=1):
 q=[]
 for axis,c,r in zip('XYZ',cent,radii):
  d=sub(nt,p.outputs[axis],c);q.append(mul(nt,mul(nt,d,d),1/(r*r)))
 return node_math(nt,'EXPONENT',mul(nt,add(nt,add(nt,q[0],q[1]),q[2]),-k),0)
# Object/mesh structural digest for original PMX and titan meshes, not environment.
def actor_fp():
 h=hashlib.sha256()
 for o in sorted(s.objects,key=lambda o:o.name):
  if o.type!='MESH':continue
  if not (o.name.startswith('titan/') or any('SUNBRINGER' in c.name for c in o.users_collection) or o.name in ('艾尔妲_mesh','德蕾琪娜_mesh','林德薇恩_mesh')):continue
  h.update(o.name.encode());h.update(str((len(o.data.vertices),len(o.data.polygons),tuple(o.matrix_basis))).encode())
  # Hash all base coordinates and topology.
  import array
  x=array.array('f',[0.0])*(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',x);h.update(x.tobytes())
 return h.hexdigest()
g0=actor_fp()
# Genuine directional warm edge: shader uses world-space light direction and grazing geometry.
# Preserve original textured/alpha shader and add only a narrow radiance lobe.
rim_dir=Vector((-0.80,.56,.18) if shot=='A2' else (.67,.71,.23)).normalized()
rim_count=0
for m in bpy.data.materials:
 if not m.use_nodes:continue
 nt=m.node_tree;tex=nt.nodes.get('mmd_base_tex');out=next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'),None)
 if not tex or not out or not out.inputs['Surface'].is_linked:continue
 n=m.name.split('.')[0]
 if n not in ('颜','脖','肌上','肌下','手','脖肌+','体肌+','手肌+','前发','后发','前发+','后发+','发','发+','发呆毛','衣','衣肌+','衣内','衣后飘带','披风','鞋','鞋肌+','体'):continue
 geo=nt.nodes.new('ShaderNodeNewGeometry')
 # diffuse directional lobe and silhouette falloff; both have to be strong
 lit=smooth(nt,vm(nt,'DOT_PRODUCT',geo.outputs['Normal'],tuple(rim_dir)),.10,.72)
 facing=node_math(nt,'ABSOLUTE',vm(nt,'DOT_PRODUCT',geo.outputs['Normal'],geo.outputs['Incoming']),0)
 edge=smooth(nt,sub(nt,1,facing),.58,.97)
 power=mul(nt,mul(nt,lit,edge),1.45 if shot=='A2' else 1.0)
 power=mul(nt,power,tex.outputs['Alpha'])
 # tint edges partially toward a warm light instead of fully painted gold.
 hue=mix(nt,.58,tex.outputs['Color'],(1.,.72,.40,1))
 e=nt.nodes.new('ShaderNodeEmission');e.label='LOOK2 directional grazing rim';nt.links.new(hue,e.inputs[0]);nt.links.new(power,e.inputs[1])
 old=out.inputs['Surface'].links[0].from_socket; a=nt.nodes.new('ShaderNodeAddShader');nt.links.new(old,a.inputs[0]);nt.links.new(e.outputs[0],a.inputs[1]);nt.links.new(a.outputs[0],out.inputs['Surface']);rim_count+=1
# Spatial, feathered illuminated atmosphere, not screen overlay.
def fog(name,center,dim,density,em_strength,color,lightcolor):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=move(bpy.context.object);o.name=name;o.dimensions=dim
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 g,p=geo_xyz(nt);gmask=gaussian(nt,p,center,tuple(d*.30 for d in dim),1)
 nn=nt.nodes.new('ShaderNodeTexNoise');nn.noise_dimensions='4D';nn.inputs['Scale'].default_value=.45;nn.inputs['Detail'].default_value=3.;nt.links.new(g.outputs['Position'],nn.inputs['Vector'])
 dr=nn.inputs['W'].driver_add('default_value');dr.driver.expression='frame*0.011'
 pattern=add(nt,.48,mul(nt,.85,nn.outputs['Fac']))
 fac=mul(nt,gmask,pattern);v=nt.nodes.new('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(*color,1);v.inputs['Anisotropy'].default_value=.48
 nt.links.new(mul(nt,fac,density),v.inputs['Density']);nt.links.new(mul(nt,fac,em_strength),v.inputs['Emission Strength']);v.inputs['Emission Color'].default_value=(*lightcolor,1)
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(v.outputs[0],out.inputs['Volume']);o.data.materials.append(m);return o
# Use sky radiance from a real world-space sun hotspot on the existing sky mesh.
def sun_hotspot(cent,radii,core,power):
 nt=bpy.data.materials['LOOK warm cloudscape'].node_tree
 e=next(n for n in nt.nodes if n.type=='EMISSION');old=e.inputs[0].links[0].from_socket
 g,p=geo_xyz(nt);broad=gaussian(nt,p,cent,radii,1);small=gaussian(nt,p,cent,core,1)
 hot=mul(nt,broad,power);hot=add(nt,hot,mul(nt,small,18.))
 # add shader radiance with an independent color, not an image layer
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type='ADD';n.inputs[0].default_value=1;nt.links.new(old,n.inputs[1])
 m=nt.nodes.new('ShaderNodeMixRGB');m.blend_type='MULTIPLY';m.inputs[0].default_value=1;m.inputs[1].default_value=(1,.78,.48,1);nt.links.new(hot,m.inputs[2]);nt.links.new(m.outputs[0],n.inputs[2]);nt.links.new(n.outputs[0],e.inputs[0])
def glare():
 nt=s.node_tree
 if not nt:return
 n=next((n for n in nt.nodes if n.type=='GLARE'),None)
 if n:
  n.inputs['Threshold'].default_value=2.2;n.inputs['Strength'].default_value=.8;n.inputs['Size'].default_value=.72
  # Native compositor glare: very restrained two-axis optical streak after fog glow.
  out=next(x for x in nt.nodes if x.type=='COMPOSITE');v=nt.nodes.new('CompositorNodeGlare');v.glare_type='STREAKS';v.inputs['Threshold'].default_value=3.0;v.inputs['Strength'].default_value=.16;v.inputs['Streaks'].default_value=2;v.inputs['Fade'].default_value=.91;v.inputs['Streaks Angle'].default_value=0.;nt.links.new(n.outputs[0],v.inputs['Image']);nt.links.new(v.outputs[0],out.inputs['Image'])
# Ground adjustments. Keep A2 walk corridor and all PMX base meshes unchanged.
ground=bpy.data.objects['Cinder ground' if shot=='A2' else 'Ground and integrated ridges']
gm=ground.active_material;nt=gm.node_tree;p=nt.nodes.get('Principled BSDF')
p.inputs['Roughness'].default_value=.93;p.inputs['Specular IOR Level'].default_value=.12
g,xyz=geo_xyz(nt)
if shot=='A2':
 # add local elevation at far and peripheral points only; near feet corridor frozen.
 original_z={}
 for v in ground.data.vertices:
  x,y,z=v.co
  guard=(1 if y>3.2 else max(0,min(1,(abs(x)-1.18)/.48))) * max(0,min(1,(y-.35)/.65))
  h=(.065*mnoise.noise_vector(Vector((x*1.7,y*1.7,4.2)))[0]+.045*math.sin(y*4.1+x*1.3)+.045*math.sin(x*6-y*2.9))
  if guard>0:v.co.z+=guard*h
 ground.data.update()
 # Larger world-space texture variation, visible dark cracked rough stones.
 cr=nt.nodes.get('Color Ramp');old=cr.outputs[0];nn=nt.nodes.new('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=3.8;nn.inputs['Detail'].default_value=4.;nt.links.new(g.outputs['Position'],nn.inputs['Vector'])
 c=ramp(nt,nn.outputs['Fac'],[(.24,(.36,.38,.40,1)),(.49,(.78,.78,.76,1)),(.77,(1.,.98,.94,1))])
 nt.links.new(mix(nt,1,old,c,'MULTIPLY'),p.inputs['Base Color'])
 p.inputs['Specular IOR Level'].default_value=.09
 # Lighten texture only through the skin NPR, not global fill.
 for m in bpy.data.materials:
  if m.name.split('.')[0] in ('肌上','肌下','脖','手','体肌+','脖肌+','手肌+') and m.use_nodes:
   for n in m.node_tree.nodes:
    if n.type=='EMISSION' and n.inputs[0].is_linked and n.label!='LOOK2 directional grazing rim':n.inputs[1].default_value=1.10
 # World-space geometry scatter. No stones in swept actor corridor y<3.2, x in [-1.18,1.18].
 stone=bpy.data.materials['LOOK broken slate'].copy();stone.name='LOOK2 dark fractured scree'
 sn=stone.node_tree;sp=sn.nodes.get('Principled BSDF')
 for key in ['Base Color','Emission Color']:
  ss=sp.inputs[key]
  if ss.is_linked:
   prev=ss.links[0].from_socket;sn.links.new(mix(sn,1.,prev,(.32,.36,.40,1),'MULTIPLY'),ss)
 sp.inputs['Specular IOR Level'].default_value=.1;sp.inputs['Emission Strength'].default_value=.018
 # create a combined irregular rock mesh (icospheres warped); using ground ray-cast for placement.
 inv=ground.matrix_world.inverted()
 verts=[];faces=[]
 for i in range(320):
  y=rng.uniform(.75,12.5);x=rng.uniform(-7.4,7.4)
  if y<3.2 and abs(x)<1.22:continue
  if y<1.0 and abs(x)<.4:continue
  hit,loc,_,_=ground.ray_cast(inv@Vector((x,y,10)),inv.to_3x3()@Vector((0,0,-1)))
  if not hit:continue
  z=(ground.matrix_world@loc).z
  r=rng.uniform(.055,.22) if y<3.5 else rng.uniform(.07,.34)
  sx=r*rng.uniform(.65,1.5);sy=r*rng.uniform(.7,1.55);sz=r*rng.uniform(.22,.65)
  angle=rng.uniform(0,6.28);start=len(verts)
  # 2 irregular rings + apex creates angular irregular chipped rock.
  for j in range(7):
   a=angle+j*math.tau/7;u=rng.uniform(.7,1.2);verts.append((x+sx*u*math.cos(a),y+sy*u*math.sin(a),z-.025))
  for j in range(7):
   a=angle+j*math.tau/7+.25;u=rng.uniform(.38,.82);verts.append((x+sx*u*math.cos(a),y+sy*u*math.sin(a),z+sz*rng.uniform(.55,1)))
  verts.append((x+.14*sx,y-.12*sy,z+sz*1.1))
  for j in range(7):
   k=(j+1)%7;faces.append((start+j,start+k,start+7+k,start+7+j));faces.append((start+7+j,start+7+k,start+14))
 me=bpy.data.meshes.new('LOOK2 broken scree geometry');me.from_pydata(verts,[],faces);me.update();me.materials.append(stone)
 o=bpy.data.objects.new('LOOK2 broken scree geometry',me);col.objects.link(o)
 # Sun center projected from f120 pixel (35,38) to sky wall y=45, behind all scene objects.
 sun_hotspot((-27.5,45,19.8),(5.5,2,4.6),(1.05,2,.9),4.1)
 glare()
 light('LOOK2 low sun rim',(-3.6,4.3,2.65),(-.25,1.9,.9),760,(1,.76,.49),2.0,3.4)
 # Feathered midgap haze centered behind figures and mostly in front of distant stand-in.
 fog('LOOK2 luminous midgap',(1.55,10.5,2.3),(9.5,8.5,4.8),.012,.045,(.81,.79,.75),(1,.93,.85))
else:
 # Divide by world distance: dark low ground, warmer/higher far slope.
 cr=nt.nodes.get('Color Ramp')
 for e in cr.color_ramp.elements:
  e.color=tuple([.125*v for v in e.color[:3]]+[1])
 # increase distant coating already added in round1 to lift the back without flattening near area.
 oldem=nt.nodes.get('Emission');oldem.inputs[0].default_value=(.16,.128,.100,1)
 strength=oldem.inputs[1]
 if strength.is_linked:
  old=strength.links[0].from_socket
  # Primarily lift the right ridge: left/middle remain readable dark silhouettes.
  right=add(nt,.35,mul(nt,smooth(nt,xyz.outputs['X'],.4,5.0),2.1))
  nt.links.new(mul(nt,old,right),strength)
 # warm face and nearby edge; actual emitter aimed only toward frontal subject.
 for m in bpy.data.materials:
  if m.name.split('.')[0]=='颜' and m.use_nodes:
   for n in m.node_tree.nodes:
    if n.type=='EMISSION' and n.inputs[0].is_linked and n.label!='LOOK2 directional grazing rim':n.inputs[1].default_value=3.40
 light('LOOK2 close warm hair edge',(1.1,.15,2.15),(-.32,-1.15,1.42),135,(1,.73,.43),.65,1.55)
 # broad right-hand airborne orange mist in front of the target slope.
 fog('LOOK2 right glowing mist',(4.3,11.5,2.45),(11.5,10,5.5),.014,.056,(.82,.75,.65),(1,.80,.62))
 # Terrain-attached irregular lava streams on distant slope. A mask by y/z prevents lava on actor feet.
 # Geometric ribbon follows ground ray-casts. Avoid projecting emission into foreground.
 lava=bpy.data.materials.new('LOOK2 molten seams');lava.use_nodes=True;n=lava.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(.28,.035,.003,1);n.inputs['Emission Color'].default_value=(1,.24,.022,1);n.inputs['Emission Strength'].default_value=1.65;n.inputs['Roughness'].default_value=.76
 inv=ground.matrix_world.inverted()
 def h(x,y):
  hit,loc,_,_=ground.ray_cast(inv@Vector((x,y,18)),inv.to_3x3()@Vector((0,0,-1)));return (ground.matrix_world@loc).z if hit else -.1
 for j,(cx,cy) in enumerate([(4.3,10.7),(5.8,13.2),(7.8,17.6)]):
  v=[];f=[]
  for k in range(22):
   t=k/21;x=cx+(t-.5)*1.8+.16*math.sin(t*16+j);y=cy+.3*math.sin(t*9+j)+.30*t
   wd=(.010+.022*math.sin(math.pi*t)**2)*rng.uniform(.65,1.2)
   for sign in [-1,1]:
    yy=y+sign*wd;v.append((x,yy,h(x,yy)+.022))
   if k:f.append((2*k-2,2*k-1,2*k+1,2*k))
  me=bpy.data.meshes.new('LOOK2 lava seam');me.from_pydata(v,[],f);me.update();me.materials.append(lava);ob=bpy.data.objects.new('LOOK2 lava seam',me);col.objects.link(ob)
  l=bpy.data.lights.new('LOOK2 lava reflected glow','POINT');l.color=(1,.36,.075);l.energy=18;l.shadow_soft_size=.65;ob=bpy.data.objects.new('LOOK2 lava reflected glow',l);col.objects.link(ob);ob.location=(cx,cy,h(cx,cy)+.30)
 # Fainter actual volume lighting near distant right ridge, avoid camera-side fill.
 light('LOOK2 mist light',(6.2,15,4.2),(4.7,11,1.9),320,(1,.77,.52),3.)
# No edit to original actions/camera/PMX geometry; assert before saving.
a1=fingerprint();c1=camera_fp();s.frame_set(15 if shot=='A2' else 47);g1=actor_fp()
assert a0==a1 and c0==c1 and g0==g1,(a0,a1,c0,c1,g0,g1)
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath=str(w/'render'/shot/'f_')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(w/(shot+'_round2.blend')),compress=True)
(w/'logs'/(shot+'-freeze.json')).write_text(json.dumps({'action_before':a0,'action_after':a1,'camera_before':c0,'camera_after':c1,'actor_mesh_before':g0,'actor_mesh_after':g1,'rim_material_count':rim_count,'added_objects':len(col.objects)},indent=2))
for f in ([1,15,48] if shot=='A2' else [1,47,75]):
 s.frame_set(f);s.render.filepath=str(w/'samples'/f'{shot}_{f:04d}.png');bpy.ops.render.render(write_still=True)
