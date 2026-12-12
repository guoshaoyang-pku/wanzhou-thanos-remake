import bpy,json
from mathutils import Vector
r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];s=bpy.data.objects['TITAN_SWORD_GRIP'];objs=[s]+list(s.children_recursive)
print('SWORD',s.name,s.parent,s.matrix_world,[(c.name,c.type,c.influence,c.subtarget) for c in s.constraints])
for o in objs:
 print('SWORD_OBJ',o.name,o.type,'parent',o.parent.name if o.parent else '', 'mw',o.matrix_world,'hide',o.hide_render)
 if o.type=='MESH':
  vs=[s.matrix_world.inverted()@o.matrix_world@v.co for v in o.data.vertices]
  print('local min/max',[(min(v[i] for v in vs),max(v[i] for v in vs)) for i in range(3)])
print('Ico',bpy.data.objects['Icosphere'].hide_render,bpy.data.objects['Icosphere'].hide_get(),[(c.name,c.hide_render) for c in bpy.data.objects['Icosphere'].users_collection])
print('HIERARCHY_JSON',json.dumps([o.name for o in [root,*root.children_recursive,s,*s.children_recursive] if o.name!='Icosphere']))
print('override',root.override_hierarchy_create.__doc__)
print('rig animation',r.animation_data.action if r.animation_data else None, 'drivers',len(r.animation_data.drivers))
for name in ['CTRL_Grip_L','CTRL_Armor.L','CTRL_Armor.R']:
 p=r.pose.bones[name];print(name, p.matrix_basis)
