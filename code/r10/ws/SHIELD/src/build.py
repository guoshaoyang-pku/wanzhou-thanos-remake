"""R10 SHIELD, 4K frame-number timeline. Inputs only local official rig + shield.
All changes to this work area; no source image ever loaded in Blender."""
import bpy, math, json, sys, random
from pathlib import Path
from mathutils import Vector, Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1]
A=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/dracaene'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.fps=30
s.render.threads_mode='FIXED';s.render.threads=4
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.frame_start=990;s.frame_end=1383
s.view_settings.view_transform='AgX';s.view_settings.exposure=.25
s.render.film_transparent=False
V=Vector
rng=random.Random(193)
def up():bpy.context.view_layer.update()
def aim(o,p):o.rotation_mode='QUATERNION';o.rotation_quaternion=(V(p)-o.location).to_track_quat('-Z','Y')
def mat(n,c,r=.7,m=0):
 a=bpy.data.materials.new(n);a.use_nodes=True;a.diffuse_color=(*c,1);p=a.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m;return a
def mesh(n,vs,fs,m):
 d=bpy.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();o=bpy.data.objects.new(n,d);s.collection.objects.link(o);d.materials.append(m);return o
def cube(n,l,sc,m):
 bpy.ops.mesh.primitive_cube_add(size=2,location=l);o=bpy.context.object;o.name=n;o.scale=sc;o.data.materials.append(m);return o
def ellipsoid(n,l,sc,m):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,location=l);o=bpy.context.object;o.name=n;o.scale=sc;o.data.materials.append(m)
 for p in o.data.polygons:p.use_smooth=True
 return o
def lamp(n,l,t,c,e,size,kind='AREA'):
 d=bpy.data.lights.new(n,kind);d.energy=e;d.color=c
 if kind=='AREA':d.shape='DISK';d.size=size
 elif kind=='POINT':d.shadow_soft_size=size
 o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=l;aim(o,t);return o
def key(o,f,props=('location','rotation_quaternion','scale')):
 for p in props:o.keyframe_insert(data_path=p,frame=f)
def lerp(a,b,t):
 if isinstance(a,(tuple,list)):return V(a).lerp(V(b),t)
 return a+(b-a)*t
def sample(keys,f,smooth=False):
 if f<=keys[0][0]:return keys[0][1]
 for (a,u),(b,v) in zip(keys,keys[1:]):
  if f<=b:
   t=(f-a)/(b-a)
   if smooth:t=t*t*(3-2*t)
   return lerp(u,v,t)
 return keys[-1][1]
def smoothstep(a,b,f):
 t=max(0,min(1,(f-a)/(b-a)));return t*t*(3-2*t)
# Stage -- deliberately low complexity, stable landmarks throughout camera movement.
world=bpy.data.worlds.new('Amber storm blocking');world.use_nodes=True;s.world=world
nodes=world.node_tree.nodes;links=world.node_tree.links
tc=nodes.new('ShaderNodeTexCoord');noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5.5;noise.inputs['Detail'].default_value=3;links.new(tc.outputs['Normal'],noise.inputs['Vector'])
ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.24;ramp.color_ramp.elements[0].color=(.055,.085,.12,1);ramp.color_ramp.elements[1].position=.8;ramp.color_ramp.elements[1].color=(.37,.34,.28,1);links.new(noise.outputs['Fac'],ramp.inputs[0]);links.new(ramp.outputs[0],nodes['Background'].inputs['Color']);nodes['Background'].inputs['Strength'].default_value=.40
sun=lamp('warm backlight',(-7,8,10),(0,0,1),(1,.78,.52),2.4,1,'SUN')
lamp('hero key',(-3,-5,4),(0,0,.9),(.82,.89,1),220,5)
lamp('rim',(-3,4,3),(0,0,1),(1,.72,.41),550,3)
soil=mat('dry charcoal soil',(.075,.059,.045),.95)
n=soil.node_tree.nodes;l=soil.node_tree.links
tex=n.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=12;tex.inputs['Detail'].default_value=4
cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.026,.023,.021,1);cr.color_ramp.elements[1].color=(.072,.063,.052,1);l.new(tex.outputs['Fac'],cr.inputs[0]);l.new(cr.outputs[0],n.get('Principled BSDF').inputs['Base Color'])
bu=n.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.65;bu.inputs['Distance'].default_value=.13;l.new(tex.outputs['Fac'],bu.inputs['Height']);l.new(bu.outputs[0],n.get('Principled BSDF').inputs['Normal'])
cube('ground',(0,0,-.055),(22,22,.055),soil)
stone=mat('ruin silhouettes',(.075,.066,.055),.93)
# merged irregular rocks, avoid both actors' central footprint
verts=[];faces=[]
for i in range(160):
 x=rng.uniform(-14,14);y=rng.uniform(-13,18)
 if abs(x)<2.5 and -3<y<4:continue
 w=rng.uniform(.09,.45);h=w*rng.uniform(.3,1.2);idx=len(verts)
 verts.append((x,y,h))
 for k in range(6):
  ang=k*math.tau/6;verts.append((x+w*math.cos(ang),y+w*.8*math.sin(ang),0))
 faces.extend([(idx,idx+1+k,idx+1+(k+1)%6) for k in range(6)])
