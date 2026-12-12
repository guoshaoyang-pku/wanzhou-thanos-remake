import bpy,sys,math,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
sys.path.insert(0,str(Path(__file__).parent))
import motion as m
s=bpy.context.scene;O=s.objects
part=sys.argv[-2];mode=sys.argv[-1]
sp={'balance':[(4786,4804)],'shield':[(2238,2274),(2524,2564)],'charge':[(4664,4804)],'leap':[(4354,4459)]}

r=O[m.T];w=O[m.G]; h=m.L if part=='leap' else m.D
s.frame_set(sp[part][0][0]//2)
roots=[r,O[h],w,O[h+m.P]]
def meshes(root,i):
    out=[]
    for o in root.children_recursive:
        if o.hide_render or o.type!='MESH':continue
        if i==0 and (not o.name.startswith('TITAN.') or 'helmet' in o.name):continue
        if i==1 and o.name not in ('德蕾琪娜_mesh','林德薇恩_mesh'):continue
        if i==2 and not ('Sable' in o.name or 'Cobertor' in o.name):continue
        if i==3 and '武器_mesh' not in o.name:continue
        out.append(o)
    return out
obs=[meshes(root,i) for i,root in enumerate(roots)]
print('GRP',[[o.name for o in g][:6] for g in obs],flush=True)
def geom(g):
    vs=[];fs=[];n=0
    for o in g:
        ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ob.data
        v=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get('co',v.ravel());M=np.array(ob.matrix_world)
        vs.append(v@M[:3,:3].T+M[:3,3]);me.calc_loop_triangles()
        t=np.empty((len(me.loop_triangles),3),np.int32);me.loop_triangles.foreach_get('vertices',t.ravel());fs.append(t+n);n+=len(v)
    v=np.concatenate(vs);t=np.concatenate(fs)
    return [v,t,v.min(0),v.max(0),None]
def tree(g):
    if not g[4]:g[4]=BVHTree.FromPolygons(g[0].tolist(),g[1].tolist(),all_triangles=True)
    return g[4]
def hit(a,b):
    if (a[2]>b[3]).any() or (a[3]<b[2]).any():return 0
    return len(tree(a).overlap(tree(b)))
if not mode.startswith('base'):m.apply(s,part)
rig=O['TITAN_RIG']
b=m.bone(rig,'pelvis')
rows=[]
for a,z in sp[part]:
    prev=None
    for k in range(a,z+1):
        s.frame_set(k//2,subframe=.5*(k%2))
        W=w.matrix_world;q=W.to_quaternion();p=W.translation
        ang=round(math.degrees(2*math.acos(min(1.,abs(q.dot(prev))))),2) if prev else 0
        prev=q
        gg=[geom(g) for g in obs]
        hits=[hit(gg[i],gg[j]) for i,j in [(0,1),(0,2),(0,3),(1,2),(2,3)]]
        rows.append([k,ang,*[round(float(g[2][2]),4) for g in gg],*hits,list(rig.matrix_world@b.head),list(O[h].matrix_world.translation),list(p)])
        if k%16==0:print('CHECK',k,flush=True)
Path(part+'.'+mode+'.json').write_text(json.dumps(rows))
print('OK',part,mode,flush=True)
