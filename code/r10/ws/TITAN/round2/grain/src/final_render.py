import bpy,pathlib,json,time
W=pathlib.Path(__file__).resolve().parents[1]
back=json.loads((W/'qa/backups.json').read_text())
out={}
for case,frames in [('A1',(1,60,61,62)),('A4',(20,50,103)),('rig',(1,))]:
 for version,path in [('before',back[case]['backup']),('after',back[case]['target'])]:
  bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene
  actual={'spp':s.eevee.taa_render_samples,'shadow_rays':s.eevee.shadow_ray_count,'steps':s.eevee.shadow_step_count}
  assert actual['spp']>=96 and actual['shadow_rays']==4 if version=='after' else actual['shadow_rays']==1
  s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
  for f in frames:
   s.frame_set(f);bpy.context.view_layer.update();tag=f'{case}_{f:03}_{version}'
   s.render.filepath=str(W/'renders'/f'{tag}.png')
   t=time.perf_counter();bpy.ops.render.render(write_still=True);out[tag]={'settings':actual,'wall_s':time.perf_counter()-t}
   print('RENDERED',tag,out[tag],flush=True)
(W/'qa/final_renders.json').write_text(json.dumps(out,indent=2))
