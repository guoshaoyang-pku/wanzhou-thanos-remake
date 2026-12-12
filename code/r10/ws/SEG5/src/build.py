"""SEG5 R1 blocking. Source-index frame clock; reuse exact live TITAN override."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from bpy_extras.object_utils import world_to_camera_view as uv
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1]; P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6'; s=bpy.context.scene
B=bpy.data.objects;Z=V((0,0,1)); R=math.radians
def U():bpy.context.view_layer.update()
def key(o,f,*ps):
 for p in ps:o.keyframe_insert(data_path=p,frame=f)
def move(o,loc,rot,f):
 o.location=loc;o.rotation_mode='QUATERNION';o.rotation_quaternion=rot;key(o,f,'location','rotation_quaternion')
def mat(name,c,metal=0,emit=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True;n=m.node_tree.nodes.get('Principled BSDF');n.inputs['Base Color'].default_value=(*c,1);n.inputs['Metallic'].default_value=metal;n.inputs['Roughness'].default_value=.65
 if emit:n.inputs['Emission Color'].default_value=(*c,1);n.inputs['Emission Strength'].default_value=emit
 return m
def cube(n,loc,scale,m,bevel=.03):
 bpy.ops.mesh.primitive_cube_add(size=2,location=loc);o=bpy.context.object;o.name=n;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
 if bevel:
  mo=o.modifiers.new('soft edges','BEVEL');mo.width=bevel;mo.segments=3;o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def append_collection(path,name):
 with bpy.data.libraries.load(str(path),link=False) as (a,b):
  assert name in a.collections,(name,a.collections);b.collections=[name]
 c=b.collections[0];s.collection.children.link(c);return c
# Freeze the existing approved native block pose, retaining actual override objects.
s.frame_set(1052);U()
tr=B['TITAN_ROOT'];ta=B['TITAN_RIG'];ts=B['TITAN_SWORD_GRIP'];tc=tr.rotation_quaternion.copy();tloc=tr.location.copy()
pose={p.name:p.matrix_basis.copy() for p in ta.pose.bones};sb=ts.matrix_basis.copy()
for o in [tr,ta,ts]:
 o.animation_data_clear()
for p in ta.pose.bones:p.matrix_basis=pose[p.name]
ts.matrix_basis=sb;U()
# Remove scene-only debris, old proxy/cameras/FX and old small rig; don't touch library.
keep=set([tr,ta,ts]+list(tr.children_recursive)+list(ts.children_recursive))
keep.update(o for o in s.objects if o.name in ['ground','warm backlight','hero key','rim'])
for c in list(s.collection.children):
 if c.name.startswith('SUNBRINGER_'):
  for o in list(c.all_objects):
   if not o.library and not o.override_library:bpy.data.objects.remove(o,do_unlink=True)
  s.collection.children.unlink(c)
for o in list(s.objects):
 if o not in keep and not o.library and not o.override_library:bpy.data.objects.remove(o,do_unlink=True)
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
for o in keep:
 if o.type=='MESH' and (o.name=='TITAN.helmet' or 'gauntlet' in o.name.lower()):o.hide_render=True
# All official hero assets appended as local rigs, each fully posed.
actors={}
for name,k in [('lindverne','L'),('dracaene','D'),('eldreda','E')]:
 ax=json.loads((P/'assets/sunbringer'/name/'axes.json').read_text())
 c=append_collection(P/'assets/sunbringer'/name/'rig.blend','SUNBRINGER_'+name.upper())
 root=next(o for o in c.all_objects if o.name.startswith('SB_'+name.upper()) and o.type=='EMPTY')
 arm=next(o for o in c.all_objects if o.type=='ARMATURE')
 mesh=next(o for o in c.all_objects if o.type=='MESH' and o.data.shape_keys)
 pb={k:arm.pose.bones[v['bone']] for k,v in ax['axes'].items()}
 actors[k]=(root,arm,mesh,pb,c)
 for o in (root,arm):o.animation_data_clear()
 mesh.data.shape_keys.animation_data_clear()
def wpos(k,b):
 root,a,m,p,c=actors[k];return a.matrix_world@p[b].head
def aim(k,b,d):
 root,a,m,p,c=actors[k];p=p[b]
 d=(a.matrix_world.to_3x3().inverted()@V(d)).normalized();old=(p.tail-p.head).normalized();mm=(old.rotation_difference(d).to_matrix()@p.matrix.to_3x3()).to_4x4();mm.translation=p.head;p.matrix=mm;U()
def local_rot(k,b,axis,deg):
 root,a,m,p,c=actors[k];p=p[b];p.rotation_mode='QUATERNION';p.rotation_quaternion=Q(p.bone.matrix_local.to_quaternion().inverted()@a.matrix_world.to_quaternion().inverted()@root.matrix_world.to_quaternion()@V(axis),R(deg));U()
def qz(deg):return Q(Z,R(deg))
def set_root(k,loc,yaw,lean=0):
 root=actors[k][0];root.location=loc;root.rotation_mode='QUATERNION';root.rotation_quaternion=Q((0,1,0),R(lean))@qz(yaw);U()
def arm_pose(k,side,upper,fore):
 aim(k,'upper_arm.'+side,upper);aim(k,'forearm.'+side,fore)
def reset_hero(k):
 root,a,m,p,c=actors[k]
 for pb in p.values():pb.matrix_basis=M.Identity(4)
 U()
def pose_hero(k,mode):
 root,a,m,p,c=actors[k];reset_hero(k)
 q=root.rotation_quaternion;fw=q@V((0,-1,0));right=q@V((1,0,0));down=V((0,0,-1))
 if mode=='fight':
  arm_pose(k,'R',fw*.73+down*.46-right*.22,fw*.95+Z*.22)
  arm_pose(k,'L',-fw*.40+down*.85+right*.25,fw*.2+down*.7+right*.2)
  local_rot(k,'spine',(1,0,0),8);local_rot(k,'head',(1,0,0),-7)
 else:
  arm_pose(k,'R',down+fw*.13-right*.12,down*.95+fw*.26)
  arm_pose(k,'L',down+fw*.12+right*.12,down*.90+fw*.34)
 # native FK leg shapes, existing feet IK stays at rest
 return
def keyhero(k,f):
 root,a,m,p,c=actors[k];key(root,f,'location','rotation_quaternion')
 for pb in p.values():
  if pb.rotation_mode!='QUATERNION':pb.rotation_mode='QUATERNION'
  key(pb,f,'location','rotation_quaternion','scale')
# Weapon root via Copy Transforms to a bone-parented wrist driver. Native -X blade.
pc=append_collection(P/'assets/sunbringer/lindverne/prop.blend','SUNBRINGER_LINDVERNE_PROP')
pr=next(o for o in pc.all_objects if o.type=='EMPTY' and o.name.startswith('SB_LINDVERNE_PROP'))
pm=next(o for o in pc.all_objects if o.type=='MESH')
pr.animation_data_clear()
root,la,lm,lp,_=actors['L'];wrist=lp['hand.R']
driver=B.new('SEG5/L wrist socket',None);s.collection.objects.link(driver);driver.parent=la;driver.parent_type='BONE';driver.parent_bone=wrist.name
co=pr.constraints.new('COPY_TRANSFORMS');co.name='SEG5 official sword / rigid wrist socket';co.target=driver
pr.location=(0,0,0);pr.rotation_mode='QUATERNION';pr.rotation_quaternion=Q();pr.scale=(1,1,1)
# Effect geometry, not replacement weapon: four stylised petals and a rotating energy rim
# attached to the actual sword tip; no source image textures.
dark=mat('SEG5 energy dark petal',(.025,.012,.035),.5)
pink=mat('SEG5 energy pink vein',(.95,.04,.25),.2,2.4)
blue=mat('SEG5 ring blue-white',(.40,.65,1),.1,4)
white=mat('SEG5 ring white',(.85,.94,1),0,5)
fx=B.new('SEG5 spinning ring / sword-local',None);s.collection.objects.link(fx)
fx.parent=pr;fx.location=(-1.22,0,0);fx.rotation_mode='QUATERNION'
def torus(name,rad,thick,m):
 bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=8,major_radius=rad,minor_radius=thick);o=bpy.context.object;o.name=name;o.parent=fx;o.location=(0,0,0);o.rotation_euler=(0,math.pi/2,0);o.data.materials.append(m);return o
torus('SEG5 energy rim',.56,.033,blue);torus('SEG5 energy rim inner',.50,.018,white)
for j in range(4):
 ang=j*math.pi/2
 for tag,rr,sc,material in [('petal',.24,(.045,.18,.32),dark),('vein',.27,(.05,.033,.18),pink)]:
  bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8)
  o=bpy.context.object;o.name='SEG5 '+tag+str(j);o.parent=fx;o.location=(.017 if tag=='vein' else 0,-rr*math.sin(ang),rr*math.cos(ang));o.rotation_euler.x=ang;o.scale=sc;o.data.materials.append(material)
# Father teaser only: legs and open black slippers; no face/body asset beyond range.
cloth=mat('SEG5 teaser dark fabric',(.037,.037,.041));skin=mat('SEG5 teaser sock/skin',(.28,.25,.25));sole=mat('SEG5 teaser slipper sole',(.022,.019,.018));strap=mat('SEG5 teaser strap',(.035,.032,.03))
feet=[]
for j in range(2):
 e=B.new('SEG5 teaser foot '+str(j),None);s.collection.objects.link(e);feet.append(e)
 for n,loc,scale,m in [('sole',(0,-.12,.045),(.18,.33,.045),sole),('foot',(0,-.07,.16),(.155,.28,.10),skin),('strap',(0,-.24,.245),(.185,.09,.035),strap),('ankle',(0,.07,.27),(.13,.14,.16),skin),('trouser',(0,.09,.65),(.195,.22,.40),cloth),('cuff',(0,.08,.39),(.215,.23,.08),cloth)]:
  o=cube('SEG5 '+n+str(j),loc,scale,m,.035);o.parent=e
# Neutral simple stage and soft backlight.
s.world=bpy.data.worlds.new('SEG5 neutral sky');s.world.use_nodes=True;s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.20,.23,.28,1);s.world.node_tree.nodes.get('Background').inputs[1].default_value=.6
for name,power in [('warm backlight',4.0),('hero key',450),('rim',180)]:
 o=B.get(name)
 if o:
  o.data.color=(1,.93,.84) if name=='warm backlight' else (.91,.95,1)
  if o.data.type=='SUN':o.data.energy=2.0
  else:o.data.energy=power if power>10 else 700
s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8;s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.fps=30;s.render.fps_base=1;s.frame_start=2492;s.frame_end=2979
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=12
s.view_settings.view_transform='AgX'
cuts=[2492,2536,2605,2685,2799,2888,2919,2980]
# Camera specs = per-shot start/end/special anchors, explicit 4K source clock.
cams=[]
def cam(n,f,lens,loc,look,roll=0):
 d=bpy.data.cameras.new(n);d.lens=lens;d.sensor_width=36;d.clip_start=.015;d.clip_end=200
 c=B.new(n,d);s.collection.objects.link(c);c.rotation_mode='QUATERNION';marker=s.timeline_markers.new(n,frame=f);marker.camera=c;cams.append(c)
 camkey(c,f,lens,loc,look,roll);return c
def camkey(c,f,lens,loc,look,roll=0):
 c.location=loc;c.rotation_quaternion=(V(look)-c.location).to_track_quat('-Z','Y')@Q((0,0,1),R(roll));c.data.lens=lens;key(c,f,'location','rotation_quaternion');key(c.data,f,'lens')
def facecam(n,f,k,lens,dist,center=(.5,.44),dx=.10):
 p=wpos(k,'head')+V((0,0,.11));loc=p+V((dx,-dist,.03));c=cam(n,f,lens,loc,p);c.data.shift_y=(.5-center[1])*.5625;c.data.shift_x=.5-center[0];return c
# Titan key pose and rigid existing sword. Local pose is frozen from a proven
# contact stance. The root, pelvis and feet move in a short stagger.
def titanpose(f,loc,yaw,tilt=0):
 tr.location=loc;tr.rotation_mode='QUATERNION';tr.rotation_quaternion=qz(yaw)
 for p in ta.pose.bones:p.matrix_basis=pose[p.name]
 ts.matrix_basis=sb
 # spine lean, not a root fall
 for prefix,ang in [('spine_02',tilt*.4),('spine_03',tilt*.35),('spine_04',tilt*.25)]:
  p=next((p for p in ta.pose.bones if p.name.startswith(prefix+'_')),None)
  if p:
   p.rotation_mode='QUATERNION';p.rotation_quaternion=p.rotation_quaternion@Q(p.bone.matrix_local.to_quaternion().inverted()@V((1,0,0)),R(ang))
 U();key(tr,f,'location','rotation_quaternion')
 for p in ta.pose.bones:
  if p.name.startswith(('spine_02_','spine_03_','spine_04_')):key(p,f,'rotation_quaternion')
def interp(n,points):
 if n<=points[0][0]:return points[0][1]
 for (a,v),(b,w) in zip(points,points[1:]):
  if n<=b:
   u=(n-a)/(b-a);u=u*u*(3-2*u);return v+(w-v)*u
 return points[-1][1]
def weapon_world(f,ang=0):
 U()
 p=wpos('L','hand.R');target=V((.65,0,1.85))
 # choose a direction from wrist toward actual Titan central blocking area
 d=(target-p).normalized();x=-d;y=Z.cross(x).normalized();z=x.cross(y).normalized();q=M((x,y,z)).transposed().to_quaternion()@Q((1,0,0),R(ang))
 driver.matrix_world=M.Translation(p)@q.to_matrix().to_4x4();driver.rotation_mode='QUATERNION';key(driver,f,'location','rotation_quaternion','scale');U()
 fx.rotation_quaternion=Q((1,0,0),R(ang*1.7));key(fx,f,'rotation_quaternion')
# Clear room: non-participating people remain posed away from camera.
s.frame_set(2492)
for k in actors:
 set_root(k,(0,50,0),0);pose_hero(k,'rest');keyhero(k,2492)
titanpose(2492,(0,50,0),0)
for j,e in enumerate(feet):move(e,(0,50,0),Q(),2492)
# 1: close-up Lindverne, steady focus then abrupt push.
set_root('L',(0,0,0),0);pose_hero('L','rest');keyhero('L',2492)
c=facecam('S1 2492 determined face',2492,'L',62,0.72)
p=wpos('L','head')+V((0,0,.10));camkey(c,2529,62,p+V((.10,-.72,.03)),p);camkey(c,2535,69,p+V((.07,-.48,.02)),p)
for f,head,blink,openv in [(2492,-4,0,.04),(2503,-2,0,.12),(2516,1,0,.24),(2524,-1,0,.09),(2528,1,.2,.08),(2533,-3,0,.02),(2535,-4,0,.0)]:
 s.frame_set(f);set_root('L',(0,0,0),0);pose_hero('L','rest');local_rot('L','head',(1,0,0),head);keyhero('L',f)
 kb=lm.data.shape_keys.key_blocks
 for n,v in [('怒り目',.27),('まばたき',blink),('あ',openv)]:kb[n].value=v;key(kb[n],f,'value')
# 2–4: source continuous action, movement in X, hero forward and near-horizontal during lunge.
for f in sorted(set([2536,2539,2542,2545,2548,2552,2556,2564,2576,2588,2600,2604,2605,2609,2612,2624,2640,2660,2684,2685,2696,2708,2720,2732,2744,2760,2780,2798])):
 s.frame_set(f)
 t=interp(f,[(2536,0),(2544,.12),(2604,.24),(2684,.35),(2725,.53),(2798,.65)])
 h=interp(f,[(2536,-1.55),(2544,-1.0),(2552,-.92),(2604,-.85),(2684,-.70),(2725,-.44),(2798,-.35)])
 lean=interp(f,[(2536,0),(2544,12),(2604,18),(2684,22),(2685,42),(2708,48),(2798,36)])
 lift=interp(f,[(2536,0),(2544,.05),(2604,.12),(2684,.12),(2685,.38),(2708,.54),(2798,.40)])
 set_root('L',(h,0,lift),90,lean);pose_hero('L','fight');keyhero('L',f)
 titanpose(f,(.87+t,0,0),-90,interp(f,[(2536,0),(2544,-3),(2604,-6),(2684,-8),(2708,-14),(2798,-16)]))
 weapon_world(f,interp(f,[(2536,0),(2544,70),(2552,110),(2604,360),(2684,720),(2798,1140)]))
# Combat cameras: over-Titan, whip through sword to shoulder, reverse close, high diagonal.
c=cam('S2 2536 whip sword lock',2536,34,(3.9,-4.6,2.25),(-.12,0,1.55),-5)
for f,l,loc,look,roll in [(2542,45,(2.8,-2.7,2.18),(.0,0,1.75),-6),(2547,50,(.72,-1.12,1.92),(.35,0,1.77),-3),(2549,40,(-.05,-.93,1.85),(.38,0,1.75),10),(2553,42,(-2.1,-2.5,1.72),(.18,0,1.75),0),(2598,45,(-2.0,-2.25,1.77),(.22,0,1.77),-4),(2604,43,(-1.65,-1.9,1.8),(.45,0,1.82),-5)]:camkey(c,f,l,loc,look,roll)
c=cam('S3 2605 reverse lock',2605,42,(-1.50,-1.38,2.07),(.30,0,1.8),-9)
camkey(c,2612,43,(.1,-2.35,2.15),(.35,0,1.70),18);camkey(c,2684,44,(.14,-2.40,2.18),(.42,0,1.72),18)
c=cam('S4 2685 diagonal lunge',2685,36,(.25,-4.0,3.25),(.18,0,1.35),-19)
camkey(c,2724,38,(.25,-3.72,3.15),(.46,0,1.48),-22);camkey(c,2798,38,(.43,-3.60,3.10),(.65,0,1.52),-22)
# 5: silhouette foot teaser. Hide combat from near field, retain posed far actors.
s.frame_set(2799)
set_root('L',(-.4,13,0),90);pose_hero('L','rest');keyhero('L',2799);titanpose(2799,(1.0,13,0),-90,-8)
for j,e in enumerate(feet):
 for f,x,y,z,pitch in [(2798,10+j*.5,0,0,0),(2799,2.6+j*.6,-.2,0,0),(2804,.68+j*.8,-.05,.12,-12),(2816,.18+j*.7,-.02,0,0),(2840,.18+j*.7,-.02,0,0),(2852,.18+j*.36,-.22,.14 if j else 0,-12 if j else 0),(2864,-.18+j*.55,-.02,0,0),(2887,-.18+j*.55,-.02,0,0),(2888,10+j,50,0,0)]:
  move(e,(x,y,z),Q((1,0,0),R(pitch)),f)
c=cam('S5 2799 slippers teaser',2799,39,(0,-1.75,.19),(0,1,.32),0)
camkey(c,2887,39,(0,-1.75,.19),(0,1,.32),0)
# 6–7: reaction close-ups (source f2888 D, f2919 E).
for f,k in [(2888,'D'),(2919,'E')]:
 s.frame_set(f);set_root('L',(0,50,0),0);pose_hero('L','rest');keyhero('L',f);titanpose(f,(0,50,0),0)
 other='E' if k=='D' else 'D';set_root(other,(0,50,0),0);pose_hero(other,'rest');keyhero(other,f)
 set_root(k,(0,0,0),0);pose_hero(k,'rest');keyhero(k,f)
 c=facecam('S6 2888 small reaction' if k=='D' else 'S7 2919 red collar reaction',f,k,58,1.20 if k=='D' else 1.35,dx=.17)
 end=2918 if k=='D' else 2979
 for ff,ang,blink in [(f,7,0),(f+7,2,0),(f+15,-2,.70),(f+18,-1,0),(end,1,0)]:
  s.frame_set(ff);set_root(k,(0,0,0),0);pose_hero(k,'rest');local_rot(k,'head',(1,0,0),ang);keyhero(k,ff)
  kb=actors[k][2].data.shape_keys.key_blocks;kb['まばたき'].value=blink;key(kb['まばたき'],ff,'value')
 p=wpos(k,'head')+V((0,0,.10));camkey(c,end,58,p+V((.16,-(1.20 if k=='D' else 1.35),.03)),p)
# Use hard hold boundaries at shot transitions: actors may move to staging
# positions across hard cuts, never interpolate across an entire shot.
# All manually keyed paths linear within shots; endpoints isolated by constant.
for obj in [*s.objects]:
 if obj.animation_data and obj.animation_data.action and not obj.library:
  try:
   for fc in obj.animation_data.action.fcurves:
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'
  except Exception:pass
# Correct visibility independent of rig placement. Local meshes only.
def vis(objs,ranges):
 for f in [2492,2536,2799,2888,2919]:
  show=any(l<=f<=h for l,h in ranges)
  for o in objs:
   o.hide_render=not show;key(o,f,'hide_render')
for k,range_ in [('L',[(2492,2887)]),('D',[(2888,2918)]),('E',[(2919,2979)])]:
 vis([o for o in actors[k][4].all_objects if o.type=='MESH'],range_)
vis([pm,*fx.children_recursive],[(2536,2798)])
# Explicitly hold the titan away in close-up by root placement and not by editing linked geometry.
for c in cams:
 for fc in c.data.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
s.frame_set(2492);s.camera=cams[0];bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG5-r1.blend'),compress=True)
print('BUILD_PASS',len(cams),flush=True)
