import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector as V
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here/'r4'))
import motion as m
s=bpy.context.scene;m.apply(s,'lock');O=s.objects
results=[]
for k in range(1214,1331):
 s.frame_set(k//2,subframe=k%2*.5)
 o=O['武器_mesh'].evaluated_get(bpy.context.evaluated_depsgraph_get())
 actual=o.matrix_world@o.data.vertices[348].co
 expected=O[m.G].matrix_world@V((-.01727104187,-.6200000048,0))
 results.append([k,(actual-expected).length])
print('GAPS',max(r[1] for r in results),sum(r[1]>.01 for r in results))
(here/'lock.contact.json').write_text(json.dumps(results))
