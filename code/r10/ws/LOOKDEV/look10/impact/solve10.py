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
        # Two opposed impulses, a compressed pause, then a brief loss of support.
        back=seg(t,[(0,8),(2,15),(4,18.5),(7,16),(11,14),(16,5),(18,2),(20,3),(24,7),(26,6),(31,4),(34,1),(37,1.6),(39,3),(40,9),(41,18),(42,26),(44,41),(46,55),(48,71),(49,80),(50,89),(51,98),(52,97),(54,93),(56,95),(58,97.5),(62,96),(68,97),(113,97)])
        yaw=seg(t,[(0,-1),(4,-6),(13,-3),(19,4),(25,2),(33,6),(39,7),(43,2),(50,7),(58,5)])
        v=seg(t,[(0,(1.37,.487,1.401)),(3,(1.5,.49,1.372)),(5,(1.55,.494,1.325)),(12,(1.52,.49,1.322)),(18,(1.345,.46,1.275)),(24,(1.404,.455,1.297)),(33,(1.297,.459,1.228)),(37,(1.28,.455,1.21)),(39,(1.286,.455,1.207)),(41,(1.365,.455,1.255)),(43,(1.55,.455,1.283)),(45,(1.73,.448,1.20)),(47,(1.917,.44,1.036)),(49,(2.098,.427,.811)),(50,(2.185,.409,.648)),(51,(2.27,.4,.448)),(52,(2.321,.4,.451)),(54,(2.40,.41,.532)),(56,(2.43,.416,.51)),(58,(2.45,.416,.444)),(61,(2.46,.416,.455)),(65,(2.46,.416,.444))])
        return v,Q(Z,R(yaw))@Q(Y,R(back))
    def key_titan(t):
        place(root,pos-D@offset)
        turn(root,D@base)
        clock=t
        for n,(b,o,q) in spine.items():
            if n=='head' or n=='neck_01':
                toss=seg(t,[(0,1),(2,-5),(5,13),(9,2),(16,-8),(19,-11),(24,-4),(30,-9),(39,-10),(42,-19),(45,7),(47,3),(50,-9),(51,-1),(53,-12),(58,-3),(64,15),(113,16)])
                glance=seg(t,[(0,1),(17,6),(29,4),(39,2),(45,8),(51,18),(60,23),(113,25)])
                q=q@o.inverted()@Q(Y,R(toss*.48))@Q(Z,R(glance*.5))@o
            turn(b,q)
        # The lead sole stays planted through the early recoil. The second
        # knee folds later. Both heels slide, the toes lift, then settle.
        t=seg(clock,[(0,0),(10,10),(26,15),(34,22),(40,29),(43,34),(48,43),(51,48),(54,50),(59,55),(63,60),(70,70),(113,113)])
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
        left=seg(clock,[(0,(.26,-.87,-.39)),(5,(.34,-1,-.12)),(12,(.22,-.91,.07)),(18,(-.39,-.71,-.28)),(24,(-.33,-.74,-.31)),(32,(-.46,-.64,-.33)),(39,(-.52,-.6,-.29)),(44,(-.31,-.9,.25)),(49,(-.16,-.9,.2)),(54,(-.45,-.78,-.03)),(59,(-.48,-.78,-.08))])
        lf=seg(clock,[(0,(-.42,-.85,-.57)),(6,(-.63,-.63,.19)),(12,(-.55,-.24,.64)),(18,(-.85,.42,.62)),(25,(-.78,.45,.61)),(32,(-.91,.52,.46)),(39,(-.82,.54,.54)),(43,(-.85,-.1,.69)),(48,(-.4,-.53,.76)),(51,(-.82,-.48,.4)),(54,(-.98,-.27,.1)),(58,(-.95,-.12,-.19)),(60,(-.97,-.16,-.095)),(64,(-.95,-.15,-.265))])
        arm('l',left,lf)
        t=seg(clock,[(0,0),(6,13),(15,17),(22,24),(37,20),(39,20),(44,32),(48,39),(51,45),(55,52),(61,57),(113,113)])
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
    contacts=[]
    close+=follow(s,titan,contacts)
    insert(s,close)
    close+=brace(s)
    return {'close':close,'far':far,'contacts':contacts}

