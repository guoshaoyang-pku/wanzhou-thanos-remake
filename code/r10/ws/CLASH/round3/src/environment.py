import bpy,math,random,json
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
rng=random.Random(10037)
# Keep the R2 physical floor exactly unchanged. Add new LOOK-style exterior layers
# in world space beyond actor paths; all source footage remains analysis-only.
col=bpy.data.collections.new('R3 far ruins, cloud and atmospheric depth');s.collection.children.link(col)
def relocate(o):
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o);return o
def mat(name,c,rough=.86,em=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=rough
 p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=em;return m
def mm(nt,op,a,b=0):
 n=nt.nodes.new('ShaderNodeMath');n.operation=op
 for i,x in enumerate((a,b)):
  if isinstance(x,(int,float)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
def mix(nt,fac,a,b,op='MIX'):
 n=nt.nodes.new('ShaderNodeMixRGB');n.blend_type=op
 for i,x in enumerate((fac,a,b)):
  if isinstance(x,(tuple,list,int,float)):n.inputs[i].default_value=x
  else:nt.links.new(x,n.inputs[i])
 return n.outputs[0]
def ramp(nt,src,stops):
 n=nt.nodes.new('ShaderNodeValToRGB');r=n.color_ramp
 r.elements[0].position=stops[0][0];r.elements[0].color=stops[0][1]
 r.elements[1].position=stops[-1][0];r.elements[1].color=stops[-1][1]
 for pos,c in stops[1:-1]:r.elements.new(pos).color=c
 nt.links.new(src,n.inputs[0]);return n.outputs[0]
def textured(name,lo,hi,scale,em=.08):
 m=mat(name,lo,em=em);nt=m.node_tree;g=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=3.5;nt.links.new(g.outputs['Position'],n.inputs['Vector'])
 c=ramp(nt,n.outputs['Fac'],[(.20,(*lo,1)),(.75,(*hi,1))]);p=nt.nodes.get('Principled BSDF');nt.links.new(c,p.inputs['Base Color']);nt.links.new(c,p.inputs['Emission Color'])
 b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.34;b.inputs['Distance'].default_value=.14;nt.links.new(n.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs[0],p.inputs['Normal']);return m
near=textured('R3 basalt charcoal near',(.027,.029,.031),(.095,.082,.069),1.4,.04)
mid=textured('R3 ruin silhouette mid',(.049,.051,.053),(.128,.116,.10),.8,.10)
far=textured('R3 dusty broken skyline far',(.10,.10,.102),(.18,.162,.142),.36,.34)
iron=mat('R3 oxidized sparse rebar',(.025,.020,.018),.66)
# Hide R2 stylized smooth hills and repeated simple square pillars; keep geometry
# but do not erase original R2 data. Replace with irregular jagged ranges and ruins.
for o in list(O):
 if o.name.startswith(('R2 terrain ring','R2 fractured wall','R2 fallen lintel')):o.hide_render=True
def ring(name,radius,material,base,amp,phase):
 N=192;verts=[];faces=[]
 for i in range(N):
  a=math.tau*i/N
  h=base+amp*(.38*math.sin(3*a+phase)+.32*math.sin(5*a+phase*.7)+.17*math.sin(13*a+phase)+.12*math.sin(31*a+phase*.5))+rng.uniform(-.28,.28)
  for k in range(5):
   t=k/4;r=radius-4.8*(1-t)+.4*math.sin(a*9+phase);verts.append((r*math.cos(a),r*math.sin(a),-.6+(max(.25,h)+.6)*t**1.5))
 for i in range(N):
  j=(i+1)%N
  for k in range(4):faces.append((5*i+k,5*j+k,5*j+k+1,5*i+k+1))
 mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();o=O.new(name,mesh);col.objects.link(o);mesh.materials.append(material)
 for p in mesh.polygons:p.use_smooth=True
ring('R3 distant broken ridge',44,far,6.4,4.1,.8)
ring('R3 middle serrated ridge',30,mid,3.6,3.1,2.0)
ring('R3 foreground eroded earth',19,near,1.35,1.7,1.2)
# A fractured wall slab is an irregular extruded polygon, not a rectangular domino.
def wall(name,center,w,depth,h,az,material):
 x0=-w/2;x1=w/2
 # asymmetric chips at top and flank; silhouette intentionally not repeated
 profile=[(x0,0),(x1,0),(x1-rng.uniform(.02,.17)*w,h*rng.uniform(.63,.82)),(w*.18,h*rng.uniform(.68,.93)),(w*.03,h),(-w*.14,h*rng.uniform(.83,.99)),(x0+rng.uniform(.04,.20)*w,h*rng.uniform(.74,.97))]
 verts=[(x,y,z) for y in [-depth/2,depth/2] for x,z in profile];n=len(profile)
 faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();m.materials.append(material);o=O.new(name,m);col.objects.link(o);o.location=center;o.rotation_euler=(rng.uniform(-.10,.10),rng.uniform(-.12,.12),az)
 return o
def beam(name,a,b,width,material):
 a=V(a);b=V(b);bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)*.5);o=relocate(bpy.context.object);o.name=name;o.dimensions=(width,width,(b-a).length);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();o.data.materials.append(material);return o