mesh('debris scattered outside fighting area',verts,faces,stone)
for i in range(7):
 x=-12+i*4.1;y=11+rng.uniform(-2,3);h=rng.uniform(1.8,4.6)
 o=cube('broken columns',(x,y,h/2),(.18,.28,h/2),stone);o.rotation_euler.y=rng.uniform(-.35,.35)
 for j in [1,2]:
  q=cube('broken cross beam',(x+.5,y,j*h/3),(.9,.11,.10),stone);q.rotation_euler.y=.2*j
for i in range(11):
 x=i*4.2-21;y=18;h=rng.uniform(1.7,4.8)
 ellipsoid('far ridge',(x,y,-.5),(3.8,3,h),stone)
# Native PMX, retain armature, actual cloth and face meshes. Disable simulation-only geometry render.
def load(fn,cn,root,arm,body):
 with bpy.data.libraries.load(str(A/fn),link=False) as (src,dst):dst.collections=[cn]
 c=dst.collections[0];s.collection.children.link(c)
 r=bpy.data.objects[root];a=bpy.data.objects[arm];m=bpy.data.objects[body]
 for o in list(c.all_objects):
  if o.type=='MESH' and o!=m:o.hide_render=True
 return r,a,m
H,rig,hero=load('rig.blend','SUNBRINGER_DRACAENE','SB_DRACAENE','德蕾琪娜_arm','德蕾琪娜_mesh')
S,srig,shield=load('prop.blend','SUNBRINGER_DRACAENE_PROP','SB_DRACAENE_PROP','武器_arm','武器_mesh')
H.rotation_mode='QUATERNION';S.rotation_mode='QUATERNION'
# Source PMX prop center is local z=-0.6287. Silver front is -Y, blue rear +Y.
SC=V((0,0,-.62870985));up()
dg=bpy.context.evaluated_depsgraph_get();ev=shield.evaluated_get(dg)
sv=[shield.matrix_world@v.co for v in ev.data.vertices]
front=min(sv,key=lambda p:p.y).copy()
print('PROP FRONT SUPPORT',tuple(front),flush=True)
# handhold points near the blue back, grip helper physically tied to prop;
# no unrelated camera-dependent movement.
gripmat=mat('shield rear handle proxy',(.07,.08,.12),.52,.55)
handle=ellipsoid('shield rear grip (blocking)',(0,0,0),(.11,.025,.032),gripmat)
handle.parent=S;handle.location=(0,.047,-.6287)
for side in ['左','右']:
 for bname in (side+'腕',side+'ひじ',side+'手首',side+'足ＩＫ',side+'つま先ＩＫ'):
  if bname in rig.pose.bones:rig.pose.bones[bname].rotation_mode='QUATERNION'
for bname in ['上半身','上半身2','首','頭']:
 rig.pose.bones[bname].rotation_mode='QUATERNION'
def worldpoint(pb):return rig.matrix_world@pb.head
def rotate_world(pb,axis,deg):
 q=(rig.matrix_world @ pb.bone.matrix_local).to_quaternion()
 pb.rotation_quaternion=Quaternion(q.inverted()@V(axis),math.radians(deg))
