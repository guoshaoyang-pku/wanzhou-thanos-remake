import bpy,json,sys
from pathlib import Path
from mathutils import Vector as V
s=bpy.context.scene
print('DATA',[(c.name,len(c.objects)) for c in bpy.data.collections if any(k in c.name.lower() for k in ('titan','sword','blade','thanos'))])
objs=[]
for n in ('TITAN_ROOT','TITAN_SWORD_GRIP'):
    o=s.objects[n]
    for p in [o,*o.children_recursive]:
        print('OBJ',p.name,p.hide_render,p.parent and p.parent.name,[c.name for c in p.users_collection],p.library and p.library.filepath,p.animation_data and p.animation_data.action and p.animation_data.action.name,[(c.type,getattr(c,'target',None) and c.target.name) for c in p.constraints])
        objs.append(p.name)
(Path(sys.argv[-1])/'hero.json').write_text(json.dumps(objs))
def vcr(v):return tuple(round(x,4) for x in v)
for f in [1,18,32,48,70,92,106]:
    s.frame_set(f)
    for n in ['TITAN_ROOT','TITAN_SWORD_GRIP','TITAN.face','TITAN.shell.Chest','TITAN.body']:
        o=s.objects[n];m=o.matrix_world
        print('POSE',f,n,vcr(m.translation),vcr(m.to_euler()),vcr(m.to_scale()),vcr(m@(sum((V(p) for p in o.bound_box),V())/8)))
