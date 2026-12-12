import bpy, math
from math import sin,cos,pi
from mathutils import Vector as V, Quaternion as Q, Matrix as M
from mathutils.bvhtree import BVHTree

def ease(t):
    x=min(1,max(0,t))
    return x*x*(3-2*x)

def solve(s):
    X=V((1,0,0))
    o=s.objects;gr=o['TITAN_SWORD_GRIP']
    blades=[c for c in gr.children_recursive if c.type=='MESH' and c.name.startswith('Line')]
    fx=o['SEG5 spinning ring / sword-local'];lr=o['SB_LINDVERNE']
    results={}
    def put(ob,key,v):
        name=ob.id_data.name+'::'+ob.name if isinstance(ob,bpy.types.PoseBone) else ob.name
        keys=results.setdefault((name,key),[])
        if isinstance(v,Q):
            v.normalize()
            if keys and Q(keys[-1][1]).dot(v)<0:v.negate()
        keys.append([f,list(v) if isinstance(v,(V,Q)) else v])
    Z=V((0,0,1))
    def axes(fwd,side):
        u=fwd.normalized()
        w=u.cross(side).normalized()
        return M((u,w.cross(u),w)).transposed().to_quaternion()
    def ori(b):return (b.id_data.matrix_world@b.matrix).to_quaternion()
    def pt(b):return b.id_data.matrix_world@b.head
    def move(b,delta):
        b.rotation_mode='QUATERNION'
        b.rotation_quaternion=b.rotation_quaternion@ori(b).inverted()@delta@ori(b)
        put(b,'rotation_quaternion',b.rotation_quaternion.copy())
    T=o['TITAN_RIG'];L=o['林德薇恩_arm'];sk=o['SEG5/L wrist socket']
    up,lo,th=[next(b for b in T.pose.bones if b.name.startswith(stem+'_r_')) for stem in ('upperarm','lowerarm','hand')]
    arm,el,h=[L.pose.bones[n] for n in ('右腕','右ひじ','右手首')]
    s.frame_set(2542)
    neutral=th.rotation_quaternion.copy()
    def b(n):return L.pose.bones['右'+n]
    s.frame_set(2560)
    socket_basis=ori(h).inverted()@sk.matrix_world.to_quaternion()@sk.rotation_quaternion.normalized().inverted()
    fing=axes(pt(b('中指１'))-pt(h),pt(b('人指１'))-pt(b('小指１')))
    orient=ori(h).inverted()@fing
    for stem,amount in [('人指',62),('中指',70),('薬指',68),('小指',61)]:
        for digit,k in zip('１２３',(1,1.2,.91)):
            bone=b(stem+digit)
            axis=(pt(bone)-L.matrix_world@bone.tail).cross(fing@Z).normalized()
            local=ori(bone).inverted()@axis
            for f in (2536,2542,2604,2605,2684):
                put(bone,'rotation_quaternion',Q(local,math.radians(k*amount)))
    upper_rest=up.rotation_quaternion.copy()
    lower_rest=lo.rotation_quaternion.copy()
    for f in range(2536,2685):
        up.rotation_quaternion=upper_rest
        lo.rotation_quaternion=lower_rest
        s.frame_set(f)
        t=f-2536
        # Keep both actors on their existing feet and make space in the right arm.
        delta=pt(lo)-pt(up)
        offset=delta.rotation_difference(delta-X*(.154+.027*cos(t*.122)))
        move(up,offset)
        move(lo,offset.inverted())
        if f<2542:
            th.rotation_quaternion=neutral
            put(th,'rotation_quaternion',neutral.copy())
        else:put(th,'rotation_quaternion',th.rotation_quaternion.copy())
        # The former wrist socket took a full spin at 2672. Express this grip
        # in the palm basis so the fingers and prop share a single reference.
        beat=ease(t/10)*(.65+.35*sin(t*.17))
        da=V((.86,-.44,-.28+.17*beat))
        df=V((.72,.39,.49+.21*beat))
        shoulder=(pt(el)-pt(arm)).rotation_difference(da)
        fore=(shoulder@(pt(h)-pt(el))).rotation_difference(df)@shoulder
        move(arm,shoulder);move(el,shoulder.inverted()@fore)
        aim=V((1,.34+.04*sin(t*.06),.57+.04*cos(t*.15))).normalized()
        palm=axes(V((.42,.81,.26)),aim)
        hw=palm@orient.inverted()
        move(h,fore.inverted()@hw@ori(h).inverted())
        parent=hw@socket_basis
        rot=axes(-aim,V((0,-1,0)))@Q(X,math.radians(-7+8*sin(t*.061)-16*ease((t-120)/26)))
        sk.rotation_quaternion=parent.inverted()@rot
        sk.location=parent.inverted()@(palm@V((.054,0,-.021)))-V((0,h.bone.length,0))
        put(sk,'rotation_quaternion',sk.rotation_quaternion.copy())
        put(sk,'location',sk.location.copy())
        fx.location=V((-1.227,0,0))
        put(fx,'location',fx.location.copy())
        dep=bpy.context.evaluated_depsgraph_get()
        vs=[];faces=[]
        for c in blades:
            ob=c.evaluated_get(dep);k=len(vs)
            vs.extend(ob.matrix_world@v.co for v in ob.data.vertices)
            faces.extend(tuple(i+k for i in p.vertices) for p in ob.data.polygons)
        tree=BVHTree.FromPolygons(vs,faces)
        t=f-2536
        b=ease((f-2596)/24)
        # Local Y is the thin direction of the blade. Preserve the XZ plane
        # as the socket moves by aligning the spin axis once in local space.
        local_disc=Q(Z,pi/2)@Q(X,math.radians(16*t+8*sin(t*.22)))
        q=fx.parent.matrix_world.to_quaternion()@local_disc
        centre=fx.matrix_world.translation
        offsets=[q@V((0,.56*cos(i*pi/80),.56*sin(i*pi/80))) for i in range(160)]
        dx=-1.65
        for k in range(22):
            gap=min(tree.find_nearest(centre+off+X*dx)[3] for off in offsets)
            if gap<.03835:break
            dx+=gap-.038
        if f<2542:dx-=.53*(1-ease(t/6))
        if f%8==0 or f<=2546:print('DATA fit',f,list(map(lambda x:round(x,3),centre)),round(dx,3),round(gap,4),flush=True)
        put(lr,'location',lr.location+dx*X)
        put(fx,'rotation_quaternion',local_disc)
        cam=s.camera
        pull=.16+.33*ease((t-3)/7)-.13*ease((t-14)/6)+.49*b
        put(cam,'location',cam.location+X*((.68-.12*b)*dx)+(cam.matrix_world.to_quaternion()@V((0,0,pull))))
    return [[*key,keys] for key,keys in results.items()]
