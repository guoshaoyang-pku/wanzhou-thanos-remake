import bpy,sys
s=bpy.context.scene; s.render.resolution_x=480; s.render.resolution_y=270; s.eevee.taa_render_samples=8; s.frame_set(1660)
O=bpy.data.objects
def r(tag):
    s.render.filepath='/tmp/fx3_spot_%s.png'%tag; bpy.ops.render.render(write_still=True)
r('base')
L=O['FX3 giant spear light']; L.data.animation_data_clear(); L.data.energy=0; r('nolight')
L.data.energy=6000
for o in O:
    if o.name in('FX3 giant blade rim','FX3 giant shaft rim'): o.hide_render=True
r('noshell')
