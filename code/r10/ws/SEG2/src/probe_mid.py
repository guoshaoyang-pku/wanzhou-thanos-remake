import bpy,json,collections
from pathlib import Path
from mathutils import Vector as V
s=bpy.context.scene;s.frame_set(990);O=bpy.data.objects
P=Path.home()/'Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/lindverne'
for name in ['rig','prop']:
 with bpy.data.libraries.load(str(P/(name+'.blend')),link=False) as (a,b):b.collections=['SUNBRINGER_LINDVERNE'+('_PROP' if name=='prop' else '')]
 c=b.collections[0];s.collection.children.link(c);print('COL',c.name,[(o.name,o.type) for o in c.objects if o.type in ('ARMATURE','EMPTY')][:8]); 
 if name=='prop':
  root=O['SB_LINDVERNE_PROP']; ar=next(o for o in c.objects if o.type=='ARMATURE');m=next(o for o in ar.children if o.type=='MESH')
  bpy.context.view_layer.update();print('PROP',m.name,ar.name,list(map(list,root.matrix_world)),list(map(list,m.matrix_world)))
  for p in ar.pose.bones:
   if 'Prop' in p.name or 'Weapon' in p.name: print('B',p.name,list(ar.matrix_world@p.head))
  for j,mat in enumerate(m.data.materials):
   ids=set(i for p in m.data.polygons if p.material_index==j for i in p.vertices);print('MAT',j,mat.name,len(ids),[(min((m.matrix_world@m.data.vertices[k].co)[i] for k in ids),max((m.matrix_world@m.data.vertices[k].co)[i] for k in ids)) for i in range(3)])
  v=[m.matrix_world@ve.co for ve in m.data.vertices];print('VTOP',[(i,list(p)) for i,p in sorted(enumerate(v),key=lambda x:x[1].z)[-4:]],'VBOTTOM',[(i,list(p)) for i,p in sorted(enumerate(v),key=lambda x:x[1].z)[:4]])
print('SCENE TOP',[(o.name,o.type,o.hide_render,list(o.dimensions)) for o in s.objects if o.parent is None and not o.name.startswith(('B0','B1','TITAN','SB_','MMD','SDF','Rigid'))][:100])
print('CAM B00',list(map(list,O['B00'].matrix_world)),O['B00'].data.lens)
print('HERO',O['SB_DRACAENE'].location[:],O['SB_DRACAENE'].scale[:],O['SB_DRACAENE'].rotation_quaternion[:])
print('SHADER SWORD',[(o.name,[(m.name,bool(m.library),m.use_nodes) for m in o.data.materials]) for o in s.objects if o.type=='MESH' and 'Sable' in o.name][:10])
