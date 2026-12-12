import bpy,sys
from pathlib import Path
s=bpy.context.scene;w=Path(sys.argv[sys.argv.index('--')+1]);s.frame_set(994)
nt=s.world.node_tree
v=nt.nodes.get('ENV14 visible sky')
o=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD')
tc=next(n for n in nt.nodes if n.type=='TEX_COORD')
# Diagnostic color, not saved; use Raw to read normalized ray sign.
v.inputs[1].default_value=1
nt.links.new(v.outputs[0],o.inputs[0])
m=nt.nodes.new('ShaderNodeVectorMath');m.operation='SCALE';m.inputs['Scale'].default_value=.5;nt.links.new(tc.outputs['Normal'],m.inputs[0])
a=nt.nodes.new('ShaderNodeVectorMath');a.operation='ADD';a.inputs[1].default_value=(.5,.5,.5);nt.links.new(m.outputs[0],a.inputs[0]);nt.links.new(a.outputs[0],v.inputs[0])
s.view_settings.view_transform='Raw';s.view_settings.exposure=0;s.view_settings.gamma=1
s.use_nodes=False
for ob in s.objects:
 if ob.type=='MESH':ob.hide_render=True
s.render.filepath=str(w/'logs/world_direction_probe.png');bpy.ops.render.render(write_still=True)
