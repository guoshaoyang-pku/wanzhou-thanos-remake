from mathutils import Vector as V, Quaternion as Q, Matrix as M
import bpy, math
from math import radians as R,sin,cos

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))

def axes(fwd,side):
    u=fwd.normalized()
    w=u.cross(side).normalized()
    return M((u,w.cross(u),w)).transposed().to_quaternion()


def ease(f,knots):
    for (a,x),(b,y) in zip(knots,knots[1:]):
        if f<=b:
            t=max(0,(f-a)/(b-a))
            return x+(y-x)*t*t*(3-2*t)
    return knots[-1][1]


def solve(s):
    objects=s.objects
    A=objects['林德薇恩_arm'];root=A.parent
    T=objects['TITAN_RIG']
    def point(b):return b.id_data.matrix_world@b.head
    def ori(b):return (b.id_data.matrix_world@b.matrix).to_quaternion()
    def tb(n):return next(b for b in T.pose.bones if b.name.startswith(n+'_'))
    def lb(n):return A.pose.bones[n]
    s.frame_set(2744)
    camera=s.camera
    assert camera.name.startswith('S4 ')
    socket=objects['SEG5/L wrist socket']
    fx=objects['SEG5 spinning ring / sword-local']
    arms=[lb(n) for n in ('右腕','右ひじ','右手首')]
    def arm_record(arm):
        shoulder,elbow,hand=map(point,arm)
        return (shoulder,elbow-shoulder,hand-elbow,[(ori(b),b.rotation_quaternion.copy()) for b in arm])
    r0=root.rotation_quaternion.copy()
    shoulder0=point(arms[0])-root.location
    larm=arm_record(arms)
    finger=axes(point(lb('右中指１'))-point(arms[2]),point(lb('右人指１'))-point(lb('右小指１')))
    hand_to_socket=ori(arms[2]).inverted() @ socket.matrix_world.to_quaternion() @ socket.rotation_quaternion.inverted()
    head=lb('頭')
    head_rot=ori(head)
    head_q=head.rotation_quaternion.copy()
    rec={}
    def put(obj,channel,f,value):
        bone=obj.name if isinstance(obj,bpy.types.PoseBone) else ''
        name=obj.id_data.name if bone else obj.name
        arr=rec.setdefault((name,bone,channel),[])
        if isinstance(value,Q):
            value.normalize()
            if arr and Q(arr[-1][1]).dot(value)<0:value.negate()
        arr.append([f,list(value) if isinstance(value,(V,Q)) else value])
    def orient(parts,record,ua,fa,hw,base=Q()):
        shoulder,u,v,poses=record
        up=(base@u).rotation_difference(ua)
        fore=(up@base@v).rotation_difference(fa)@up
        w=hw@(base@poses[2][0]).inverted()
        for idx,(b,delta) in enumerate(zip(parts,(up,up.inverted()@fore,fore.inverted()@w))):
            rot,local=poses[idx];rot=base@rot
            put(b,'rotation_quaternion',f,local@rot.inverted()@delta@rot)
    for stem,amount in [('人指',62),('中指',70),('薬指',68),('小指',61)]:
        for digit,k in zip('１２３',(1,1.2,.91)):
            bone=lb('右'+stem+digit)
            normal=-(finger@Z)
            axis=(point(bone)-A.matrix_world@bone.tail).cross(-normal).normalized()
            local=ori(bone).inverted()@axis
            for f in sorted(set([2685,2696,2708,2720,2732,2744,2760,2780,2798])):
                put(bone,'rotation_quaternion',f,Q(local,R(k*amount)))
    samples=sorted(set(range(2685,2799,3))|{2686,2687,2689,2691,2696,2708,2720,2724,2732,2744,2750,2751,2760,2780,2798})
    for f in samples:
        s.frame_set(f)
        t=f-2685
        beat=ease(t,[(0,.1),(5,1),(12,.56),(23,.82),(37,.62),(49,1),(64,.69),(80,.88),(110,.47)])
        sweep=ease(t,[(0,0),(19,1),(46,.76),(70,.53),(113,.42)])
        # Let the foreground elbow fall out of the read of the circular effect.
        for side in ('l','r'):
            bones=[tb(stem+'_'+side) for stem in ('upperarm','lowerarm','hand')]
            record=arm_record(bones)
            if side=='l':
                ua=V((.16+.40*beat,-.86,-.45+.33*beat))
                fa=V((-.65+.67*beat,-.80,-.77+.63*beat))
                hand_axis=point(tb('middle_01_l'))-record[0]-record[1]-record[2]
                hw=hand_axis.rotation_difference(fa)@ori(bones[-1])
            else:
                ua=V((-.45+.54*sweep,.87,-.16+.31*sweep))
                fa=V((-.85+.42*sweep,.34,.26+.24*sweep))
                mid=point(tb('middle_01_r'))-point(bones[-1])
                prop=objects['TITAN_SWORD_GRIP'].matrix_world.to_quaternion()@Y
                axis=V((.95,-.10,.31-.17*sweep))
                hw=Q(axis.normalized(),R(50))@axes(axis,fa)@axes(prop,mid).inverted()@ori(bones[-1])
            orient(bones,record,ua,fa,hw)
        # Shoulder, elbow and wrist use the same moving reference plane as the disc.
        tilt=ease(t,[(0,56),(10,69),(23,65),(46,71),(70,66),(96,62),(113,64)])
        q=Q(Y,R(tilt-8))@Q(Z,R(90))
        offset=q@r0.inverted()
        d=V((1,.27+.045*sin(t*.058),.12+.079*cos(t*.075))).normalized()
        contact=objects['TITAN_ROOT'].location + V((-.426+.049*beat,.415+.038*sin(.11*t),2.022+.059*sin(t*.070)))
        wrist=contact-d*1.32
        upper=V((.74+.30*beat,-.34,-.69+.19*beat)).normalized()
        fore=V((.61+.14*beat,-.73,.57-.24*beat)).normalized()
        hand=axes(V((.14,-.94,.46)),d)
        palm=hand@finger.inverted()@larm[3][2][0]
        neck=offset@head_rot
        put(head,'rotation_quaternion',f,head_q@neck.inverted()@Q(Y,R(-46-6*beat))@neck)
        orient(arms,larm,upper,fore,palm,offset)
        grip=hand@V((.054,0,-.021))
        root_target=wrist-grip-(upper*larm[1].length+fore*larm[2].length)-offset@shoulder0
        put(root,'location',f,root_target);put(root,'rotation_quaternion',f,q)
        roll=ease(t,[(0,-23),(18,-29),(52,-22),(76,-34),(113,-29)])
        rot=axes(-d,-Y)@Q(X,R(roll))
        put(socket,'rotation_quaternion',f,(palm@hand_to_socket).inverted()@rot)
        put(socket,'location',f,(palm@hand_to_socket).inverted()@grip-V((0,arms[2].bone.length,0)))
        put(fx,'location',f,V((-1.227,0,0)))
        put(fx,'rotation_quaternion',f,Q(Z,R(90))@Q(X,R(-17+t*17+24*beat)))
        # A single dolly with a short kick, no changes of lens or focus during the hit.
        centre=contact-V((.28,0,.04))
        az=R(-104+7*sin(t*.033))
        el=R(22+8*sin(t*.033))
        dist=4.42-.32*beat+.10*sin(t*.066)
        loc=centre+V((cos(az)*cos(el),sin(az)*cos(el),sin(el)))*dist
        view=(centre-loc).to_track_quat('-Z','Y')@Q(Z,R(-2-2*beat+3*sin(t*.07)))
        for k,val in [('location',loc),('rotation_quaternion',view),('lens',37.5),('shift_x',-.096),('shift_y',.006)]:
            put(camera,k,f,val)
    return [[*key,keys] for key,keys in rec.items()]


