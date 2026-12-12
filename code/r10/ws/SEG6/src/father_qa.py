# QA stills of father.blend: front/3q head, full body. -- outprefix
import bpy,sys,math
from mathutils import Vector as V
out=sys.argv[sys.argv.index('--')+1]
s=bpy.context.scene; rig=bpy.data.objects['FATHER_RIG']; M=rig.matrix_world
h=M@rig.data.bones['head_96_90'].head_local; e=(M@rig.data.bones['R_eye_89_110'].head_local+M@rig.data.bones['L_eye_92_113'].head_local)/2
print('MW scale', [o.matrix_world.to_scale()[0] for o in bpy.data.objects if o.name.startswith('FATHER.hair')])
s.render.engine='BLENDER_EEVEE_NEXT'; s.eevee.taa_render_samples=16; s.render.resolution_x=640; s.render.resolution_y=640
s.world=bpy.data.worlds.new('w'); s.world.use_nodes=True; bg=s.world.node_tree.nodes['Background']; bg.inputs[0].default_value=(.35,.38,.45,1); bg.inputs[1].default_value=.8
s.view_settings.view_transform='AgX'
def light(n,loc,E,col):
    d=bpy.data.lights.new(n,'AREA'); d.energy=E; d.size=2; d.color=col; o=bpy.data.objects.new(n,d); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(e)-V(loc)).to_track_quat('-Z','Y').to_euler()
light('key',e+V((-2,-3,1.5)),600,(1,.95,.9)); light('rim',e+V((2,3,1)),900,(1,.9,.8))
cd=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cd); s.collection.objects.link(c); s.camera=c
for tag,off,lens in [('front',V((0,-1.6,.05)),50),('3q',V((-1.0,-1.2,.0)),50),('full',V((0,-9,-1.2)),35)]:
    c.location=e+off; tgt=e if tag!='full' else e-V((0,0,1.3)); c.rotation_euler=(tgt-c.location).to_track_quat('-Z','Y').to_euler(); cd.lens=lens
    s.render.filepath=out+tag+'.png'; bpy.ops.render.render(write_still=True)