def direction(pb,vec):
 local=rig.matrix_world.to_3x3().inverted()@V(vec);local.normalize()
 old=pb.matrix.copy();d=(pb.tail-pb.head).normalized()
 m=(d.rotation_difference(local).to_matrix()@old.to_3x3()).to_4x4();m.translation=old.translation;pb.matrix=m;up()
def set_target(pb,p):
 m=pb.matrix.copy();m.translation+=rig.matrix_world.inverted().to_3x3()@(V(p)-worldpoint(pb));pb.matrix=m;up()
def solve_arm(side,target,pole):
 a,b=rig.pose.bones[side+'腕'],rig.pose.bones[side+'ひじ']
 p=worldpoint(a);l1=(rig.matrix_world@a.tail-p).length;l2=(rig.matrix_world@b.tail-worldpoint(b)).length
 vec=V(target)-p;d=min(max(vec.length,.04),l1+l2-.004);axis=vec.normalized()
 w=V(pole)-p;w-=axis*w.dot(axis)
 if w.length<.001:w=axis.cross(V((0,0,1)))
 w.normalize();x=(d*d+l1*l1-l2*l2)/(2*d);h=math.sqrt(max(0,l1*l1-x*x));el=p+axis*x+w*h
 direction(a,el-p);direction(b,p+axis*d-worldpoint(b))
 return (worldpoint(rig.pose.bones[side+'手首'])-V(target)).length
# articulated replaceable proxy. No sculpt detail: limbs have actual joint positions.
purple=mat('TITAN proxy skin',(.20,.115,.28),.78)
gold=mat('TITAN proxy ochre armor',(.35,.20,.075),.4,.7)
black=mat('TITAN proxy dark armor',(.055,.06,.08),.8)
metal=mat('TITAN proxy sword',(.44,.48,.55),.32,.8)
T={}
for name,ma in [('torso',gold),('hips',black),('head',purple),('neck',purple),('shoulderL',gold),('shoulderR',gold),('upperL',purple),('upperR',purple),('lowerL',gold),('lowerR',gold),('handL',purple),('handR',purple),('thighL',black),('thighR',black),('shinL',gold),('shinR',gold),('bootL',black),('bootR',black)]:
 T[name]=ellipsoid('TITAN_REPLACE_'+name,(0,0,0),(.1,.1,.1),ma);T[name].rotation_mode='QUATERNION'
def part(n,p,sc):
 o=T[n];o.location=p;o.scale=sc;o.rotation_quaternion=Quaternion()
def seg(n,a,b,r):
 o=T[n];a,b=V(a),V(b);o.location=(a+b)/2;o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale=(r,r,(b-a).length/2+r*.45)
# Sword mesh local coordinates from tip at z=0 towards hilt at z=1.28.
# All blade vertices behind contact tip's supporting halfspace by construction.
vs=[(0,0,0),(-.115,-.022,.20),(.115,-.022,.20),(.115,.022,.20),(-.115,.022,.20),
    (-.115,-.025,1.18),(.115,-.025,1.18),(.115,.025,1.18),(-.115,.025,1.18)]
