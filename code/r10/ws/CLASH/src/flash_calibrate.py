import bpy,statistics,subprocess,json
from pathlib import Path
W=Path.cwd();s=bpy.context.scene;s.frame_set(671)
n=s.node_tree.nodes['f671 single white flash']
rows=[]
for v in (4.,8.,12.,16.):
 n.inputs[2].default_value=(v,v,v,1);s.render.filepath=str(W/'witness/flash_test'/f'v{int(v)}.png')
 bpy.ops.render.render(write_still=True)
 b=subprocess.check_output(['ffmpeg','-v','error','-i',s.render.filepath,'-vf','scale=160:90','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
 rows.append((v,statistics.mean(b),min(b),max(b)))
best=min(rows,key=lambda x:abs(x[1]-249.07328703703703));print('FLASH',rows,'BEST',best,flush=True)
n.inputs[2].default_value=(best[0],best[0],best[0],1);s.render.filepath=str(W/'render/f_');s.frame_set(607);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(W/'clash_blocking.blend'))
s.frame_set(671);s.render.filepath=str(W/'render/f_0671.png');bpy.ops.render.render(write_still=True)
(W/'witness/flash_test/calibration.json').write_text(json.dumps({'source_mean':249.07328703703703,'tests':rows,'chosen':best},indent=2))
