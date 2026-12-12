from mathutils import Vector as V,Quaternion as Q,Matrix as M
from math import cos,sin,radians as R,pi,sqrt
import bpy,math
from fall import insert,mute_ik

X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))

def axes(v,p):
    x=v.normalized(); z=x.cross(p).normalized()
    return M((x,z.cross(x),z)).transposed().to_quaternion()
def seg(t,points):
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:
            u=max(0.,(t-a)/(b-a))
            return V(x).lerp(V(y),u) if type(x)==tuple else x+(y-x)*u
    v=points[-1][1]
    return V(v) if type(v)==tuple else v
def sm(a,b,t):
    v=max(0.,min(1.,(t-a)/(b-a)))
    return v*v*(3-2*v)
def chain(hip,target,pole,l1,l2):
    dv=target-hip
    d=min(l1+l2-.0001,max(.12,dv.length))
    u=dv.normalized()
    h=(d*d+l1*l1-l2*l2)/(2*d)
    a=u*h+(pole-pole.dot(u)*u).normalized()*sqrt(max(0,l1*l1-h*h))
    return a,d*u-a

def solve(s):
    B=s.objects;T=B['TITAN_RIG'];root=B['TITAN_ROOT']
    A=B['林德薇恩_arm'];L=B['SB_LINDVERNE']
    cam=B['S4 2685 diagonal lunge']
    ring=B['SEG5 spinning ring / sword-local']
    sk=B['SEG5/L wrist socket']
    grip=B['TITAN_SWORD_GRIP']
    def bone(st):return next(b for b in T.pose.bones if b.name.startswith(st+'_'))
    def pt(b):return b.id_data.matrix_world@b.head
    def ori(b):return (b.id_data.matrix_world@b.matrix).to_quaternion()
    def put(obj,prop,v):
        b=obj.name if isinstance(obj,bpy.types.PoseBone) else ''
        name=obj.id_data.name if b else obj.name
        a=rec.setdefault((name,b,prop),[])
        if isinstance(v,Q):
            v=v.normalized()
            if a and Q(a[-1][1]).dot(v)<0:v.negate()
        a.append((f,list(v) if isinstance(v,(V,Q)) else v))
    def turn(obj,q):put(obj,'rotation_quaternion',q)
    def place(obj,v):put(obj,'location',v)
    s.frame_set(2685)
    base=root.rotation_quaternion.copy();pel=pt(bone('pelvis'));offset=pel-root.location
    # The imported legs already have IK. Capture the evaluated rotations
    # relative to each bone's actual rest transform before replacing IK.
    parts={}
    for side in 'lr':
        for st in ('thigh','calf','foot','upperarm','lowerarm','hand','middle_01'):
            b=bone(st+'_'+side)
            mat=T.convert_space(pose_bone=b,matrix=b.matrix,from_space='POSE',to_space='LOCAL')
            parts[st+side]=(b,pt(b)-pel,ori(b),mat.to_quaternion())
    spine={n:(bone(n),ori(bone(n)),bone(n).rotation_quaternion.copy()) for n in ('pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head')}
    right=parts['handr']
    origgrip=grip.matrix_world.to_quaternion()
    def pose_bone(p,previous,current):
        b,_,orientation,local=p
        turn(b,local@orientation.inverted()@previous.inverted()@current@orientation)
    def leg(side,target,pole,footq):
        a,b,c=[parts[k+side] for k in ('thigh','calf','foot')]
        h=pos+D@a[1]
        aa,bb=chain(h,target,pole,(b[1]-a[1]).length,(c[1]-b[1]).length)
        # Preserve knee articulation by tracking the sagittal plane.
        rest=axes(b[1]-a[1],c[1]-b[1])
        target=axes(aa,bb)
        q=target@rest.inverted()
        r=axes(bb,-aa)@axes(c[1]-b[1],a[1]-b[1]).inverted()
        pose_bone(a,D,q)
        pose_bone(b,q,r)
        pose_bone(c,r,footq)
    def arm(side,ua,fa,propq=None):
        a,b,c=[parts[k+side] for k in ('upperarm','lowerarm','hand')]
        q=axes(ua,fa)@axes(b[1]-a[1],c[1]-b[1]).inverted()
        r=axes(fa,-ua)@axes(c[1]-b[1],a[1]-b[1]).inverted()
        pose_bone(a,D,q)
        pose_bone(b,q,r)
        hand=parts['middle_01'+side][1]-c[1]
        w=propq@origgrip.inverted() if propq else (r@hand).rotation_difference(fa)@r
        pose_bone(c,r,w)
    def titan(t):
        back=seg(t,[(0,6),(5,13),(11,14),(18,12),(25,14),(30,19),(35,27),(38,36),(41,50),(44,70),(46,88),(47,97),(48,98),(51,94),(54,97.5),(58,96.5),(65,97),(113,97)])
        yaw=seg(t,[(0,0),(14,-3),(28,2),(38,6),(47,7),(57,5)])
        v=seg(t,[(0,(1.362,.487,1.401)),(5,(1.432,.49,1.373)),(12,(1.451,.494,1.353)),(21,(1.472,.49,1.364)),(28,(1.54,.48,1.354)),(33,(1.63,.47,1.317)),(37,(1.77,.455,1.19)),(40,(1.91,.442,1.033)),(43,(2.08,.413,.796)),(46,(2.245,.399,.506)),(47,(2.30,.4,.405)),(48,(2.34,.4,.346)),(51,(2.42,.41,.375)),(55,(2.45,.416,.342)),(61,(2.46,.416,.342))])
        v.z+=.102*sm(43,47,t)
        return v,Q(Z,R(yaw))@Q(Y,R(back))
    def key_titan(t):
        place(root,pos-D@offset)
        turn(root,D@base)
        for n,(b,o,q) in spine.items():
            if n=='head' or n=='neck_01':
                toss=seg(t,[(0,-1),(10,6),(20,-3),(31,-8),(38,-13),(45,-8),(47,0),(50,-10),(56,-4),(63,15),(113,16)])
                glance=seg(t,[(0,1),(29,4),(43,8),(48,18),(57,23),(113,25)])
                q=q@o.inverted()@Q(Y,R(toss*.48))@Q(Z,R(glance*.5))@o
            turn(b,q)
        # The lead sole stays planted through the early recoil. The second
        # knee folds later. Both heels slide, the toes lift, then settle.
        for side in 'lr':
            lead=side=='l'
            u=sm(32 if lead else 35,55 if lead else 59,t)
            v=sm(47,62,t)
            start=V((.871,-.274,.221)) if lead else V((1.57,.274,.221))
            end=V((.99,-.063,.234)) if lead else V((.98,.847,.232))
            ankle=start.lerp(end,u)
            if not lead:ankle+=V((.19,.27,.047))*sm(16,29,t)*(1-sm(30,50,t))
            lift=seg(t,[(0,0),(36,0),(42,.02),(46,.091),(49,.147),(53,.05),(55,0),(58,.017),(63,0)])*(1 if lead else 1.6)
            ankle.z+=lift
            pole=Q(Y,R(85*sm(24,54,t)))@V((-1,-.47 if lead else .34,0))
            pitch=seg(t,[(0,0),(35,0),(42,14),(48,62),(52,85),(58,73),(65,79)])
            fq=Q(X,R((26 if lead else -28)*u))@Q(Y,R(pitch))
            leg(side,ankle,pole,fq)
        left=seg(t,[(0,(.26,-.87,-.39)),(15,(.02,-1,-.02)),(31,(-.15,-1,.1)),(39,(-.25,-.86,.09)),(46,(-.46,-.8,.1)),(50,(-.48,-.74,.03)),(55,(-.48,-.78,-.08))])
        lf=seg(t,[(0,(-.42,-.85,-.57)),(13,(-.63,-.63,.19)),(27,(-.4,-.25,.92)),(34,(-.46,-.34,.82)),(40,(-.72,-.36,.62)),(47,(-.89,-.25,.29)),(52,(-.97,-.18,-.13)),(57,(-.98,-.09,-.29)),(60,(-.95,-.15,-.265))])
        arm('l',left,lf)
        ru=seg(t,[(0,(-.38,.93,-.16)),(15,(-.29,.94,.11)),(29,(-.21,.97,.16)),(38,(.11,.89,.14)),(46,(.32,.9,.15)),(52,(.44,.97,-.1)),(57,(.35,.97,-.15))])
        rf=seg(t,[(0,(-.86,.44,.29)),(14,(-.76,.6,.4)),(30,(-.69,.66,.19)),(38,(-.52,.86,.1)),(46,(-.33,.95,.08)),(52,(-.29,.95,-.28)),(57,(-.43,.95,-.367))])
        v=seg(t,[(0,(.96,-.08,.18)),(18,(.97,.06,.02)),(30,(1,.09,-.08)),(40,(1,.1,.05)),(48,(1,.08,.035)),(53,(1,.11,.006)),(57,(1,.12,0))])
        q=axes(v,-Z)@Q(Z,R(-90))
        q=Q(v.normalized(),R(57*sm(36,56,t)))@origgrip.slerp(q,sm(0,47,t))
        arm('r',ru,rf,q)
    mute_ik(s)
    rec={}
    for f in range(2685,2799):
        t=f-2685
        pos,D=titan(t)
        key_titan(t)
    close=[[*key,val] for key,val in rec.items()]
    rec={}
    rotation=Q(Z,R(141))
    p0,D0=titan(113)
    pos,D=V((1.34,14.49,p0.z)),rotation@D0
    for f in [2799,2887]:
        t=113
        # Copy every FK channel, changing only the layout of the second camera.
        place(root,pos-D@offset);turn(root,D@base)
        for n,b,p,keys in close:
            if b:turn(T.pose.bones[b],Q(keys[-1][1]))
    far=[[*k,v] for k,v in rec.items()]
    insert(s,close)
    insert(s,far)
    close+=follow(s,titan)
    insert(s,close)
    close+=brace(s)
    return {'close':close,'far':far}