fs=[(0,2,1),(0,3,2),(0,4,3),(0,1,4),(1,2,6,5),(2,3,7,6),(3,4,8,7),(4,1,5,8),(5,6,7,8)]
sword=mesh('TITAN_REPLACE_blade',vs,fs,metal);sword.rotation_mode='QUATERNION'
hilt=ellipsoid('TITAN_REPLACE_hilt',(0,0,0),(.05,.05,.17),black);hilt.parent=sword;hilt.location=(0,0,1.34)
guard=cube('TITAN_REPLACE_guard',(0,0,0),(.20,.05,.035),gold);guard.parent=sword;guard.location=(0,0,1.18)
# Secondary blade beyond hilt, representing double-ended sword.
other=mesh('TITAN_REPLACE_opposite_blade',[(x,y,2.83-z) for x,y,z in vs],fs,metal);other.parent=sword
# Small spatial flash, no overlays and no lights before impact.
fx=lamp('blade-shield contact point',(0,0,0),(0,0,0),(1,.68,.27),0,.08,'POINT')
glowmat=mat('contact emissive',(.9,.4,.06))
pn=glowmat.node_tree.nodes.get('Principled BSDF');pn.inputs['Emission Color'].default_value=(1,.64,.16,1);pn.inputs['Emission Strength'].default_value=7
sparks=[ellipsoid('contact spark '+str(i),(0,0,-10),(.012,.012,.08),glowmat) for i in range(9)]
for o in sparks:o.rotation_mode='QUATERNION'
# Per-frame blocking. Hero height 1.38m; titan nominal 2.45m.
# Use common actor trajectory except explicit offscreen B0 and B1 beginnings.
hkeys=[(990,(-2.8,0,0)),(1012,(-2.8,0,0)),(1013,(-1.1,.02,.22)),(1014,(-.58,.02,.43)),(1015,(-.42,0,.17)),(1018,(-.36,0,-.07)),(1020,(-.36,0,-.105)),(1025,(-.36,0,-.07)),(1052,(-.36,0,-.085)),(1088,(-.36,0,-.10)),(1101,(-.36,0,-.10)),(1115,(-.36,0,-.08)),(1130,(-.36,0,-.12)),(1136,(-.36,-.07,-.06)),(1154,(-.36,-.07,-.035)),(1165,(-.36,-.07,-.12)),(1175,(-.36,-.12,-.11)),(1184,(-.36,-.12,-.08)),(1204,(-.36,-.12,-.14)),(1211,(-.36,-.18,-.08)),(1232,(-.36,-.18,-.16)),(1235,(-.43,-.24,-.10)),(1260,(-.43,-.24,-.12)),(1262,(-.43,-.24,-.14)),(1264,(-.6,-.43,.16)),(1266,(-.89,-.84,.22)),(1270,(-1.14,-1.16,.18)),(1275,(-1.17,-1.19,.22)),(1383,(-1.17,-1.19,.22))]
tkeys=[(990,(0,.05,-.15)),(992,(0,-.65,-.25)),(994,(0,-1.35,.42)),(996,(0,-2.1,1.8)),(998,(0,-2.9,3.1)),(999,(.40,2.50,.55)),(1004,(.42,2.12,.93)),(1008,(.40,1.85,.75)),(1012,(.4,1.48,.22)),(1015,(.39,1.48,.18)),(1018,(.38,1.44,-.10)),(1023,(.4,1.45,-.04)),(1088,(.4,1.44,-.10)),(1116,(.45,1.45,-.04)),(1130,(.4,1.37,-.09)),(1136,(.52,1.75,.05)),(1154,(.48,1.72,0)),(1165,(.4,1.39,-.08)),(1171,(.45,1.53,0)),(1185,(.42,1.6,0)),(1204,(.4,1.35,-.08)),(1212,(.45,1.5,-.02)),(1221,(.45,1.65,0)),(1232,(.4,1.39,-.10)),(1236,(.46,1.65,0)),(1255,(.43,1.55,0)),(1260,(.38,1.31,-.12)),(1263,(.4,1.31,-.13)),(1270,(.46,1.44,-.04)),(1336,(.46,1.44,-.04)),(1348,(.46,1.44,0)),(1369,(.46,1.44,.02)),(1383,(.46,1.44,0))]
yawkeys=[(990,0),(1013,-.8),(1015,-.35),(1020,0),(1099,0),(1115,math.pi*.85),(1135,math.pi),(1262,math.pi),(1271,math.pi*1.75),(1383,math.pi*1.75)]
rollkeys=[(990,0),(1014,-.24),(1019,0),(1231,0),(1235,.24),(1259,0),(1263,-.25),(1266,-.8),(1271,-1.47),(1383,-1.47)]
# Blade attack poses: (direction from hilt toward tip), hilt z, hilt forward offset.
free=[(990,(-.8,-.5,-.4),1.25,-.55),(993,(-.4,-.4,-.8),1.45,-.5),(998,(-.4,-.4,-.8),1.8,-.5),(999,(-.4,-.2,.8),2.17,-.35),(1004,(.1,-.1,1),2.51,-.30),(1010,(.0,-.5,.86),2.55,-.35),(1015,(.0,-.7,-.7),2.1,-.45),(1105,(-.7,-.5,.45),1.95,-.42),(1116,(.7,-.45,-.1),1.35,-.45),(1124,(.4,-.5,.65),1.55,-.42),(1134,(-.8,-.22,.58),2.06,-.43),(1142,(.85,-.4,.2),1.80,-.35),(1150,(0,-.3,.95),2.5,-.3),(1157,(.6,-.15,.78),2.5,-.3),(1162,(0,-.55,-.83),1.92,-.45),(1170,(-.75,-.35,-.3),1.32,-.43),(1185,(-.7,-.4,-.2),1.28,-.5),(1198,(-.4,-.1,.9),2.5,-.27),(1203,(.2,-.55,-.8),1.85,-.45),(1209,(-.9,-.35,0),1.55,-.48),(1214,(.9,-.28,.4),2.12,-.35),(1221,(.0,-.1,.98),2.5,-.27),(1230,(-.3,-.56,-.77),1.90,-.45),(1236,(-.6,-.3,-.65),1.23,-.46),(1245,(-.4,-.35,.8),1.95,-.35),(1250,(.8,-.1,.55),2.25,-.32),(1255,(0,-.15,.99),2.52,-.28),(1259,(0,-.55,-.83),1.86,-.45),(1268,(0,-.1,-.99),1.20,-.42),(1280,(0,-.08,-.99),1.20,-.42),(1336,(.8,-.25,-.5),1.26,-.48),(1344,(.5,-.35,-.65),1.3,-.46),(1351,(.05,-.1,.99),2.50,-.28),(1369,(0,-.08,.99),2.50,-.28),(1374,(-.9,-.3,.25),1.9,-.38),(1383,(.65,-.25,.72),1.55,-.45)]
def free_at(f):
 d=V(sample([(x,a) for x,a,b,c in free],f,True));d.y*=.025;d.normalize()
 z=sample([(x,b) for x,a,b,c in free],f,True)
 y=sample([(x,c) for x,a,b,c in free],f,True);return d,z,y
