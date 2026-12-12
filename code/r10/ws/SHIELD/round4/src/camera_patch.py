"""R4 crop only: B01,B03,B07,B14. Exact same markers, environment, camera path.
Lens and shift are scene parameters, never a postprocess crop of old video."""
import bpy,json,math,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
patch={'B01':(1.40,0,0),'B03':(1.27,0,-.090),'B07':(1.05,0,-.010),'B14':(1.32,0,-.025)}
# User-supplied camera trials are based on R3, final masks must be rerun after pose solving.
# Smaller B03 gain than maximum-score trial to reduce motion magnification.
arg=O/'camera_config.json'
if arg.exists():patch={k:tuple(v) for k,v in json.loads(arg.read_text()).items()}
base={}
for k,(g,x,y) in patch.items():
 i=int(k[1:]);c=bpy.data.objects[k];sx,sy=c.data.shift_x,c.data.shift_y
 before=[];after=[]
 for f in range(cuts[i],cuts[i+1]):
  s.frame_set(f);l=c.data.lens;before.append(l);c.data.lens=l*g;c.data.keyframe_insert('lens',frame=f);after.append(l*g)
 c.data.shift_x=sx+x;c.data.shift_y=sy+y
 base[k]={'range':[cuts[i],cuts[i+1]-1],'gain':g,'shift_delta':[x,y],'old_lens_range':[min(before),max(before)],'new_lens_range':[min(after),max(after)]}
s.frame_set(1052);bpy.context.preferences.filepaths.save_version=0
s.render.filepath=str(O/'frames/f')
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-r4.blend'))
(O/'camera_patch_receipt.json').write_text(json.dumps(base,indent=2))
print('CAMERA_PATCH',base,flush=True)
