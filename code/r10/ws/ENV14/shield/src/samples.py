import bpy,sys,json
from pathlib import Path
w=Path(sys.argv[sys.argv.index('--')+1]);s=bpy.context.scene
frames=[1006,1052,1135,1203,1275,1360]
if len(sys.argv)>sys.argv.index('--')+2:frames=[int(v) for v in sys.argv[sys.argv.index('--')+2:]]
nt=bpy.data.materials['ENV14 spherical storm clouds'].node_tree
d=[]
for f in frames:
 s.frame_set(f);bpy.context.view_layer.update()
 d.append({'f':f,'camera':s.camera.name,'slit':[n.outputs[0].default_value for n in nt.nodes if n.label.startswith('Slit direction ')],'glow':next(n.outputs[0].default_value for n in nt.nodes if n.label=='native solar glow B03/B06')})
 s.render.filepath=str(w/'samples'/f'f{f:04}.png');bpy.ops.render.render(write_still=True)
(w/'logs'/'sky-sample-readback.json').write_text(json.dumps(d,indent=2))
