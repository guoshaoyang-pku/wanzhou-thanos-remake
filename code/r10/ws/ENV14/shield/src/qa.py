"""Read-only diagnostic native renders: environmental glow and geometry contribution."""
import bpy,sys,json
from pathlib import Path
s=bpy.context.scene
w=Path(sys.argv[sys.argv.index('--')+1])
sky=bpy.data.materials['ENV14 spherical storm clouds'].node_tree
power=next(n for n in sky.nodes if n.label=='native solar glow B03/B06')
comp=s.node_tree.nodes.get('ENV14 optical glow')
# Read all original cuts and env sky channel values to check exact piecewise
# constancy; no actor data or curves are written.
d=[]
for f in range(s.frame_start,s.frame_end+1):
 s.frame_set(f);bpy.context.view_layer.update()
 d.append({'f':f,'camera':s.camera.name,'slit':[n.outputs[0].default_value for n in sky.nodes if n.label.startswith('Slit direction ')],'core_power':power.outputs[0].default_value,'strength':comp.inputs['Strength'].default_value if comp else None})
(w/'logs/sky-all-frames.json').write_text(json.dumps(d,indent=2))
# No-save ablation. The original B06 halo and original compositor are preserved.
s.frame_set(1052);bpy.context.view_layer.update()
sky.animation_data.action=None
nodes={n.label:n for n in sky.nodes if n.type=='VALUE'}
for k,v in zip('XYZ',d[1052-990]['slit']):nodes['Slit direction '+k].outputs[0].default_value=v
nodes['Cloud slit radiance retention'].outputs[0].default_value=.92
power.outputs[0].default_value=0
if comp:comp.mute=True
s.render.filepath=str(w/'logs/no_added_halo_f1052.png');bpy.ops.render.render(write_still=True)
s.frame_set(1135);bpy.context.view_layer.update()
# Re-use B06 exact stored aperture and gain values; do not move the light.
nodes={n.label:n for n in sky.nodes if n.type=='VALUE'}
r=d[1135-990]
for k,v in zip('XYZ',r['slit']):nodes['Slit direction '+k].outputs[0].default_value=v
nodes['Cloud slit radiance retention'].outputs[0].default_value=.62
power.outputs[0].default_value=0
s.render.filepath=str(w/'logs/no_added_halo_f1135.png');bpy.ops.render.render(write_still=True)
