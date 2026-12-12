import bpy,sys
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene;o=Path(sys.argv[-1]);s.render.engine='BLENDER_EEVEE_NEXT';s.eevee.taa_render_samples=8
s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
s.world=bpy.data.worlds.new('test');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.3,.3,.3,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.7
s.view_settings.view_transform='Standard'
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for loc in [(2,-3,1),(-2,3,1)]:
 d=bpy.data.lights.new('key','AREA');d.energy=180;d.size=3;a=bpy.data.objects.new('key',d);s.collection.objects.link(a);a.location=loc;aim(a,(0,-.1,-.63))
c=bpy.data.cameras.new('c');cam=bpy.data.objects.new('c',c);s.collection.objects.link(cam);s.camera=cam;c.type='ORTHO';c.ortho_scale=1.7
for sign in [-1,1]:
 cam.location=(.25,sign*3,-.62);aim(cam,(0,-.11,-.63));s.render.filepath=str(o/f'prop_side_{sign}.png');bpy.ops.render.render(write_still=True)