def fit(s,data):
    """Sweep the rim centres against the actual posed surface, including the far shoulder."""
    from mathutils.bvhtree import BVHTree
    o=s.objects
    body=[c for c in o['TITAN_ROOT'].children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render]
    ring=o['SEG5 spinning ring / sword-local']
    keys=next(row[3] for row in data if row[0]=='SB_LINDVERNE' and row[2]=='location')
    shifts=[]
    for f,value in keys:
        s.frame_set(f)
        vs=[];polys=[]
        dep=bpy.context.evaluated_depsgraph_get()
        for part in body:
            obj=part.evaluated_get(dep)
            k=len(vs)
            vs.extend(obj.matrix_world@v.co for v in obj.data.vertices)
            polys.extend(tuple(k+i for i in p.vertices) for p in obj.data.polygons)
        tree=BVHTree.FromPolygons(vs,polys)
        circle=[ring.matrix_world@V((0,.56*cos(i*math.tau/128),.56*sin(i*math.tau/128))) for i in range(128)]
        shift=-.82
        for _ in range(24):
            dist=min(tree.find_nearest(v+shift*X)[3] for v in circle)
            if abs(dist-.037)<.0006:break
            shift+=dist-.037
        assert -.82<=shift<.29, (f, shift)
        shifts.append(shift)
    for (f,v),dx in zip(keys,shifts):
        v[0]+=dx
    print('DATA sweep',round(min(shifts),4),round(max(shifts),4),flush=True)
    return data
