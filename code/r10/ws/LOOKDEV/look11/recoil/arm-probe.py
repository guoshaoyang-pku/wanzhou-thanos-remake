import bpy,json
s=bpy.context.scene;a=s.objects['TITAN_RIG'];s.frame_set(2205)
for short in ['upperarm_l','lowerarm_l','hand_l','index_01_l','middle_01_l','thumb_01_l','clavicle_l','spine_04','pelvis']:
 b=next(b for b in a.pose.bones if b.name==short or b.name.startswith(short+'_'));print('ARM',short,tuple(round(float(i),3) for i in a.matrix_world@b.head),[(c.name,c.type,c.influence) for c in b.constraints])