# Contact envelopes: no early light. Hold follows support point on actual evaluated shield.
events=[(1018,1104),(1130,1131),(1165,1167),(1204,1205),(1232,1232),(1260,1263)]
hits=[1020,1130,1165,1166,1204,1232,1260,1262]
def strength(f):
 return max([1 if a<=f<=b else max(0,1-min(abs(f-a),abs(f-b))/3) for a,b in events])
# camera definitions: location/start target, focal, end camera offset using source direction;
# actual camera transform follows a linear tracked arc for whip pans.
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
# loc, aim, lens0,lens1, endpoint position delta, yaw/pitch arc degrees, roll
camspec=[
 ((0,-3,.38),(0,.3,1.0),28,28,(0,.0,0),(-2,5),0),
 ((.10,-2.6,.28),(.42,1.85,1.7),28,35,(.04,.36,.0),(-3,5),-2),
 ((-2,-2.5,.65),(-.6,0,.9),35,35,(.03,0,0),(0,1),0),
 ((.55,-2.52,.48),(.02,.44,1.15),43,43,(.08,.03,.03),(7.5,1.2),-4),
 ((1.5,1.27,2.35),(.02,.35,1.02),42,42,(-.12,-.06,.02),(-7,-5),-12),
 ((1.1,-1.85,.65),(.02,.34,1.18),42,42,(.24,.05,.10),(23,-25),-11),
 ((1.5,-2.55,.7),(.10,.65,1.38),37,40,(.30,.02,.08),(-18,7),-5),
 ((3.0,-4.7,2.5),(.10,.60,1.0),33,33,(.05,.02,.0),(2,-2),0),
 ((1.16,.76,1.55),(-.20,.24,.95),32,32,(.04,-.05,.03),(13,-12),-6),
 ((1.7,-2.0,.36),(.4,1.5,1.62),31,32,(-.55,.0,.04),(-32,28),-8),
 ((1.10,.80,2.05),(-.20,.10,.96),34,34,(.16,-.10,.06),(-25,32),-16),
 ((1.65,-2.0,.30),(.4,1.5,1.62),32,32,(-.38,.02,.05),(-29,27),-6),
 ((2.6,-3.8,6.1),(-.0,.40,0.55),34,34,(0,0,0),(0,0),0),
 ((-1.85,1.20,1.65),(-.78,-.32,.37),48,48,(.01,.02,0),(2.7,-1.9),-7),
 ((.12,-3.7,.30),(.46,1.4,1.38),32,32,(.08,.01,.0),(7,-1),0)]
