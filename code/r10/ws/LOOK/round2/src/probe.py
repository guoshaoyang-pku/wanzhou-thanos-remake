import bpy,sys,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;shot=sys.argv[-1];s.frame_set(15 if shot=='A2' else 47);c=s.camera;g=bpy.context.evaluated_depsgraph_get()
print('COMPOSITOR',s.use_nodes,[(n.name,n.type) for n in s.node_tree.nodes] if s.node_tree else None)
if s.node_tree:
 for n in s.node_tree.nodes:
  print(n.name,[(i.name,str(i.default_value) if hasattr(i,'default_value') else '',i.is_linked) for i in n.inputs],[(l.from_node.name,l.to_node.name) for l in s.node_tree.links if l.to_node==n])
print('CAM',c.matrix_world.translation[:],c.data.lens,c.data.clip_end,'camera view',[(v.x,v.y,v.z) for v in c.data.view_frame(scene=s)])
def ray(x,y):
 # camera frame corners as slopes, pixel center
 vs=c.data.view_frame(scene=s)
 lx,hx=min(v.x for v in vs),max(v.x for v in vs);ly,hy=min(v.y for v in vs),max(v.y for v in vs)
 d=Vector((lx+(hx-lx)*x/960,hy-(hy-ly)*y/540,vs[0].z))
 d=c.matrix_world.to_quaternion()@d.normalized()
 hit,loc,n,idx,o,mat=s.ray_cast(g,c.matrix_world.translation,d)
 print('RAY',x,y, 'dir',tuple(round(v,3) for v in d),'hit',o.name if o else None,tuple(round(v,3) for v in loc),'dist',round((loc-c.matrix_world.translation).length,3))
for xy in ([(40,40),(550,245),(560,260),(560,420),(40,455),(350,270),(120,480)] if shot=='A2' else [(780,22),(850,205),(800,200),(850,425),(205,220),(280,360),(675,340)]):ray(*xy)
for o in s.objects:
 if o.type=='LIGHT':print('LIGHT',o.name,tuple(o.location),o.data.energy,'rot',tuple(o.rotation_euler))
 if o.name in ('Cinder ground','Ground and integrated ridges','Cloud wall','LOOK distant sky wall'):print('GROUND/SKY',o.name,len(o.data.vertices),o.dimensions[:],o.matrix_world.translation[:],o.hide_render)