def follow(s,titan):
    from mathutils.bvhtree import BVHTree
    o=s.objects; L=o['SB_LINDVERNE'];A=o['林德薇恩_arm'];T=o['TITAN_RIG'];root=o['TITAN_ROOT']
    cam=o['S4 2685 diagonal lunge'];ring=o['SEG5 spinning ring / sword-local'];sk=o['SEG5/L wrist socket'];prop=o['SB_LINDVERNE_PROP']
    body=[c for c in root.children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render]
    rec={}
    def put(obj,prop,v):
        b=obj.name if isinstance(obj,bpy.types.PoseBone) else ''
        n=obj.id_data.name if b else obj.name
        a=rec.setdefault((n,b,prop),[])
        if isinstance(v,Q):
            v=v.normalized()
            if a and Q(a[-1][1]).dot(v)<0:v.negate()
        a.append((f,list(v) if isinstance(v,(V,Q)) else v))
    for f in range(2685,2799):
        s.frame_set(f)
        t=f-2685
        P,D=titan(t)
        u=sm(26,49,t); land=sm(40,61,t); adjust=sm(52,100,t)
        front=(D@V((-1,0,0))).normalized()
        chest=next(b for b in T.pose.bones if b.name.startswith('spine_04_'))
        core=T.matrix_world@chest.head
        travel=seg(t,[(0,.13),(16,.20),(27,.12),(36,.155),(43,.22),(47,.245),(52,.09),(60,.15),(73,.125),(85,.168),(100,.131),(113,.15)])
        aim=core+(travel-.27*u)*(D@Z) -Y*(.045+.23*u)
        axis=(front*.99-Y*(.21*u)).normalized()
        # Keep the ring's local motor untouched; steer the held assembly at
        # the wrist, then lower the flight path to a braced landing.
        yaw=R(34*u+2*adjust)
        motion=Q(Z,yaw)@Q(Y,R(-16*u-9*land-6*adjust))
        tilt=Q(Z,yaw)@Q(Y,R(8*u-8*land))
        palm=A.pose.bones['右手首']
        hp=A.matrix_world@palm.head
        rp=ring.matrix_world.translation
        hworld=(A.matrix_world@palm.matrix).to_quaternion()
        tilt=tilt@Q((rp-hp).normalized(),R(-54*sm(25,52,t)))
        dep=bpy.context.evaluated_depsgraph_get()
        points=[];faces=[]
        for part in body:
            ob=part.evaluated_get(dep);off=len(points)
            points.extend(ob.matrix_world@v.co for v in ob.data.vertices)
            faces.extend(tuple(off+i for i in p.vertices) for p in ob.data.polygons)
        tree=BVHTree.FromPolygons(points,faces)
        ringq=tilt@ring.matrix_world.to_quaternion()
        circle=[ringq@V((0,.56*cos(i*math.tau/120),.56*sin(i*math.tau/120))) for i in range(120)]
        dist=1.45
        for _ in range(30):
            centre=aim+axis*dist
            sep=min(tree.find_nearest(centre+v)[3] for v in circle)
            if abs(sep-.045)<.0005:break
            dist-=sep-.045
        # Pivot the whole body around the wrist so the boots reach
        # the floor without disturbing the wheel's contact plane.
        newhand=centre-tilt@(rp-hp)
        if t>=45:
            m=o['林德薇恩_mesh'].evaluated_get(dep)
            world=m.matrix_world
            candidates=[world@v.co-hp for v in m.data.vertices if (world@v.co).z<L.location.z+.36]
            up=Q(Z,yaw)@Y
            def floor(diff):
                q=Q(up,diff)@motion
                v=q.inverted()@Z
                return newhand.z+min(v.dot(p) for p in candidates)
            low,high=R(-21),R(27)
            for k in range(15):
                mid=(low+high)*.5
                if floor(mid)>.004:high=mid
                else:low=mid
            motion=Q(up,mid*sm(46,58,t))@motion
        put(palm,'rotation_quaternion',palm.rotation_quaternion@hworld.inverted()@motion.inverted()@tilt@hworld)
        put(L,'rotation_quaternion',motion@L.rotation_quaternion)
        loc=newhand-motion@(hp-L.location)
        put(L,'location',loc)
        # Widen through the collapse and keep the foreshortened body visible.
        target=(centre+core)*.5
        target+=V((-.62+.07*u,-.16-.12*u,-.22+.11*u))
        az=R(-106-5*sm(0,32,t)+26*u+4*adjust)
        el=R(18+6*sm(0,33,t)+19*u+3*adjust)
        dist=4.52+.48*sm(20,46,t)+.19*land-.45*adjust
        camera=target+dist*V((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
        bank=seg(t,[(0,-8),(29,-4),(43,2),(47,4),(49,.5),(54,1.9),(66,1.0),(113,1.8)])
        view=(target-camera).to_track_quat('-Z','Y')@Q(Z,R(bank))
        for k,v in [('location',camera),('rotation_quaternion',view),('lens',37.0),('shift_x',0.),('shift_y',.0)]:
            put(cam,k,v)
        if t%10==0 or 44<=t<=50:print('DATA f',f,'L',list(round(x,2) for x in loc),'C',list(round(x,2) for x in centre),round(sep,4),flush=True)
    return [[*k,v] for k,v in rec.items()]


def brace(s):
    # Lock the boot anchors at the end of the jump and let the existing
    # MMD leg chains flex to accommodate the changing upper-body pose.
    A=s.objects['林德薇恩_arm']
    out=[]
    for side in ('左','右'):
        b=A.pose.bones[side+'足ＩＫ']
        keys=[]
        s.frame_set(2758)
        pin=A.matrix_world@b.head+V((.205,.103,0.))
        for f in range(2737,2799):
            s.frame_set(f)
            u=sm(2737,2745,f)
            at=A.matrix_world@b.head
            off=pin-at
            off.z=pin.z-at.z
            to_local=(A.matrix_world@b.matrix@b.matrix_basis.inverted()).to_3x3().inverted()
            keys.append([f,list(b.location+u*(to_local@off))])
        out.append([A.name,b.name,'location',keys])
    return out