def follow(s,titan,contacts):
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
        u=sm(38,52,t); land=sm(44,65,t); adjust=sm(56,101,t)
        front=(D@V((-1,0,0))).normalized()
        chest=next(b for b in T.pose.bones if b.name.startswith('spine_04_'))
        core=T.matrix_world@chest.head
        travel=seg(t,[(0,.14),(4,.205),(8,.16),(14,.13),(18,.048),(24,.103),(32,.07),(37,.045),(39,.038),(41,.14),(46,.208),(50,.24),(52,.255),(55,.08),(61,.16),(73,.125),(85,.168),(100,.131),(113,.15)])
        aim=core+(travel-.27*u)*(D@Z) -Y*(.045+.23*u+.085*sm(62,108,t))
        axis=(front*.99-Y*(.21*u)).normalized()
        # Keep the ring's local motor untouched; steer the held assembly at
        # the wrist, then lower the flight path to a braced landing.
        yaw=R(34*u+2*adjust)
        load=seg(t,[(0,1),(5,-5),(11,1),(17,10),(23,3),(29,8),(37,15),(39,14),(42,-8),(45,-10),(50,0)])
        motion=Q(Z,yaw)@Q(Y,R(load-16*u-9*land-6*adjust))
        tilt=Q(Z,yaw)@Q(Y,R(8*u-8*land))
        palm=A.pose.bones['右手首']
        hp=A.matrix_world@palm.head
        rp=ring.matrix_world.translation
        hworld=(A.matrix_world@palm.matrix).to_quaternion()
        tilt=tilt@Q((rp-hp).normalized(),R(-54*sm(35,54,t)+18*sm(68,107,t)))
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
        centre+=axis*(.14*sm(87,113,t))
        contact=min(circle,key=lambda v:tree.find_nearest(centre+v)[3])
        contacts.append(list(centre+contact))
        # Pivot the whole body around the wrist so the boots reach
        # the floor without disturbing the wheel's contact plane.
        newhand=centre-tilt@(rp-hp)
        if t>=49:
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
            motion=Q(up,mid*sm(48,56,t))@motion
        # Fold the elbow during the counterpush while the wrist stays
        # locked to the moving socket. Extend sharply on the release.
        upper,elbow=[A.pose.bones[n] for n in ('右腕','右ひじ')]
        base=A.matrix_world@upper.head
        uvec=A.matrix_world@elbow.head-base
        vvec=hp-base-uvec
        fold=seg(t,[(0,5),(3,-9),(9,-4),(12,1),(18,23),(21,22),(24,11),(28,17),(34,31),(38,37),(39,34),(41,8),(43,-13),(46,-9),(49,0),(51,1),(53,9),(55,0),(60,0)])
        axis=uvec.cross(vvec).normalized()
        shoulder_rot=Q(axis,R(-fold*.47))
        fore_rot=Q(axis,R(fold*.53))
        hp=base+shoulder_rot@uvec+fore_rot@vvec
        for part,delta in [(upper,shoulder_rot),(elbow,shoulder_rot.inverted()@fore_rot)]:
            basis=(A.matrix_world@part.matrix).to_quaternion()
            put(part,'rotation_quaternion',part.rotation_quaternion@basis.inverted()@delta@basis)
        put(palm,'rotation_quaternion',palm.rotation_quaternion@hworld.inverted()@fore_rot.inverted()@motion.inverted()@tilt@hworld)
        put(L,'rotation_quaternion',motion@L.rotation_quaternion)
        loc=newhand-motion@(hp-L.location)
        put(L,'location',loc)
        # Widen through the collapse and keep the foreshortened body visible.
        # Keep a stable reference point during the hold. Delay the dolly so
        # it does not cancel out the change in speed at the point of release.
        target=(centre+core)*.5 + V((-.62+.04*u,-.16-.12*u,-.22+.11*u))
        pivot=V((.255,.38,1.915))
        first=pivot.lerp(target,.34)
        target=first.lerp(target,sm(38,55,t))
        target+=V((seg(t,[(0,0),(38,0),(42,-.17),(47,-.10),(50,.02),(54,.04),(59,0)]),0,seg(t,[(0,0),(38,0),(48,.025),(51,.106),(52,-.034),(54,.002),(56,0)])))
        az=R(-105-5*sm(0,34,t)+25*sm(34,56,t)+4*adjust)
        el=R(13+4*sm(0,34,t)+25*sm(35,57,t)+4*adjust)
        dist=4.87-.40*sm(3,38,t)+.99*sm(36,54,t)-.66*adjust
        camera=target+dist*V((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
        bank=seg(t,[(0,-6),(4,-7.2),(12,-6.4),(38,-4.3),(41,-3.5),(49,1.7),(51,3.35),(52,1.3),(55,2),(67,1.0),(113,1.8)])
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
        # A staggered stance. Keep one foot down while the trailing toe
        # takes up the remaining distance as the torso comes back up.
        pin+=V((.183,-.046,0)) if side=='右' else V((-.018,.025,0))
        for f in range(2741,2799):
            s.frame_set(f)
            u=sm(2741,2748,f)
            at=A.matrix_world@b.head
            off=pin-at
            step=sm(2772,2788,f)
            if side=='左':
                off+=V((.295*step,.024*step,.105*sin(math.pi*step)))
            off.z-=.012*sm(2777,2796,f)
            to_local=(A.matrix_world@b.matrix@b.matrix_basis.inverted()).to_3x3().inverted()
            keys.append([f,list(b.location+u*(to_local@off))])
        out.append([A.name,b.name,'location',keys])
    return out
