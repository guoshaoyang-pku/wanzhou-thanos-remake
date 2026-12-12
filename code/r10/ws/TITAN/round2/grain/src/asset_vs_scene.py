import bpy,pathlib
W=pathlib.Path(__file__).resolve().parents[1]
for tag in ('asset_shadow_off','asset_shell_shadow_off','asset_normal_offset','asset_geom_offset','asset_shading_offset','asset_all_offset','spp32_rays4','spp64_rays4','spp96_rays4','spp128_rays4','spp64_rays4_step8'):
 bpy.ops.wm.open_mainfile(filepath=str(W/'backup/A1.blend'));s=bpy.context.scene
 s.frame_set(61);s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
 s.eevee.taa_render_samples=12
 os=[o for o in s.objects if o.name.startswith(('TITAN.shell.','TITAN.body','TITAN.cuff.','TITAN.left_bare_forearm','TITAN.face'))]
 if tag=='asset_shadow_off':
  for o in os:o.visible_shadow=False
 if tag=='asset_shell_shadow_off':
  for o in os:
   if o.name.startswith('TITAN.shell.'):o.visible_shadow=False
 if tag in ('asset_normal_offset','asset_all_offset'):
  for o in os:o.shadow_terminator_normal_offset=.3
 if tag in ('asset_geom_offset','asset_all_offset'):
  for o in os:o.shadow_terminator_geometry_offset=.5
 if tag in ('asset_shading_offset','asset_all_offset'):
  for o in os:o.shadow_terminator_shading_offset=.3
 if tag.startswith('spp'):
  s.eevee.taa_render_samples=int(tag.split('_')[0][3:]);s.eevee.shadow_ray_count=4
  if 'step8' in tag:s.eevee.shadow_step_count=8
 print('TEST',tag,'actual samples',s.eevee.taa_render_samples,'ray',s.eevee.shadow_ray_count,'step',s.eevee.shadow_step_count,flush=True)
 bpy.context.view_layer.update();s.render.filepath=str(W/'renders'/f'{tag}.png');bpy.ops.render.render(write_still=True)
 print('DONE',tag,flush=True)
