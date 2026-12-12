import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
w=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
# Reuse identical fingerprint routines from authored source (without executing the authoring).
src=(w/'src/look_v2.py').read_text()
exec(src[src.index('def fingerprint():'):src.index('a0=fingerprint()')])
a0=fingerprint();c0=camera_fp()
s.frame_set(47)
# Remove conspicuous new flame in left third; keep right fire & fissure effects.
col=bpy.data.collections['LOOK • atmosphere and ruined terrain']
for o in col.objects:
 if o.name.startswith('LOOK flame') and sum(v.co.x for v in o.data.vertices)/len(o.data.vertices)<0:o.hide_render=True
 if o.name.startswith('LOOK small fire') and o.location.x<0:o.hide_render=True
# Warm distant haze as actual terrain surface response, only on distant elevated slopes.
nt=bpy.data.materials['Glacial shale and mud'].node_tree
exec(src[src.index('def node_math('):src.index('# Shader-based NPR')])
p=nt.nodes.get('Principled BSDF')
g=nt.nodes.new('ShaderNodeNewGeometry');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],sep.inputs[0])
def smooth(src,lo,hi):
 r=nt.nodes.new('ShaderNodeMapRange');r.clamp=True;r.interpolation_type='SMOOTHERSTEP';r.inputs['From Min'].default_value=lo;r.inputs['From Max'].default_value=hi;nt.links.new(src,r.inputs[0]);return r.outputs[0]
m=node_math(nt,'MULTIPLY',smooth(sep.outputs['Y'],4,13),smooth(sep.outputs['Z'],.1,1.2))
# Gentle colored emission for distant dust-coated slopes (not skin or near ground).
em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.12,.10,.083,1);nt.links.new(node_math(nt,'MULTIPLY',m,.6),em.inputs[1])
out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');prev=out.inputs['Surface'].links[0].from_socket
add=nt.nodes.new('ShaderNodeAddShader');nt.links.new(prev,add.inputs[0]);nt.links.new(em.outputs[0],add.inputs[1]);nt.links.new(add.outputs[0],out.inputs['Surface'])
# Preserve directional shading and texture; brighter clean cheek.
for m in bpy.data.materials:
 if m.name.split('.')[0]=='颜' and m.use_nodes:
  for n in m.node_tree.nodes:
   if n.type=='EMISSION' and n.inputs[0].is_linked:n.inputs[1].default_value=1.65
a1=fingerprint();c1=camera_fp();assert a0==a1 and c0==c1
s.frame_set(47);s.render.filepath=str(w/'render/A3v3/f_');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(w/'A3_look_v3.blend'),compress=True)
(w/'logs/A3-v3-freeze.json').write_text(json.dumps({'actions_before':a0,'actions_after':a1,'camera_before':c0,'camera_after':c1}))
for f in [1,15,47]:
 s.frame_set(f);s.render.filepath=str(w/'v3samples'/f'A3_{f:04d}.png');bpy.ops.render.render(write_still=True)