C=[]
for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
 d=bpy.data.cameras.new(f'B{i:02d}');d.sensor_width=36;d.clip_start=.045;d.clip_end=120
 o=bpy.data.objects.new(d.name,d);s.collection.objects.link(o);o.rotation_mode='QUATERNION';C.append(o)
 mark=s.timeline_markers.new(f'B{i:02d}',frame=a);mark.camera=o
s.camera=C[0]
# shared keying, evaluated witness metrics at critical frames.
receipt={};chosen={990,999,1013,1015,1018,1020,1052,1088,1089,1101,1115,1116,1130,1154,1165,1166,1185,1204,1222,1232,1236,1260,1262,1266,1275,1290,1313,1335,1336,1360,1383}
def uv(cam,p):
 v=world_to_camera_view(s,cam,V(p));return [round(v.x,4),round(1-v.y,4),round(v.z,4)]
def qorient(n,z):
 n=V(n).normalized();y=-n;z=V(z)-y*V(z).dot(y);z.normalize();x=y.cross(z).normalized();return Matrix((x,y,z)).transposed().to_quaternion()
# Every frame explicit keys. Local hero bones are reset before each solve.
bones=['上半身','上半身2','首','頭','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']
bones=[rig.pose.bones[n] for n in bones if n in rig.pose.bones]
footbase={'左':V((-.23,.12,.091)),'右':V((-.51,-.13,.091))}
for f in range(990,1384):
 i=next(k for k in range(15) if cuts[k]<=f<cuts[k+1]);a,b=cuts[i],cuts[i+1];u=(f-a)/max(1,b-a-1)
 # Do not evaluate old animation between keys: use explicit matrices.
 s.frame_set(f)
 h=V(sample(hkeys,f,True));t=V(sample(tkeys,f,True));yaw=sample(yawkeys,f,True);roll=sample(rollkeys,f,True)
 H.location=h;H.rotation_quaternion=Euler((roll,0,yaw),'XYZ').to_quaternion()
 for p in bones:p.location=(0,0,0);p.rotation_mode='QUATERNION';p.rotation_quaternion=Quaternion();p.scale=(1,1,1)
 up()
 # Bracing torso and head; grip target on actual shield back.
 crouch=1 if 1018<=f<=1262 else 0
 if f<1270:
  rotate_world(rig.pose.bones['上半身'],(1,0,0),(16 if f<1101 else -8)*crouch+4*math.sin((f-1015)*.10)*crouch)
  rotate_world(rig.pose.bones['頭'],(0,0,1),-12 if f<1115 else 8)
  rotate_world(rig.pose.bones['頭'],(1,0,0),-7 if 1120<=f<=1122 else 3)
 else:
  rotate_world(rig.pose.bones['首'],(1,0,0),-12*smoothstep(1290,1335,f))
 up()
 # Keep support targets world-fixed in prolonged blocks; replant only during explicit recoil/turn.
 if 1018<=f<=1262:
  shiftY=sample([(1018,0),(1130,0),(1136,-.07),(1165,-.07),(1175,-.12),(1204,-.12),(1211,-.18),(1232,-.18),(1235,-.24),(1262,-.24)],f,True)
  turn=smoothstep(1101,1115,f)
  for side in ['左','右']:
   base=footbase[side];px=base.x+(-.04 if side=='左' else .03)*turn
   pz=.125+.065*math.sin(math.pi*turn) if side=='左' else .091
   set_target(rig.pose.bones[side+'足ＩＫ'],(px,base.y+shiftY,pz))
 # Shield orientation: front normal to enemy, then tilts down during fall.
 n=V((.13,1,.10)).normalized()
 if f>=1101:n=V((.24,1,.18)).normalized()
 if 1166<=f<=1184:
  q=smoothstep(1166,1172,f)*(1-smoothstep(1180,1184,f));n=n.lerp(V((.65,.74,.18)).normalized(),q).normalized()
 if f>=1264:n=n.lerp(V((.05,.40,.91)).normalized(),smoothstep(1264,1272,f)).normalized()
 z=V((0,0,1)) if f<1264 else V((0,1,.2)).normalized()
 sq=qorient(n,z)
 scale=sample([(990,.07),(1013,.50),(1014,.87),(1015,1.27),(1020,1.32),(1383,1.32)],f,True)
 # Back center. At B3 shield to screen right of hero; when dropped, rests in front of torso.
 cen=h+V((.31,.32,1.02))
 if f>=1115:cen=h+V((.16,.39,1.01))
 if 1101<=f<1115:cen=h+V((.31-.15*turn,.32+.07*turn,1.02))
 if f<=1013:
  cen=h+V((.64,.62,1.03))
 if f==1014:
  cen=h+V((.43,.43,1.03))
 if f>=1264:
  q=smoothstep(1263,1267,f);cen=cen.lerp(V((-1.40,.12,.40)),q)
  if 1264<=f<=1267:cen+=V((-.13,.42,.13))*math.sin(math.pi*(f-1263)/5)
 S.scale=(scale,)*3;S.rotation_quaternion=sq;S.location=cen-sq@(SC*scale)
 up()
 # Grips near blue back; arms reach via two-bone geometry, other hand protective.
 gL=S.matrix_world@V((-.065,.065,SC.z));gR=S.matrix_world@V((.065,.065,SC.z))
 if f<1115:
  eL=solve_arm('左',gL,h+V((.3,-.12,.75)))
  eR=solve_arm('右',h+V((-.24,-.18,.78)),h+V((-.48,0,.81)))
 elif f<1265:
  eL=solve_arm('左',gL,h+V((-.43,.08,.72)))
  eR=solve_arm('右',gR,h+V((.36,.04,.75)))
 else:
  eL=solve_arm('左',h+H.rotation_quaternion@V((.16,-.10,1.04)),h+V((.4,0,.2)))
  eR=solve_arm('右',h+H.rotation_quaternion@V((-.20,-.10,.86)),h+V((-.4,0,.2)))
 up()
 # Official shape keys: brief brace and pain; no mouth/face work on proxy.
 for name,val in [('まばたき',max(0,1-abs(f-1121)/2) if 1118<=f<=1124 else (1-smoothstep(1310,1335,f) if 1290<=f<=1335 else 0)),('怒り',.30 if 1018<=f<=1263 else .0),('あ',.45 if 1263<=f<=1270 else .0)]:
  kb=hero.data.shape_keys.key_blocks.get(name)
  if kb:kb.value=val;kb.keyframe_insert(data_path='value',frame=f)
 key(H,f);key(S,f)
 for p in bones:key(p,f,('location','rotation_quaternion'))
 # exact actual support vertex on front of prop. Blade tip approaches from outward halfspace.
 support=S.matrix_world@front
 w=strength(f)
 d0,z0,y0=free_at(f);grip=t+V((-.02,-.80,z0))
 if 1168<=f<=1184:
  q=smoothstep(1167,1173,f)*(1-smoothstep(1181,1185,f));grip+=V((.90,.12,.20))*q
 tip0=grip+d0*1.32
 # Contact vector points from tip toward hilt: mostly upward / screen-right, slightly out.
 cd=(n*.22+V((.35 if i in [3,4,5] else -.15,0,.92))).normalized()
 tip=tip0.lerp(support,w);dir=(-d0).lerp(cd,w).normalized()
 # width tangent to shield at contact, local z points from tip to grip.
 wx=n.cross(dir)
 if wx.length<.03:wx=V((1,0,0)).cross(dir)
 wx.normalize();wy=dir.cross(wx).normalized()
 rot=Matrix((wx,wy,dir)).transposed().to_quaternion()
 if 1015<=f<=1263 and w<1:
  local=vs+[(x,y,2.83-z) for x,y,z in vs]
  cmin=min((tip+rot@V(v)-support).dot(n) for v in local)
  if cmin<.015:tip+=n*(.015-cmin)
 sword.location=tip;sword.rotation_quaternion=rot;key(sword,f,('location','rotation_quaternion'))
 up()
 # T proxy arms and legs track the blade hilt, with physically readable body poses.
 # Sword grip is shared by both hands; change torso forward when impact.
 hip=t+V((0,0,1.01));should=t+V((0,-.04-.08*w,1.86-.24*w));head=t+V((0,-.02-.04*w,2.22-.32*w))
 part('hips',hip,(.34,.26,.31));part('torso',(hip+should)/2,(.50,.29,.54));part('neck',should+V((0,0,.15)),(.19,.17,.20));part('head',head,(.215,.19,.29))
 for j,side in enumerate(['L','R']):
  sign=1 if side=='L' else -1
  sh=should+V((sign*.43,0,0));hand=tip+dir*(1.33+j*.15)
  elbow=sh.lerp(hand,.44)+V((sign*.21,.23,-.11))
  part('shoulder'+side,sh,(.27,.30,.24));seg('upper'+side,sh,elbow,.15);seg('lower'+side,elbow,hand+(elbow-hand).normalized()*.08,.095);part('hand'+side,hand,(.067,.067,.067))
  foot=t+V((sign*.29,(-.16 if j==0 else .22),.10))
  if f>=1018:foot.z=.10
  knee=(hip+foot)/2+V((sign*.05,-.13,-.01));seg('thigh'+side,hip+V((sign*.22,0,-.05)),knee,.20);seg('shin'+side,knee,foot,.16);part('boot'+side,foot+V((0,-.065,-.035)),(.16,.27,.11))
 for o in T.values():key(o,f)
 # only contact-emitted illumination. Fade 3f, spatial point + directional fragments.
 prev=max([e for e in hits if e<=f],default=-1000);dt=f-prev;energy=240*math.exp(-dt/1.3) if dt<=4 else 0
 fx.location=support;fx.data.energy=energy;fx.keyframe_insert('location',frame=f);fx.data.keyframe_insert('energy',frame=f)
 for k,o in enumerate(sparks):
  if dt<=4:
   v=V((math.cos(k*2.4),.18,math.sin(k*2.4))).normalized();o.location=support+v*(.035+dt*.09);o.rotation_quaternion=v.to_track_quat('Z','Y');o.scale=(.009,.009,.035*(1+dt)*(1-dt/5))
  else:o.location=(0,0,-10);o.scale=(0,0,0)
  key(o,f)
 # Independently named cameras; exact cuts via timeline markers. Track deliberate smooth arcs.
 loc,target,l0,l1,delta,angles,bank=camspec[i]
 cam=C[i];cam.location=V(loc)+V(delta)*u
 aim(cam,target)
 # angles represent a centered small arc, not random shake; fast B5/B10/B9.
 q=cam.rotation_quaternion.copy()
 yawc,pitch=angles
 cam.rotation_quaternion=q@Euler((math.radians(pitch*(u-.5)),math.radians(yawc*(u-.5)),math.radians(bank+3*math.sin(math.pi*u) if i in [5,9,10,11] else bank)),'XYZ').to_quaternion()
 cam.data.lens=l0+(l1-l0)*u
 key(cam,f,('location','rotation_quaternion'));cam.data.keyframe_insert('lens',frame=f)
 if True:
  up()
  receipt[f]={'shot':f'B{i:02d}','camera_location':list(cam.location),'lens':cam.data.lens,'hero_uv':uv(cam,worldpoint(rig.pose.bones['頭'])),'shield_uv':uv(cam,cen),'titan_uv':uv(cam,head),'tip_to_support_m':(sword.location-support).length,'exact_contact':w==1,'grip_error_L_m':eL,'grip_error_R_m':eR,'hero_root':list(h),'shield_back':list(cen),'sword_tip':list(tip)}
 if f%30==0:print('BAKE',f,flush=True)
# Force sampled frame keys linear; exact camera markers do not interpolate across cuts.
s.frame_set(1020);s.camera=C[3]
s.use_nodes=True
n=s.node_tree.nodes;n.clear();L=s.node_tree.links.new
rl=n.new('CompositorNodeRLayers');gl=n.new('CompositorNodeGlare');gl.glare_type='FOG_GLOW';gl.quality='MEDIUM';gl.inputs['Threshold'].default_value=1.5
co=n.new('CompositorNodeComposite');L(rl.outputs['Image'],gl.inputs['Image']);L(gl.outputs['Image'],co.inputs['Image'])
bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-blocking.blend'))
(O/'blocking_receipt.json').write_text(json.dumps({'timeline':[990,1383],'cuts':cuts,'proxy':'TITAN_REPLACE_*','hero':'official Dracaene','shield':'official prop','front_support_local':list(front),'spp':8,'witnesses':receipt},indent=2))
print('BUILD_OK',len(receipt),flush=True)
