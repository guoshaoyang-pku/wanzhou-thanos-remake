import bpy, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
s.frame_set(1461); cam=s.camera
d=Vector((-0.4300678074359894,0.85121089220047,0.30080166459083557))
p=world_to_camera_view(s,cam,cam.matrix_world.translation+d*1000); print('CHECK1461',p)
calib={0:1408,1:1441,2:1452,3:1455,4:1461,5:1492,6:1522,7:1535,8:1556,9:1570,10:1577,11:1589,12:1606,13:1631,14:1712,15:1807,16:1838,17:1842,18:1863}
want={0:(0.7,1.5),1:(0.30,0.22),2:(0.45,0.0),3:(0.35,0.12),4:(0.5,1.6),5:(0.08,0.86),6:(0.25,0.65),7:(0.0,0.6),8:(0.5,1.6),9:(0.5,1.6),10:(0.55,0.95),
      11:(0.5,1.6),12:(0.12,0.75),13:(0.35,0.3),14:(0.5,1.6),15:(0.5,1.6),16:(0.5,1.6),17:(0.5,1.6),18:(0.5,1.6)}
out={}
for i,f in calib.items():
    s.frame_set(f); cam=s.camera; m=cam.matrix_world
    tr,br,bl,tl=[m.to_3x3()@v for v in cam.data.view_frame(scene=s)]
    x,y=want[i]; v=(bl+(br-bl)*x+(tl-bl)*y).normalized()
    out[i]=[round(c,4) for c in v]
print('DIRS',json.dumps(out))
