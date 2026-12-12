import bpy
from mathutils import Vector
s=bpy.context.scene
def ray(u,v):
  cam=s.camera;fr=cam.data.view_frame(scene=s);xs=[p.x for p in fr];ys=[p.y for p in fr]
  return (cam.matrix_world.to_3x3()@Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+v*(max(ys)-min(ys)),fr[0].z))).normalized()
for f in [487,492,500,520,540,562,563,575,587,588,600,620,640,660,690,701,702,706,707,718,729]:
  s.frame_set(f);c=s.camera
  r=lambda u,v:tuple(round(x,2) for x in ray(u,v))
  print('CAM',f,c.name,'loc',tuple(round(x,2) for x in c.matrix_world.translation),'lens',round(c.data.lens,1),'C',r(.5,.5),'TL',r(0,1),'TR',r(1,1),'BL',r(0,0),'BR',r(1,0))
for n in ['艾尔妲_mesh']:
  o=bpy.data.objects[n]
  for m in o.data.materials[:3]:
    print('MAT',m.name,[x.bl_idname for x in m.node_tree.nodes])
for o in s.objects:
  if o.type=='LIGHT' and not o.hide_render:
    print('LIGHT',o.name,o.data.type,o.data.energy,tuple(o.data.color),tuple(round(x,2) for x in o.matrix_world.translation),tuple(round(x,2) for x in (o.matrix_world.to_3x3()@Vector((0,0,-1)))), getattr(o.data,'use_shadow',None))
