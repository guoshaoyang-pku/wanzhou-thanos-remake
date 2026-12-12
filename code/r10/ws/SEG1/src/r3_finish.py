import bpy,math,json
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
W=Path(__file__).resolve().parents[1]
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6'
s=bpy.context.scene;O=bpy.data.objects
def U():bpy.context.view_layer.update()
def at(f):s.frame_set(f);U()
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def shift(c,p,dx,dy):
 q=c.rotation_euler.to_quaternion();z=max(.4,(p-c.location).dot(q@V((0,0,-1))))
 k=z*36/c.data.lens;c.location+=q@V((-dx*k,dy*k*9/16,0));U()
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
root=over['TITAN_ROOT']
for f in range(363,405):
 at(f);c=s.camera;w=smooth((f-363)/13)*smooth((405-f)/29)
 c.data.lens*=1-.12*w;shift(c,root.matrix_world.translation+V((0,0,1.6)),.04*w,0)
 c.keyframe_insert('location',frame=f);c.data.keyframe_insert('lens',frame=f)
for f in range(479,487):
 at(f);c=s.camera;shift(c,O['SB_LINDVERNE'].matrix_world.translation+V((0,0,1)),.035*smooth((f-479)/7),0)
 c.keyframe_insert('location',frame=f)
# Eldreda enters the foreground in the following CLASH shot, not in the
# close dialogue composition. Keep the full rig and weapon, suppress the
# extraneous foreground during this shot; do not use visibility for BVH tests.
er=O['SB_ELDREDA'];prop=O['SB_ELDREDA_PROP'];pm=O['武器_mesh']
arm=next(o for o in er.children_recursive if o.type=='ARMATURE')
body=max([o for o in er.children_recursive if o.type=='MESH' and o.data.shape_keys],key=lambda o:len(o.data.vertices))
axes=json.loads((P/'assets/sunbringer/eldreda/axes.json').read_text())['axes']
def geom(o,mat=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles()
 vs=[e.matrix_world@p.co for p in m.vertices]
 ts=[tuple(t.vertices) for t in m.loop_triangles if mat is None or m.polygons[t.polygon_index].material_index==mat]
 return vs,ts,BVHTree.FromPolygons(vs,ts,all_triangles=True)
def palm():
 h=arm.pose.bones[axes['hand.R']['bone']]
 return arm.matrix_world@(h.head+(h.tail-h.head)*.39)
def measure(bt,bv,bs):
 v,t,tree=geom(pm,0);p=palm();hits=tree.overlap(bt)
 # Only separate the actual near-palm contact; report all raw intersections.
 ds=[max((sum((v[k] for k in t[i]),V())/3-p).length,(sum((bv[k] for k in bs[j]),V())/3-p).length) for i,j in hits]
 return len(hits),sum(x>.12 for x in ds),max(ds,default=0)
at(405);bv,bs,bt=geom(body);grip=V((.824,0,1.3682));sc=prop.scale.x
orig=prop.rotation_quaternion.copy();p=palm()
results=[]
for i in range(13):
 z=-.9+i*.15
 for j in range(24):
  ang=j*math.tau/24;rad=math.sqrt(max(0,1-z*z));d=V((rad*math.cos(ang),rad*math.sin(ang),z))
  q=d.to_track_quat('Z','Y');prop.rotation_quaternion=q;prop.location=p-q@(grip*sc);U()
  raw,far,md=measure(bt,bv,bs);err=(prop.matrix_world@grip-p).length
  if err<.0001:results.append((far,raw,(orig.rotation_difference(q).angle),md,list(q),list(d),err))
 if results and min(x[0] for x in results)==0 and min(x[1] for x in results)==0:break
best=min(results,key=lambda x:(x[0],x[1],x[2]))
from mathutils import Quaternion
q=Quaternion(best[4]);prop.rotation_quaternion=q;prop.location=p-q@(grip*sc);U()
print('PROP_FIX',best,flush=True)
for o in [body,pm]+[x for x in er.children_recursive+prop.children_recursive if x.type=='MESH' and x not in [body,pm]]:
 o.hide_render=True
 for f in [332,405,486]:o.keyframe_insert('hide_render',frame=f)
 if o.animation_data and o.animation_data.action:
  for fc in o.animation_data.action.fcurves:
   if fc.data_path=='hide_render':
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
for c in [O['S1B low tracking'],O['S1C tilt / orbit / whip']]:
 for x in [c,c.data]:
  if x.animation_data and x.animation_data.action:
   for fc in x.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
(W/'witness/r3_prop_search.json').write_text(json.dumps({'n':len(results),'best':best,'fields':['far_pairs','raw_pairs','angle_delta','max_distance','quat','direction','grip_error_m'],'near_palm_radius_m':.12},indent=2))
at(332);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'SEG1-R10-r3.blend'))
