import bpy,json,collections
from pathlib import Path
from mathutils import Vector
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/eldreda'
s=bpy.context.scene
for file,name in [('rig.blend','SUNBRINGER_ELDREDA'),('prop.blend','SUNBRINGER_ELDREDA_PROP')]:
 with bpy.data.libraries.load(str(P/file),link=False) as (a,b):b.collections=[name]
 s.collection.children.link(b.collections[0])
bpy.context.view_layer.update()
for name in ['SB_ELDREDA','艾尔妲_arm','SB_ELDREDA_PROP','武器_arm','武器_mesh']:
 o=bpy.data.objects[name];print('OBJ',name,o.type,'parent',o.parent.name if o.parent else None,'matrix',list(map(list,o.matrix_world)),'bounds',list(o.dimensions),flush=True)
a=bpy.data.objects['艾尔妲_arm']; m=json.loads((P/'axes.json').read_text())
for k,v in m['axes'].items():
 b=a.pose.bones[v['bone']];print(k,b.name,'head',list(b.head),'tail',list(b.tail),'len',b.length,'parent',b.parent.name if b.parent else None,'constraints',[(x.type,x.name) for x in b.constraints])
a=bpy.data.objects['武器_arm']
for b in a.pose.bones:
 if 'Pole' in b.name or 'Blade' in b.name or 'Prop1' in b.name:print('PROP',b.name,list(b.head),list(b.tail))
m=bpy.data.objects['武器_mesh'];v=[m.matrix_world@x.co for x in m.data.vertices];print('PROP bounds',[(min(x[i] for x in v),max(x[i] for x in v)) for i in range(3)]);print('EXTREME Z',sorted(enumerate(v),key=lambda q:q[1].z)[-8:],sorted(enumerate(v),key=lambda q:q[1].z)[:8]);print('MATS',[(i,x.name) for i,x in enumerate(m.data.materials)])
a=bpy.data.objects['艾尔妲_arm'];mesh=bpy.data.objects['艾尔妲_mesh'];print('SHAPES',[x.name for x in mesh.data.shape_keys.key_blocks][:85]);print('scene',s.frame_start,s.frame_end)
