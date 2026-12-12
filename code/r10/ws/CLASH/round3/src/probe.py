import bpy, json
from mathutils import Vector
s=bpy.context.scene
print('COLLS',[(c.name,len(c.objects),len(c.all_objects)) for c in bpy.data.collections])
for o in s.objects:
 if o.name.startswith('TITAN'):
  print('OBJ',o.name,o.type,'parent',o.parent.name if o.parent else None,'dim',tuple(o.dimensions),'loc',tuple(o.location),'rot',tuple(o.rotation_euler),'sc',tuple(o.scale),'hidden',o.hide_render,'cons',[(c.name,c.type,c.target.name if getattr(c,'target',None) else None,c.subtarget if hasattr(c,'subtarget') else None,c.influence) for c in o.constraints])
r=bpy.data.objects['TITAN_RIG'];print('ROOT',list(bpy.data.objects['TITAN_ROOT'].keys()), 'RIG',list(r.keys()))
for b in r.pose.bones:
 if not any(k in b.name.lower() for k in ['thumb','index','middle','ring','pinky','finger','little']):
  print('BONE',b.name,b.parent.name if b.parent else None,'head',tuple(round(x,4) for x in b.bone.head_local),'tail',tuple(round(x,4) for x in b.bone.tail_local),'constraints',[(c.name,c.type,c.influence,getattr(c,'subtarget','')) for c in b.constraints],'rotation',b.rotation_mode,tuple(round(x,3) for x in b.rotation_quaternion))
print('DRIVERS',[(o.name,[(x.data_path,x.driver.expression) for x in o.animation_data.drivers]) for o in s.objects if o.animation_data and o.animation_data.drivers])
