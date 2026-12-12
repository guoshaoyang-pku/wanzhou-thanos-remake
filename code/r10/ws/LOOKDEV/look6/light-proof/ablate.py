import bpy, pathlib, sys, json, numpy as np, OpenImageIO as oiio
d=pathlib.Path('/data/r10render/look6/light-proof');sys.path.insert(0,str(d/'code'))
from scale_compositor import match_framing
from wanzhou_sun import apply
src=pathlib.Path('/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/look6-light-proofs/scenes/SEG2-look4.blend')
out=d/'diag';out.mkdir(exist_ok=True)
for variant in ('all-lamp-spec-zero','passes','target-emission-zero','no-grade-glare'):
 bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.frame_set(930);apply(s);s.frame_set(930)
 s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
 s.eevee.taa_render_samples=64;s.eevee.shadow_pool_size='1024';s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
 s.render.use_sequencer=False;match_framing(s,960)
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
 if variant=='all-lamp-spec-zero':
  for l in bpy.data.lights:l.specular_factor=0
 elif variant=='target-emission-zero':
  re=[]
  for matname in ['Sable R2','TITAN brushed bronze']:
   m=bpy.data.materials.get(matname);assert m,matname
   for n in m.node_tree.nodes:
    pn='Emission Strength' if n.type=='BSDF_PRINCIPLED' else 'Strength' if n.type=='EMISSION' else None
    if pn:
     slot=n.inputs[pn]
     for li in list(slot.links):m.node_tree.links.remove(li)
     slot.default_value=0;re.append((matname,n.name,pn))
  print('DISABLE_EMISSION',str(re),flush=True)
 elif variant=='no-grade-glare':
  nt=s.node_tree
  for nm in ['EPIC_bloom_add','EPIC_streak_add','EPIC_beam_add','EPIC_ghost_add','EPIC_sunglow']:
   n=nt.nodes.get(nm)
   if not n or not n.inputs[1].is_linked:continue
   source=n.inputs[1].links[0].from_socket
   for l in list(n.outputs[0].links):nt.links.new(source,l.to_socket)
 elif variant=='passes':
  s.render.use_compositing=False
  v=bpy.context.view_layer
  for key in ('use_pass_z','use_pass_diffuse_color','use_pass_diffuse_direct','use_pass_glossy_color','use_pass_glossy_direct','use_pass_emit','use_pass_environment'):
   setattr(v,key,True)
  s.render.image_settings.file_format='OPEN_EXR_MULTILAYER';s.render.image_settings.color_depth='32';s.render.image_settings.exr_codec='ZIP'
 path=out/(variant+('.exr' if variant=='passes' else '.png'));s.render.filepath=str(path)
 bpy.ops.render.render(write_still=True)
 if variant=='passes':
  fp=oiio.ImageInput.open(str(path));channels=list(fp.spec().channelnames);fp.close();print('NATIVE_CHANNELS',channels,flush=True)
 print('DIAG_OK',variant,flush=True)
