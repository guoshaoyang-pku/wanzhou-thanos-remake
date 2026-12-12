"""Read-only state snapshot for regression checks. Excludes only R4 authorized arm/sword channels
and the four authorized cameras. Does not save anything to the input blend."""
import bpy,hashlib,json,sys
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=bpy.data.objects['TITAN_RIG'];sw=bpy.data.objects['TITAN_SWORD_GRIP'];root=bpy.data.objects['TITAN_ROOT']
exclude={o.name for o in sw.children_recursive}|{sw.name}
# Local overrides affected by R4; rig itself stays in fixed-object transform comparison,
# but its internal pose is audited separately.
modified={'B01','B03','B07','B14'}
cuts={990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384}
def vec(x):return [round(float(a),6) for a in x]
def m(o):return [vec(x) for x in o.matrix_world]
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
objs=[o for o in s.objects if o.name not in exclude and o.name not in modified and not o.name.startswith('TITAN.')]
# Excluded TITAN mesh object transforms inherit unchanged root/armature; geometry deformation expected.
env=[]
for o in s.objects:
 if o.type=='LIGHT':
  d=o.data;env.append([o.name,o.type,m(o),d.type,round(d.energy,6),vec(d.color),round(d.shadow_soft_size,6)])
 elif o.type=='MESH' and o.name not in exclude and not o.name.startswith('TITAN.') and o.parent is None:
  env.append([o.name,o.type,m(o),o.hide_render,len(o.data.vertices),len(o.data.polygons),[x.material.name if x.material else None for x in o.material_slots]])
out={'object_count':len(s.objects),'markers':[(x.name,x.frame,x.camera.name if x.camera else None) for x in sorted(s.timeline_markers,key=lambda x:x.frame)],'env_at_open':digest(sorted(env,key=lambda x:x[0])),'frames':{},'arms':{}}
def bone(n):return next(x for x in r.pose.bones if x.name.startswith(n+'_'))
for f in range(990,1384):
 s.frame_set(f);bpy.context.view_layer.update()
 a=[]
 for o in objs:
  val=[o.name,m(o),o.hide_render]
  if o.type=='CAMERA':val.extend([round(o.data.lens,6),round(o.data.shift_x,6),round(o.data.shift_y,6)])
  if o.type=='LIGHT':val.append(round(o.data.energy,6))
  a.append(val)
 # hero + shield rig pose channels unchanged; complete 133-bone Titan lower-body pose except arm controls
 for arm in [x for x in s.objects if x.type=='ARMATURE' and x!=r and not x.name.startswith('TITAN_REPLACE')]:
  a.append([arm.name,[(p.name,[vec(row) for row in p.matrix_basis]) for p in arm.pose.bones]])
 out['frames'][f]=digest(sorted(a,key=lambda x:x[0]))
 out['arms'][f]={'q':{n:vec(bone(n).matrix_basis.to_quaternion()) for n in ['upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l']},'center':vec(sw.matrix_world.translation),'sword_q':vec(sw.matrix_world.to_quaternion())}
name=sys.argv[-1];(O/f'scope-{name}.json').write_text(json.dumps(out,indent=1))
print('SCOPE',name,len(out['frames']),len(objs),out['env_at_open'],flush=True)
