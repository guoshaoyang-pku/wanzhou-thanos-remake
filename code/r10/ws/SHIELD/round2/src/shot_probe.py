import bpy,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;r=bpy.data.objects['德蕾琪娜_arm'];H=bpy.data.objects['SB_DRACAENE'];S=bpy.data.objects['SB_DRACAENE_PROP'];T=bpy.data.objects['TITAN_REPLACE_head'];torso=bpy.data.objects['TITAN_REPLACE_torso']
for f in [994,1006,1014,1052,1095,1108,1135,1160,1175,1203,1222,1249,1276,1313,1360]:
 s.frame_set(f);bpy.context.view_layer.update();c=s.camera
 head=r.matrix_world@r.pose.bones['頭'].head;sc=S.matrix_world@Vector((0,0,-.6287))
 a=[('head',head),('shield',sc),('T head',T.location),('T body',torso.location)]
 print(f,c.name,'cam',tuple(round(x,2) for x in c.location),'lens',round(c.data.lens,1),'root',tuple(round(x,2) for x in H.location))
 for n,p in a:
  uv=world_to_camera_view(s,c,p);print(n,tuple(round(x,2) for x in p),'uv',(round(uv.x,2),round(1-uv.y,2),round(uv.z,2)))
