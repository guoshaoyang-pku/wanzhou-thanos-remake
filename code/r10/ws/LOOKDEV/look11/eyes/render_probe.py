import bpy,sys,json,math
from pathlib import Path
p=Path(__file__).parent
s=bpy.context.scene;sys.path.insert(0,'/data/r10render/look3/look6-4k60/config')
import wanzhou_sun,scale_compositor
wanzhou_sun.apply(s)
cam=s.objects['S1 2492 determined face']
for m in s.timeline_markers:
 if m.camera:m.camera=None
s.camera=cam;s.frame_set(2522)
size=3840;s.render.resolution_x=size;s.render.resolution_y=2160;s.render.resolution_percentage=100
s.eevee.taa_render_samples=64;s.eevee.shadow_pool_size='1024';s.eevee.shadow_ray_count=max(4,s.eevee.shadow_ray_count);s.eevee.shadow_resolution_scale=1.
scale_compositor.match_framing(s,3840)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
s.render.use_file_extension=True;s.render.image_settings.compression=15
x,y,w,h=1976,692,352,344
s.render.use_border=True;s.render.use_crop_to_border=True
s.render.border_min_x=x/3840;s.render.border_max_x=(x+w)/3840
s.render.border_min_y=1-(y+h)/2160;s.render.border_max_y=1-y/2160
which=sys.argv[sys.argv.index('--')+1:]
mats={n:bpy.data.materials[n] for n in ['目影.001','目光2.001','目光.001','目.001']}
names=['shade','glint2','glint','iris']
pivots={}
for kind,mat in zip(names,mats.values()):
 nt=mat.node_tree
 out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
 orig=out.inputs['Surface'].links[0].from_socket;nt.links.remove(out.inputs['Surface'].links[0])
 tr=nt.nodes.new('ShaderNodeBsdfTransparent')
 fac=nt.nodes.new('ShaderNodeMixShader');fac.inputs[0].default_value=1
 nt.links.new(tr.outputs[0],fac.inputs[1]);nt.links.new(orig,fac.inputs[2]);nt.links.new(fac.outputs[0],out.inputs['Surface'])
 pivots[kind]=fac.inputs[0]
graph={}
for mat in mats.values():
 nt=mat.node_tree;graph[mat.name]={'render_method':mat.surface_render_method,'links':[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in nt.links]}
(p/'material-graph.json').write_text(json.dumps(graph,ensure_ascii=False,indent=1))
for label in which:
 for x in pivots.values():x.default_value=1
 if label!='baseline':
  k,v=label.split('=');pivots[k].default_value=float(v)
 s.render.filepath=str(p/(label+'.png'));bpy.ops.render.render(write_still=True)
 print('EYE_STAGE',label,flush=True)
