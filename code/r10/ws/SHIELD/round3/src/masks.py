"""Actual visible mask for each key, not projected extents. No input scene save."""
import bpy,json,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh']
proxy=[o for o in bpy.data.objects['TITAN_ROOT'].children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
spec=json.loads((O/'camera_receipt-initial.json').read_text())
# Use EEVEE object index; render at half resolution for audit only.
s.render.resolution_x=480;s.render.resolution_y=270;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
s.view_settings.view_transform='Standard';s.view_settings.exposure=0
# Object-index is unavailable in EEVEE; a depth-tested binary material pass.
# It treats alpha-cutout polygons as opaque, so it is a visible silhouette approximation.
s.use_nodes=False
s.world=bpy.data.worlds.new('audit black world');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
def material(name,v):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(v,v,v,1);e.inputs['Strength'].default_value=1
 o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);return m
white=material('AUDIT_WHITE',1);black=material('AUDIT_BLACK',0)
mesh=[o for o in s.objects if o.type=='MESH' and not o.hide_render]
for o in mesh:
 if not o.material_slots:o.data.materials.append(black)
 for slot in o.material_slots:slot.link='OBJECT';slot.material=black
for k,d in spec.items():
 f=d['key'];g=d['subject'];s.frame_set(f)
 selected=set(([hero] if 'H' in g else [])+([shield] if 'S' in g else [])+(proxy if 'T' in g else []))
 for o in mesh:
  for slot in o.material_slots:slot.material=white if o in selected else black
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.render.filepath=str(O/'samples'/f'mask_{k}.png');bpy.ops.render.render(write_still=True)
 print('MASK',k,f,flush=True)
