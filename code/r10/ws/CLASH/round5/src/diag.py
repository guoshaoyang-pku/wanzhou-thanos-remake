import bpy,sys,json
s=bpy.context.scene;O=bpy.data.objects
out=sys.argv[sys.argv.index('--')+1]
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
objs={'hero':O['SB_ELDREDA'],'ha':O['艾尔妲_arm'],'hp':O['SB_ELDREDA_PROP'],'drv':O['CLASH/primary_right_grip_driver'],'tr':over['TITAN_ROOT'],'ta':over['TITAN_RIG'],'sw':over['TITAN_SWORD_GRIP']}
r={}
for f in (500,570,587,702,710,729):
 s.frame_set(f);d={'cam':s.camera.name,'camm':[round(x,5) for row in s.camera.matrix_world for x in row]}
 for k,o in objs.items():
  d[k]=[round(x,5) for row in o.matrix_world for x in row]
  if o.type=='ARMATURE':
   for b in o.pose.bones:d[k+':'+b.name]=[round(x,5) for row in b.matrix for x in row]
 for o in s.objects:
  if o.type=='LIGHT':d['L:'+o.name]=[round(x,4) for x in o.location]+[round(o.data.energy,3)]
 r[f]=d
json.dump(r,open(out,'w'))
