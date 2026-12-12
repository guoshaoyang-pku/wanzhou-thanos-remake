"""Depth-tested binary silhouettes. Source rectangles are manual estimates; no source pixels in scene."""
import bpy,json,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
D=json.loads((O/'build_receipt.json').read_text());spec=json.loads((O/'occupancy_spec.json').read_text())
L,lr,lm,LP,lpm=[bpy.data.objects[n] for n in D['roles']['L']]
E,er,em,EP,epm=[bpy.data.objects[n] for n in D['roles']['E']]
T=bpy.data.objects['TITAN_ROOT']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
M=bpy.data.objects['SEG3 giant star spear'];F=bpy.data.objects['SEG3 star spear energy fins']
groups={'TD':Tbody+[bpy.data.objects['德蕾琪娜_mesh'],bpy.data.objects['武器_mesh']],'L':[lm],'Lw':[lpm],'TL':Tbody+[lm],'E':[em],'M':[M,F],'Tface':[bpy.data.objects['TITAN.face']]}
s.render.resolution_x=480;s.render.resolution_y=270;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.use_nodes=False
s.world=bpy.data.worlds.new('SEG3 audit black world');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
def material(name,v):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(v,v,v,1);e.inputs['Strength'].default_value=1
 o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);return m
white=material('AUDIT_WHITE',1);black=material('AUDIT_BLACK',0)
# Include dynamically hidden FX and all visible geometry, preserve real depth tests.
mesh=[o for o in s.objects if o.type=='MESH' and (not o.hide_render or o.name.startswith('SEG3 '))]
for o in mesh:
 if not o.material_slots:
  if o.data.library:continue
  o.data.materials.append(black)
 for slot in o.material_slots:slot.link='OBJECT';slot.material=black
for k,d in spec.items():
 f=d['key'];s.frame_set(f)
 selected=set(groups[d['subject']])
 for o in mesh:
  for slot in o.material_slots:
   slot.material=white if o in selected else black
 # avoid inherited glowing ring material confusing binary silhouette.
 for o in s.objects:
  if o.type=='CURVE' and o.name.startswith('SEG3 '):o.hide_render=True
 s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
 s.render.filepath=str(O/'samples'/f'mask_{k}.png');bpy.ops.render.render(write_still=True)
 print('MASK',k,f,flush=True)
