"""Body-space audit at 60 Hz. Approximate mass centres from rig landmarks.
Never compare world positions across different shot layouts."""
from pathlib import Path
import bpy,sys,math,json,numpy as np
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).parent))
import motion as m
s=bpy.context.scene; O=s.objects
part,mode=sys.argv[-2:]
tag,a,z={'run':('SEG1',726,809),'lock':('CLASH',1200,1350),'block':('SHIELD',2030,2176),'tumble':('SEG4',4806,4894),'skid':('SEG4',4626,4804),'cross':('SEG3',2768,2814),'brace':('SEG4',3860,3920),'rebound':('SEG2',1592,1664),'rise':('SEG4',4920,4982)}[part]
s.frame_set(a//2)
if mode!='base':m.apply(s,'balance' if part=='skid' else part)
rig=O['TITAN_RIG']
def pos(n):
    return rig.matrix_world@m.bone(rig,n).head
# Relative weights are a design approximation of the costumed body.
weights={'pelvis':.285,'spine_03':.26,'head':.085}
for side in ('l','r'):
    weights.update({p+'_'+side:w for p,w in [('upperarm',.028),('lowerarm',.022),('hand',.015),('calf',.08),('foot',.04)]})
assert abs(sum(weights.values())-1)<1e-5
groups=[[o for o in O[m.T].children_recursive if o.type=='MESH' and 'helmet' not in o.name and o.name.startswith('TITAN.') and not o.hide_render],[o for o in O[m.G].children_recursive if o.type=='MESH' and not o.hide_render]]
def floor(oo):
    dg=bpy.context.evaluated_depsgraph_get();zs=[]
    for o in oo:
        e=o.evaluated_get(dg);me=e.data
        if not len(me.vertices):continue
        v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel());line=np.asarray(e.matrix_world)[2]
        zs.append(float((v@line[:3]).min()+line[3]))
    return min(zs,default=None)
out=[];pq=None
for k in range(a,z+1):
    s.frame_set(k//2,subframe=k%2*.5)
    x=sum((pos(b)*w for b,w in weights.items()),V())
    w=O[m.G].matrix_world;q=w.to_quaternion()
    out.append(dict(k=k,center=list(x),root=list(O[m.T].matrix_world.translation),floor=[floor(g) for g in groups],feet=[list(pos('foot_'+side)) for side in 'lr'],head=list(pos('head')),hands=[list(pos('hand_'+side)) for side in 'lr'],angle=round(math.degrees(2*math.acos(min(1.,abs(q.dot(pq))))),3) if pq else 0,attachment=list(w.translation)))
    pq=q
Path(part+'.'+mode+'.json').write_text(json.dumps(out))
print('OK',part,mode,flush=True)
