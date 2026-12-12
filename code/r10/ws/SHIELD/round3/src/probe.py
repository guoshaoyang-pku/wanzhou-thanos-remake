import bpy,json
from mathutils import Vector
s=bpy.context.scene;r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT']
def v(x):return [round(float(a),5) for a in x]
print('COLLS',[(c.name,[o.name for o in c.objects], [k.name for k in c.children]) for c in bpy.data.collections])
print('root',root.name,'matrix',root.matrix_world,'properties',[(k,root[k]) for k in root.keys()])
print('rig',r.matrix_world,'properties',[(k,r[k]) for k in r.keys()])
for o in [root]+list(root.children_recursive):
 print('OBJ',o.name,o.type,'parent',o.parent.name if o.parent else '',o.parent_type,'bone',o.parent_bone,'loc',v(o.location),'scale',v(o.scale),'hide',o.hide_render,'coll',[c.name for c in o.users_collection])
 if o.type=='MESH':print('BBOX', [v(x) for x in o.bound_box][::2],len(o.data.vertices))
 if o.constraints:print('CON',[(c.name,c.type,c.influence,c.target.name if hasattr(c,'target') and c.target else '') for c in o.constraints])
for p in r.pose.bones:
 if 'finger' in p.name.lower() or any(k in p.name.lower() for k in ['thumb','index','middle','ring','pinky']):continue
 print('BONE',p.name,'parent',p.parent.name if p.parent else '', 'head',v(p.bone.head_local),'tail',v(p.bone.tail_local),'pose',v(p.head),'rotation',p.rotation_mode,'cons',[(c.name,c.type,c.influence,c.subtarget if hasattr(c,'subtarget') else '') for c in p.constraints])
