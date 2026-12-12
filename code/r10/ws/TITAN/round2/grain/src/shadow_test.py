import bpy,pathlib
W=pathlib.Path(__file__).resolve().parents[1]
def load():
 bpy.ops.wm.open_mainfile(filepath=str(W/'backup/A1.blend'))
 s=bpy.context.scene;s.frame_set(61);s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
 return s
def render(s,tag):
 bpy.context.view_layer.update();s.render.filepath=str(W/'renders'/f'{tag}.png');bpy.ops.render.render(write_still=True);print('DONE',tag,flush=True)
def actor(s):return [o for o in s.objects if o.name.startswith(('TITAN.shell.','TITAN.body','TITAN.cuff.','TITAN.left_bare_forearm'))]
tests=['rays4','rays8','rays16','steps16','rays8_steps16','spp128','light_sun','light_bounce','light_cool','light_front','light_raking','shadow_filter3','maxres002','pool2048','geom_offset','normal_offset','geom_normal','no_shell_L','no_shell_R','only_shell_L','only_shell_R']
for tag in tests:
 s=load();os=actor(s);g=bpy.data.materials['TITAN brushed bronze']
 if tag=='rays4':s.eevee.shadow_ray_count=4
 if tag=='rays8':s.eevee.shadow_ray_count=8
 if tag=='rays16':s.eevee.shadow_ray_count=16
 if tag=='steps16':s.eevee.shadow_step_count=16
 if tag=='rays8_steps16':s.eevee.shadow_ray_count=8;s.eevee.shadow_step_count=16
 if tag=='spp128':s.eevee.taa_render_samples=128
 if tag.startswith('light_'):
  n={'sun':'Sun behind cloud opening','bounce':'Warm bright terrain bounce','cool':'Cool reflected skylight','front':'Narrow front fill','raking':'Raking sun'}[tag[6:]]
  bpy.data.objects[n].data.use_shadow=False
 if tag=='shadow_filter3':
  for o in s.objects:
   if o.type=='LIGHT':o.data.shadow_filter_radius=3
 if tag=='maxres002':
  for o in s.objects:
   if o.type=='LIGHT':o.data.shadow_maximum_resolution=.02
 if tag=='pool2048':s.eevee.shadow_pool_size='2048'
 if tag=='geom_offset':
  print('OBJECT SHADOW PROPS',[(p.identifier,getattr(os[0],p.identifier,None)) for p in os[0].bl_rna.properties if any(k in p.identifier for k in ('shadow','normal','ray'))])
  for o in os:
   if hasattr(o,'shadow_terminator_geometry_offset'):o.shadow_terminator_geometry_offset=.1
 if tag=='normal_offset':
  for o in os:
   if hasattr(o,'shadow_terminator_offset'):o.shadow_terminator_offset=.3
 if tag=='geom_normal':
  for m in [g]:
   nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');n=nt.nodes.new('ShaderNodeNewGeometry');nt.links.new(n.outputs['True Normal'],b.inputs['Normal'])
 if tag.startswith('no_shell_'):bpy.data.objects['TITAN.shell.'+tag[-1]].hide_render=True
 if tag.startswith('only_shell_'):
  for o in os:
   if o.name!='TITAN.shell.'+tag[-1]:o.hide_render=True
 render(s,tag)
