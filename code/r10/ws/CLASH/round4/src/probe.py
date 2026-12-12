import bpy,json
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;O=bpy.data.objects
a=next(o for o in s.objects if o.override_library and o.override_library.reference.name=='TITAN_RIG');r=next(o for o in s.objects if o.override_library and o.override_library.reference.name=='TITAN_ROOT');w=next(o for o in s.objects if o.override_library and o.override_library.reference.name=='TITAN_SWORD_GRIP')
def b(n):return next(p for p in a.pose.bones if p.name==n or p.name.startswith(n+'_'))
for f in [487,492,497,505,513,520,666,671,679,680,701,702,706,707,712,720,729]:
 s.frame_set(f);bpy.context.view_layer.update()
 ca=s.camera
 def uv(x):
  z=world_to_camera_view(s,ca,x);return [round(z.x,3),round(1-z.y,3),round(z.z,3)]
 h=O['SB_ELDREDA'];hmesh=O['艾尔妲_mesh'];hd=O['CLASH/primary_right_grip_driver'];p=O['SB_ELDREDA_PROP'];arm=O['艾尔妲_arm']
 print('FRAME',f,ca.name,'CAM',tuple(round(t,3) for t in ca.location),'LENS',ca.data.lens,'ROT',list(ca.rotation_quaternion),'HERO',tuple(h.location),'GRIP',tuple(hd.location),'TITAN',tuple(r.location),'SWORD',tuple(w.matrix_world.translation),'head',uv(a.matrix_world@b('head').head),'chest',uv(a.matrix_world@b('spine_05').head))
 if f==702:
  for n in ['pelvis','spine_01','spine_05','head','clavicle_r','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l','CTRL_Grip_L','CTRL_Armor.R','CTRL_Armor.L']:
   pb=b(n);print('TITAN_BONE',n,pb.name,tuple(pb.head),tuple(a.matrix_world@pb.head),tuple(pb.rotation_quaternion))
print('MARKERS',[(x.name,x.frame,x.camera.name if x.camera else None) for x in s.timeline_markers])
for n in s.node_tree.nodes:
 print('NODE',n.name,n.type,[(x.name,x.default_value if hasattr(x,'default_value') and isinstance(x.default_value,(int,float)) else str(x.default_value)[:100] if hasattr(x,'default_value') else '') for x in n.inputs])
print('NODE_ACTION',s.node_tree.animation_data.action.name if s.node_tree.animation_data and s.node_tree.animation_data.action else None)
