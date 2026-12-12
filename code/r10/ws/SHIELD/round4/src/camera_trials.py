"""Depth-tested visible-mask camera search on the four regressed keyframes only.
Do not save the temporary mask materials to scene."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector,Quaternion
import numpy as np
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;V=Vector
hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh']
titan=[o for o in bpy.data.objects['TITAN_ROOT'].children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
spec=json.loads((O/'camera_receipt-initial.json').read_text())
ref=json.loads((O.parent/'round3/visible_occupancy.json').read_text())
s.render.resolution_x=480;s.render.resolution_y=270;s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
s.view_settings.view_transform='Standard';s.view_settings.exposure=0;s.use_nodes=False
s.world=bpy.data.worlds.new('audit black world');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
def material(name,v):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;n.clear();e=n.new('ShaderNodeEmission');e.inputs['Color'].default_value=(v,v,v,1);e.inputs['Strength'].default_value=1
 o=n.new('ShaderNodeOutputMaterial');m.node_tree.links.new(e.outputs[0],o.inputs[0]);return m
white=material('AUDIT_WHITE',1);black=material('AUDIT_BLACK',0)
mesh=[o for o in s.objects if o.type=='MESH' and not o.hide_render]
for o in mesh:
 if not o.material_slots:o.data.materials.append(black)
 for slot in o.material_slots:slot.link='OBJECT';slot.material=black
# Positive shift_y moves the object down on screen; pitch is kept invariant.
cases={'B01':[(g,0,y) for g in [1.18,1.25,1.32,1.40] for y in [0,.025,.05,-.025]],
       'B03':[(g,x,y) for g in [1.13,1.20,1.27,1.34,1.42] for x in [-.025,0,.025] for y in [-.04,-.065,-.09,-.115]],
       'B07':[(g,0,y) for g in [1.03,1.05,1.08,1.11] for y in [0,.01,-.01]],
       'B14':[(g,0,y) for g in [1.13,1.18,1.25,1.32] for y in [0,.025,.05,-.025]]}
out={}
for k,cs in cases.items():
 d=spec[k];f=d['key'];g=d['subject'];s.frame_set(f);bpy.context.view_layer.update();c=s.camera
 l0=c.data.lens;x0=c.data.shift_x;y0=c.data.shift_y
 selected=set(([hero] if 'H' in g else [])+([shield] if 'S' in g else [])+(titan if 'T' in g else []))
 for o in mesh:
  for slot in o.material_slots:slot.material=white if o in selected else black
 src=np.array(ref[k]['source_bbox_est']);sw=src[2:]-src[:2];old=np.array(ref[k]['visible_bbox'])
 trials=[]
 for i,(gain,x,y) in enumerate(cs):
  c.data.lens=l0*gain;c.data.shift_x=x0+x;c.data.shift_y=y0+y
  c.data.keyframe_insert('lens',frame=f);s.frame_set(f);bpy.context.view_layer.update()
  pp=O/'samples'/'cam_mask_tmp.png';s.render.filepath=str(pp);s.render.image_settings.file_format='PNG';bpy.ops.render.render(write_still=True)
  im=bpy.data.images.load(str(pp),check_existing=False);a=np.array(im.pixels[:],dtype=np.float32).reshape(270,480,4);bpy.data.images.remove(im)
  a=a[::-1,:,0];yy,xx=np.where(a>.50)
  if not len(xx):continue
  bb=np.array([xx.min()/480,yy.min()/270,(xx.max()+1)/480,(yy.max()+1)/270])
  e=np.abs((bb[2:]-bb[:2])-sw)/sw
  center=np.linalg.norm((bb[:2]+bb[2:]-src[:2]-src[2:])/2)
  # favor smallest zoom that has margin, not maximal zoom
  score=max(e)*1.8+np.linalg.norm(e)*.25+center*.9+(gain-1)*.14+abs(x)*.3+abs(y)*.35
  trials.append({'gain':gain,'shift_x':x,'shift_y':y,'bbox':bb.tolist(),'error':e.tolist(),'score':float(score),'pass':bool(max(e)<=.20)})
  if i%20==0:print('CAM_TRY',k,i,flush=True)
 valid=[t for t in trials if t['pass']]
 # keep the three most promising; main output selection based on full motion/visual check.
 best=sorted(valid or trials,key=lambda x:x['score'])[:8]
 out[k]={'key':f,'source':src.tolist(),'candidates':best,'num_pass':len(valid)}
 print('CAM_BEST',k,best[0],flush=True)
(O/'camera_trials.json').write_text(json.dumps(out,indent=2))
