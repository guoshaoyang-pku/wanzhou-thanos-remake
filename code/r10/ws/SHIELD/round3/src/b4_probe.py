import bpy,math,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;sw=bpy.data.objects['TITAN_SWORD_GRIP'];S=bpy.data.objects['SB_DRACAENE_PROP'];r=bpy.data.objects['TITAN_RIG'];h=bpy.data.objects['德蕾琪娜_arm']
for f in [1089,1092,1095,1098,1100]:
 s.frame_set(f);bpy.context.view_layer.update();c=s.camera
 def uv(v):
  p=world_to_camera_view(s,c,v);return [round(p.x,3),round(1-p.y,3),round(p.z,3)]
 a=sw.matrix_world@Vector((0,-2.004,0));b=sw.matrix_world@Vector((0,2.004,0))
 cen=S.matrix_world@Vector((0,0,-.6287));n=S.rotation_quaternion@Vector((0,-1,0))
 print(f,'cam',list(c.location),'center',uv(cen),'shieldfront',round(n.dot((c.location-cen).normalized()),3),'sword center',uv(sw.matrix_world.translation),'tips',uv(a),uv(b),'axis',list(sw.matrix_world.to_quaternion()@Vector((0,1,0))))
 for o in [bpy.data.objects['Line001_Sable_0'],bpy.data.objects['Line003_Sable_0']]:
  pp=[world_to_camera_view(s,c,o.matrix_world@v.co) for v in o.data.vertices]
  print(o.name,'bbox',[(round(min(p[i] for p in pp),2),round(max(p[i] for p in pp),2)) for i in range(3)])
