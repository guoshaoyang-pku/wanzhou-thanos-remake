# Blender -b X --python variant.py -- out W H spp frame MODE ; MODE: novol | noshadowvol | nofgi
import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]; out,W,H,spp,f,mode=a[0],int(a[1]),int(a[2]),int(a[3]),int(a[4]),a[5]
s=bpy.context.scene; e=s.eevee; s.render.resolution_x=W; s.render.resolution_y=H; e.taa_render_samples=spp; e.shadow_ray_count=max(e.shadow_ray_count,4)
if mode=='novol':
    for o in s.objects:
        if o.type=='MESH' and any(ms.material and ms.material.node_tree and any(n.bl_idname.startswith('ShaderNodeVolume') for n in ms.material.node_tree.nodes) for ms in o.material_slots): o.hide_render=True
if mode=='noshadowvol': e.use_volumetric_shadows=False
if mode=='nofgi': e.use_fast_gi=False
if mode.startswith('pool'): e.shadow_pool_size=mode[4:]
if mode=='noshadow': e.use_shadows=False
s.frame_set(f); s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.filepath=f'{out}/{mode}_{f}.png'; bpy.ops.render.render(write_still=True)
