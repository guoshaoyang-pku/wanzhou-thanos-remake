import bpy
from mathutils import Vector as V
S=bpy.context.scene;O=bpy.data.objects
ta=O['TITAN_RIG'];T=O['TITAN_ROOT']
def b(n):return ta.matrix_world@next(p for p in ta.pose.bones if p.name.startswith(n)).head
for f in [1932,2022,2244,2340,2440,2470]:
  S.frame_set(f)
  e=(b('R_eye_89')+b('L_eye_92'))/2;h=b('head_96');fw=e-h;fw.z=0
  print(f,'Tloc',[round(x,2) for x in T.location],'yaw',[round(x,3) for x in T.rotation_quaternion.to_euler()],'fwd',[round(x,2) for x in fw.normalized()],'cam',[round(x,2) for x in S.camera.matrix_world.translation],'head',[round(x,2) for x in h],'feet',[round(x,2) for x in b('foot_l')],'sword',[round(x,2) for x in O['TITAN_SWORD_GRIP'].matrix_world.translation])
  for n,a in [('D','德蕾琪娜_arm'),('L','林德薇恩_arm')]:
    ar=O[a];
    if ar.parent.hide_render:continue
    p=lambda x:ar.matrix_world@ar.pose.bones[x].head
    e=(p('左目')+p('右目'))/2;fw=e-p('頭');fw.z=0
    print('  ',n,'root',[round(x,2) for x in ar.parent.location],'fwd',[round(x,2) for x in fw.normalized()],'head',[round(x,2) for x in p('頭')])
