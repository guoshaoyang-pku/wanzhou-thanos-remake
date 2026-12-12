import bpy,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;S=bpy.data.objects['SB_DRACAENE_PROP'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
s.frame_set(1095);bpy.context.view_layer.update();c=s.camera
cen=S.matrix_world@Vector((0,0,-.6287));n=S.rotation_quaternion@Vector((0,-1,0));n.z=0;n.normalize();t=Vector((n.y,-n.x,0))
# More distant side-front elevated cameras, keep actual blade out of clip plane.
for i,(dist,lat,height,lens,shift) in enumerate([(3.0,-1.2,3.45,63,.15),(3.3,1.4,3.30,68,.15),(2.8,1.8,3.15,62,.14),(3.2,-.4,3.65,66,.12),(4.0,.8,3.4,78,.20),(2.5,-2.6,3.2,65,.1)]):
 pos=cen+n*dist+t*lat;pos.z=height
 q=(cen-pos).to_track_quat('-Z','Y')
 # shift composition left so shield occupies right half.
 look=cen-q@Vector((shift*(cen-pos).length*36/lens,0,0))
 c.location=pos;c.rotation_quaternion=(look-pos).to_track_quat('-Z','Y');c.data.lens=lens
 c.keyframe_insert('location',frame=1095);c.keyframe_insert('rotation_quaternion',frame=1095);c.data.keyframe_insert('lens',frame=1095)
 s.frame_set(1095);bpy.context.view_layer.update()
 s.render.filepath=str(O/'samples'/f'b4try{i}.png');bpy.ops.render.render(write_still=True)
 print('B4CAM',i,list(pos),list(look),lens,flush=True)
