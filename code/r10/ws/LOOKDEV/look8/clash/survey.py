import bpy
from mathutils import Vector as V
def probe():
 s=bpy.context.scene; s.frame_set(2744)
 B=bpy.data.objects
 def r(x):return tuple(round(k,4) for k in x)
 for a in (B['TITAN_RIG'], B['林德薇恩_arm']):
  for b in a.pose.bones:
   if b.name in ('右手首','右腕','右ひじ','右親指０','右親指１','右人指１','右中指１','右小指１','頭') or b.name.startswith(('index_01_r','pinky_01_r','middle_01_r','thumb_01_r','hand_r_','lowerarm_r_','upperarm_r_', 'index_01_l','hand_l_', 'CTRL_Hand')):
    print('DATA B',b.name,b.rotation_mode,r(a.matrix_world@b.head),r((a.matrix_world@b.matrix).to_quaternion()),r(b.rotation_quaternion))
 o=B['TITAN_SWORD_GRIP']
 print('DATA ts',r(o.matrix_world.inverted() @ (B['TITAN_RIG'].matrix_world @ next(b for b in B['TITAN_RIG'].pose.bones if b.name.startswith('hand_r_')).head)),o.constraints[0].subtarget, o.rotation_mode)
 for ob in [B['TITAN_RIG'],B['林德薇恩_arm'], B['SEG5/L wrist socket'], B['SB_LINDVERNE'], B['S4 2685 diagonal lunge'], B['SEG5 spinning ring / sword-local']]:
  ad=ob.animation_data
  if ad and ad.action:
   bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
   for f in bag.fcurves:
    if f.array_index==0 and (f.data_path=='rotation_quaternion' or any(t in f.data_path for t in ['右手首','右ひじ','hand_r_61','upperarm_r_67'])):print('DATA FC',ob.name,f.data_path,[pt.co.x for pt in f.keyframe_points if 2685<=pt.co.x<=2798][:12])
 for n in ['TITAN.shell.Chest','TITAN.shell.Abdomen','TITAN.shell.L','TITAN.body','TITAN.face','TITAN.cuff.L']:
  o=B[n].evaluated_get(bpy.context.evaluated_depsgraph_get());pts=[o.matrix_world@v.co for v in o.data.vertices];print('DATA SHAPE',n,r([min(p[i] for p in pts) for i in range(3)]),r([max(p[i] for p in pts) for i in range(3)]))
  if n=='TITAN.shell.Chest':
   for z in (1.7,1.85,2.,2.15,2.3):
    print('DATA X',z,[round(min([p.x for p in pts if abs(p.y-y)<.12 and abs(p.z-z)<.12] or [0]),2) for y in (-.1,.1,.3,.5,.7,.9,1.1)])
