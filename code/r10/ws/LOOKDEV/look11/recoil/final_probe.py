import sys,json,math,bpy
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import recoil
s=bpy.context.scene
recoil.apply(s)
rig=s.objects['TITAN_RIG']; get=lambda name: next(b for b in rig.pose.bones if b.name==name or b.name.startswith(name+'_'))
disc=s.objects['FX4 C08 hit 3 disc']; light=s.objects['FX4 C08 light'];rows=[]
for t in range(4356,4463):
 s.frame_set(t//2,subframe=t%2*.5)
 pt=lambda name:rig.matrix_world@get(name).head
 h,e,w=[pt(b+'_l') for b in ('upperarm','lowerarm','hand')]
 cam=s.objects['SEG4_C08'];fw=cam.matrix_world.to_quaternion()@Vector((0,0,-1))
 rows.append(dict(t=t,elbow=math.degrees((h-e).angle(w-e)),wrist=list(w),left=list(pt('foot_l')),right=list(pt('foot_r')),visible=not disc.hide_render,disc=list(disc.matrix_world.translation+fw*.3),energy=light.data.energy,illuminates=list(light.matrix_world.translation)))
(Path(__file__).parent/'final-pose.json').write_text(json.dumps(rows))