# Clustered remnants, silhouettes staggered in depth with actual negative-space portals.
# R3 C camera follows +X from left, so reserve a corridor along |y|<3.
groups=[(7.8,-7.0,3.9,.3),(14,-5.8,5.3,.6),(13,6.3,5.7,-.32),(20,9.4,7.6,-.2),(25,-13,8.5,.4),(-10,8.7,4.4,.1),(-13,-9.5,5.8,-.6),(-21,13,7.8,.2),(0,17,6.5,.4),(0,-18,6.0,-.3),(28,2,7.4,.3),(37,-5,11,.1)]
for gi,(x,y,h,az) in enumerate(groups):
 material=near if math.hypot(x,y)<14 else mid if math.hypot(x,y)<26 else far
 d=V((math.cos(az),math.sin(az),0));v=V((x,y,0))
 width=rng.uniform(1.0,1.7);span=rng.uniform(2.5,3.6)
 for j in [-1,1]:
  base=v+d*(j*span*.5)
  wall('R3 broken portal pier',base,width,rng.uniform(.7,1.1),h*rng.uniform(.78,1.05),az,material)
 # only some groups retain a crumbling lintel, some have a gap
 if gi%3!=1:
  z=h*.66;a=v-d*span*.57+V((0,0,z));b=v+d*span*.26+V((0,0,z+rng.uniform(-.30,.35)))
  beam('R3 broken overhead lintel',a,b,rng.uniform(.32,.66),material)
 for j in range(rng.randint(1,3)):
  q=v+d*rng.uniform(-3.8,3.8)+V((rng.uniform(-.8,.8),rng.uniform(-.9,.9),0))
  if abs(q.y)>3.8:
   wall('R3 fractured building shell',q,rng.uniform(.7,2.1),rng.uniform(.3,.65),h*rng.uniform(.22,.72),az+rng.uniform(-.35,.35),material)
 for j in range(2):
  a=v+d*(j-.5)*span+V((0,0,h*.75));b=a+V((rng.uniform(-.7,.7),rng.uniform(-.45,.45),rng.uniform(.3,1.0)))
  beam('R3 exposed bent rebar',a,b,.024,iron)
# Broken rock piles at foreground edges, clear of all pose and foot paths.
for i in range(75):
 x=rng.uniform(-12,18);y=rng.choice([-1,1])*rng.uniform(3.5,12.5);sc=rng.uniform(.13,.53)
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1,location=(x,y,sc*.30));o=relocate(bpy.context.object);o.name='R3 fractured ash slab'
 for v in o.data.vertices:v.co*=rng.uniform(.65,1.3)
 o.scale=(sc*rng.uniform(.7,2.0),sc*rng.uniform(.7,1.6),sc*rng.uniform(.30,.72));o.rotation_euler=(rng.random(),rng.random(),rng.random()*math.tau);o.data.materials.append(near)
