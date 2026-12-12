import bpy,json,math
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
ov={x.override_library.reference.name:x for x in s.objects if x.override_library};a=ov['TITAN_RIG'];face=ov['TITAN.face'];sw=ov['TITAN_SWORD_GRIP'];hp=O['SB_ELDREDA_PROP'];hw=O['武器_mesh'];hm=O['艾尔妲_mesh'];ha=O['艾尔妲_arm'];b=json.loads((W.parent/'round2/witness/geometry.json').read_text())
def uv(p):
 v=world_to_camera_view(s,s.camera,p);return [v.x,1-v.y,v.z]
def verts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@p.co for p in e.data.vertices]
def geom(o,mat=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.data;m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles if mat is None or m.polygons[x.polygon_index].material_index==mat];return v,t,BVHTree.FromPolygons(v,t,all_triangles=True)
rows=[]
for f in list(range(487,521))+list(range(701,730)):
 s.frame_set(f);bpy.context.view_layer.update();r={'f':f,'camera':s.camera.name}
 if f<=520:
  v,t,wt=geom(hw,0);q=uv(v[b['tip_index']]);p=uv(v[2267])
  r['spear_angle_deg']=math.degrees(math.atan2((p[1]-q[1])*540,(q[0]-p[0])*960));r['head_uv']=uv(ha.matrix_world@ha.pose.bones['頭'].head)
  if f>=505:
   _,_,bt=geom(hm);sock=hp.matrix_world@V(b['weapon_socket_local']['R']);inv=hp.matrix_world.inverted();p=wt.overlap(bt);out=[]
   for i,j in p:
    c=sum((v[k] for k in t[i]),V())/3
    if (c-sock).length>.10:out.append(i)
   r['blade_self_pairs']=sum(all((inv@v[k]).z<.98 for k in t[i]) for i in out);r['shaft_self_pairs_outside_grip']=len(out)
 else:
  vs=verts(face);q=[uv(v) for v in vs];q=[v for v in q if v[2]>.03]
  r['face_center_uv']=uv(sum(vs,V())/len(vs))
  if q:r['face_box']=[min(v[0] for v in q),min(v[1] for v in q),max(v[0] for v in q),max(v[1] for v in q)]
  def bn(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
  r['eye_center_uv']=uv(a.matrix_world@((bn('L_eye').head+bn('R_eye').head)*.5));r['jaw_open']=a['JawOpen'];r['two_hand']=a['TwoHandGrip'];r['wrist_L']=list(a.matrix_world@bn('hand_l').head);r['wrist_R']=list(a.matrix_world@bn('hand_r').head)
  r['blade_screen_angle']=math.degrees(math.atan2((uv(sw.matrix_world@V((0,-1.8,0)))[1]-uv(sw.matrix_world@V((0,1.8,0)))[1])*540,(uv(sw.matrix_world@V((0,1.8,0)))[0]-uv(sw.matrix_world@V((0,-1.8,0)))[0])*960))
 rows.append(r)
(W/'witness/shots_readback.json').write_text(json.dumps(rows,indent=2))
for r in rows:
 if r['f'] in [487,489,492,496,497,505,508,512,514,520,702,704,706,707,713,720,729]:print(r,flush=True)

