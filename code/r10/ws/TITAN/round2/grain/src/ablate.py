import bpy,pathlib,sys
W=pathlib.Path(__file__).resolve().parents[1]
def load():
 bpy.ops.wm.open_mainfile(filepath=str(W/'backup/A1.blend'))
 s=bpy.context.scene;s.frame_set(61);s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.eevee.taa_render_samples=12
 return s
def setc(m,k,v):
 nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');x=b.inputs[k]
 for l in list(x.links):nt.links.remove(l)
 x.default_value=v
def unlink(m,k):
 nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
 for l in list(b.inputs[k].links):nt.links.remove(l)
def mats():return [bpy.data.materials[n] for n in ('TITAN brushed bronze','TITAN armor underlayer','Material.001')]
def render(s,tag):
 bpy.context.view_layer.update()
 s.render.filepath=str(W/'renders'/f'{tag}.png');bpy.ops.render.render(write_still=True)
 print('DONE',tag,flush=True)
for tag in ['base','spp64','normal_off','spec_off','MR_fixed','color_constant','all_fixed','emission','body_hidden','shell_hidden','solidify_off','no_shadow_jitter','no_shadow','no_corrective']:
 s=load();g=bpy.data.materials['TITAN brushed bronze']
 if tag=='spp64':s.eevee.taa_render_samples=64
 if tag=='normal_off':
  unlink(g,'Normal');setc(g,'Anisotropic',0)
 if tag=='spec_off':
  for m in mats():setc(m,'Specular IOR Level',0.)
 if tag in ('MR_fixed','all_fixed'):
  for m in mats():
   setc(m,'Metallic',.65 if m==g else .25);setc(m,'Roughness',.7 if m==g else .8);setc(m,'Anisotropic',0.)
 if tag in ('color_constant','all_fixed'):
  setc(g,'Base Color',(.31,.19,.075,1))
 if tag=='all_fixed':
  unlink(g,'Normal');setc(g,'Specular IOR Level',.27)
 if tag=='emission':
  for m in mats():
   nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');x=b.inputs['Base Color'];e=nt.nodes.new('ShaderNodeEmission');out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
   if x.is_linked:nt.links.new(x.links[0].from_socket,e.inputs['Color'])
   else:e.inputs['Color'].default_value=x.default_value
   nt.links.new(e.outputs[0],out.inputs['Surface'])
 if tag=='body_hidden':bpy.data.objects['TITAN.body'].hide_render=True
 if tag=='shell_hidden':
  for o in s.objects:
   if o.name.startswith('TITAN.shell.'):o.hide_render=True
 if tag=='solidify_off':
  for o in s.objects:
   if o.name.startswith('TITAN.shell.'):
    for m in o.modifiers:
     if m.type=='SOLIDIFY':m.show_render=False
 if tag=='no_shadow_jitter':
  for o in s.objects:
   if o.type=='LIGHT' and hasattr(o.data,'use_shadow_jitter'):o.data.use_shadow_jitter=False
 if tag=='no_shadow':
  for o in s.objects:
   if o.type=='LIGHT' and hasattr(o.data,'use_shadow'):o.data.use_shadow=False
 if tag=='no_corrective':
  for m in bpy.data.objects['TITAN.body'].modifiers:
   if m.type=='CORRECTIVE_SMOOTH':m.show_render=False
 if tag=='base':
  print('EEVEE',[(p.identifier,getattr(s.eevee,p.identifier,None)) for p in s.eevee.bl_rna.properties if any(k in p.identifier for k in ('shadow','taa','raytrac','jitter'))])
  for o in s.objects:
   if o.type=='LIGHT':print('LIGHT PROPS',o.name,[(p.identifier,getattr(o.data,p.identifier,None)) for p in o.data.bl_rna.properties if 'shadow' in p.identifier])
 render(s,tag)