# Multi-scale clouds with warm, strongly backlit opening at +X/+Y. Existing R2
# dome and visible ground remain, but no flat brown sky.
sky=bpy.data.materials['R2 warm cloud sky'];nt=sky.node_tree
em=next(n for n in nt.nodes if n.type=='EMISSION')
norm=next(n for n in nt.nodes if n.type=='VECT_MATH' and n.operation=='NORMALIZE')
# actual direction of setting sun, source scene does not provide metric sun position
n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=6.5;n.inputs['Detail'].default_value=5.;n.inputs['Roughness'].default_value=.70;nt.links.new(norm.outputs[0],n.inputs['Vector'])
c=ramp(nt,n.outputs['Fac'],[(.18,(.045,.055,.070,1)),(.38,(.12,.14,.16,1)),(.54,(.30,.29,.27,1)),(.69,(.76,.62,.43,1)),(.83,(1.20,1.00,.75,1))])
dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=V((.83,.45,.32)).normalized();nt.links.new(norm.outputs[0],dot.inputs[0])
z=mm(nt,'POWER',mm(nt,'MAXIMUM',dot.outputs['Value'],0),6);gl=mm(nt,'POWER',mm(nt,'MAXIMUM',dot.outputs['Value'],0),95)
war=ramp(nt,n.outputs['Fac'],[(.16,(.24,.12,.06,1)),(.38,(.62,.31,.14,1)),(.55,(1.7,1.0,.50,1)),(.72,(3.2,2.1,1.0,1)),(.86,(4.8,3.3,1.75,1))])
c=mix(nt,z,c,war);c=mix(nt,gl,c,(13.0,7.4,2.65,1))
old=em.inputs[0].links[0].from_socket
nt.links.new(mix(nt,.74,old,c),em.inputs[0])
# Spatial fog only on distant/mid layers, preserving actual local combat silhouettes.
def fog(name,loc,dim,density):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=relocate(bpy.context.object);o.name=name;o.dimensions=dim
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();g=nt.nodes.new('ShaderNodeNewGeometry');n=nt.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=.20;n.inputs['Detail'].default_value=2.5;nt.links.new(g.outputs['Position'],n.inputs['Vector']);d=n.inputs['W'].driver_add('default_value');d.driver.expression='frame*0.007'
 r=nt.nodes.new('ShaderNodeMapRange');r.inputs['From Min'].default_value=.26;r.inputs['From Max'].default_value=.74;r.inputs['To Min'].default_value=density*.14;r.inputs['To Max'].default_value=density;nt.links.new(n.outputs['Fac'],r.inputs[0])
 pv=nt.nodes.new('ShaderNodeVolumePrincipled');nt.links.new(r.outputs[0],pv.inputs['Density']);pv.inputs['Color'].default_value=(.73,.64,.51,1);pv.inputs['Anisotropy'].default_value=.42
 out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(pv.outputs['Volume'],out.inputs['Volume']);o.data.materials.append(m)
fog('R3 distant smoky air east',(23,1,4.8),(23,39,12),.018)
fog('R3 low warm dust east',(12,0,1.0),(13,18,2.2),.014)
fog('R3 mid dusty horizon north',(0,22,3.3),(42,13,8.0),.010)
fog('R3 mid dusty horizon south',(0,-22,3.3),(42,13,8.0),.010)
# Rim direction and sky consistent. Do not change contact light or animation.
d=bpy.data.lights.new('R3 warm sun through ruins','SUN');d.energy=1.30;d.color=(1,.71,.42);d.angle=.17;o=O.new(d.name,d);col.objects.link(o);o.rotation_euler=V((-.83,-.45,-.32)).to_track_quat('-Z','Y').to_euler()
# Camera lens small late push, so tall character's f729 reads near requested 0.75.
# Only C lens changes, never camera marker or hero's skeleton.
c=O['C low wide follow'];c.data.lens=26;c.data.keyframe_insert('lens',frame=588);c.data.keyframe_insert('lens',frame=688)
c.data.lens=27.0;c.data.keyframe_insert('lens',frame=729)
for ac in bpy.data.actions:
 if ac.name.startswith('C low wide follow'):
  for fc in ac.fcurves:
   if fc.data_path=='lens':
    for k in fc.keyframe_points:k.interpolation='LINEAR'
# The sky/fog/ruins are all actual rendered assets, no reference clips.
assert not any(x.source in ('MOVIE','SEQUENCE') for x in bpy.data.images)
s.frame_set(607);s.render.resolution_x=960;s.render.resolution_y=540;s.eevee.taa_render_samples=12
s.render.filepath=str(W/'render/f_');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_R3.blend'))
for f in [505,559,577,595,607,729]:
 s.frame_set(f);s.render.filepath=str(W/'canary'/f'f_{f:04}.png');bpy.ops.render.render(write_still=True)
print('ENV_OBJECTS',len(col.objects),flush=True)

