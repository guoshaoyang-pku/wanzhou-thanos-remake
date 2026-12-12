"""R10 grain fix. Use on the HOST scene, including scenes with linked TITAN.
Safe to import or run with Blender --python before rendering. Does not save files.
"""
import bpy
def apply_quality(scene):
 if scene.render.engine!='BLENDER_EEVEE_NEXT':raise RuntimeError('Expected EEVEE Next')
 scene.eevee.taa_render_samples=max(scene.eevee.taa_render_samples,96)
 scene.eevee.shadow_ray_count=4
 # Keep original step count; raising it altered the mean illumination in the A/B.
 return {'taa_render_samples':scene.eevee.taa_render_samples,'shadow_ray_count':scene.eevee.shadow_ray_count,'shadow_step_count':scene.eevee.shadow_step_count}
if __name__=='__main__':
 print('R10_GRAIN_QUALITY',apply_quality(bpy.context.scene),flush=True)
