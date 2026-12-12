import bpy,sys,math
from mathutils import Vector
s=bpy.context.scene;shot=sys.argv[-1];s.frame_set(15 if shot=='A2' else 47);c=s.camera
ground=bpy.data.objects['Cinder ground' if shot=='A2' else 'Ground and integrated ridges'];inv=ground.matrix_world.inverted()
for x,y in ([(550,245),(560,260),(560,420),(40,455),(120,480),(350,500),(600,500)] if shot=='A2' else [(850,205),(800,200),(850,425),(800,400),(900,450),(675,340),(500,200)]):
 vs=c.data.view_frame(scene=s);lx,hx=min(v.x for v in vs),max(v.x for v in vs);ly,hy=min(v.y for v in vs),max(v.y for v in vs)
 d=c.matrix_world.to_quaternion()@Vector((lx+(hx-lx)*x/960,hy-(hy-ly)*y/540,vs[0].z)).normalized()
 hit,loc,n,idx=ground.ray_cast(inv@c.matrix_world.translation,inv.to_3x3()@d)
 print(x,y,hit,tuple(round(v,3) for v in ground.matrix_world@loc))
for m in [ground.active_material,bpy.data.materials['LOOK warm cloudscape']]:
 print(m.name,[(n.name,n.type) for n in m.node_tree.nodes])
for o in s.objects:
 if o.type=='MESH' and o.name in ('艾尔妲_mesh','德蕾琪娜_mesh','林德薇恩_mesh'):print('PMX',o.name,o.matrix_world.translation[:],o.dimensions[:])
if s.node_tree:print('glare',[(n.name,n.glare_type) for n in s.node_tree.nodes if n.type=='GLARE'])
