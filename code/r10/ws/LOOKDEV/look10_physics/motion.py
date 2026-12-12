"""Per-shot edits in memory only. Input in Blender frames (30 Hz)."""
import math, bpy
from mathutils import Vector as V, Quaternion as Q
from math import sin,cos,pi,exp,radians
T='TITAN_ROOT'; D='SB_DRACAENE'; L='SB_LINDVERNE'; E='SB_ELDREDA'
P='_PROP'; G='TITAN_SWORD_GRIP'
O=bpy.data.objects

def channels(o,path):
    return sorted((c for c in o.animation_data.action.fcurves if c.data_path==path),key=lambda c:c.array_index)
def read(cs,f):
    return [c.evaluate(f) for c in cs]
def write(cs,data):
    assert cs and len(cs)==len(next(iter(data.values())))
    for i,c in enumerate(cs):
        keys=c.keyframe_points
        for f,vec in data.items():
            k=keys.insert(f,vec[i],options={'FAST'})
            k.interpolation='LINEAR'
        c.update()
def translate(names,offsets):
    for name in names:
        o=O[name]; assert o.parent is None
        cs=channels(o,'location')
        write(cs,{f:V(read(cs,f))+d for f,d in offsets.items()})
def smooth(u):
    u=max(0.,min(1.,u));return u*u*(3-2*u)
def pulse(f,a,b,c):
    return smooth((f-a)/(b-a))*smooth((c-f)/(c-b))
def weighted(f,points):
    return sum(k*pulse(f,a,b,c) for a,b,c,k in points)
def bone(o,prefix):
    return next(b for b in o.pose.bones if b.name.startswith(prefix+'_') or b.name==prefix)
def turn(o,prefix,axis,deg):
    b=bone(o,prefix)
    cs=channels(o,b.path_from_id('rotation_quaternion'))
    if len(cs)!=4:return
    write(cs,{f:Q(read(cs,f)).normalized()@Q(V(axis),radians(v)) for f,v in deg.items()})
def neck(deg):
    o=O['TITAN_RIG']
    for name,k in [('neck_01',.46),('head',.54)]:
        turn(o,name,(1,0,0),{f:v*k for f,v in deg.items()})
def interpolate(o,a,b,paths):
    # Only the channels listed are retouched. Keep both endpoint poses.
    for p in paths:
        cs=channels(o,p)
        if not cs:continue
        quat=p.endswith('rotation_quaternion')
        cast=Q if quat else V
        A=cast(read(cs,a));B=cast(read(cs,b))
        if quat:A.normalize();B.normalize()
        data={}
        for tick in range(int(2*a),int(2*b+1)):
            f=tick*.5; t=(f-a)/(b-a)
            t=.55*t+.45*smooth(t)
            data[f]=A.slerp(B,t) if quat else A.lerp(B,t)
        write(cs,data)

def leap():
    # Playback is dilated. A ballistic arc takes 0.977 physical seconds
    # over 1.6 seconds of screen time, with the same take-off and landing cuts.
    cs=channels(O[L],'location');z0=cs[2].evaluate(2177);z1=cs[2].evaluate(2225)
    dz={}
    for k in range(4354,4451):
        f=k/2;t=(f-2177)/48
        z=z0*(1-t)+z1*t+4*1.17*t*(1-t)
        dz[f]=V((-.12*pulse(f,2199,2205,2212),0,z-cs[2].evaluate(f)))
    translate([L],dz)
    # Angle the leading arm on settling to keep the attachment off the floor.
    tilt={}
    s=bpy.context.scene
    for k in range(4440,4461):
        s.frame_set(k//2,subframe=k%2*.5)
        rig=O['林德薇恩_arm']; b=bone(rig,'右腕')
        A=rig.matrix_world@b.matrix
        lever=O[L+P].matrix_world.translation-A.translation
        ax=lever.cross(V((0,0,1))).normalized()
        tilt[k*.5]=b.rotation_quaternion.copy()@Q(A.to_quaternion().inverted()@ax,radians(13*smooth((k-4440)/12)))
    write(channels(rig,b.path_from_id('rotation_quaternion')),tilt)
    # The streaks were baked in world space, seven vertices per time slice.
    for i,a in enumerate([2160,2168,2176,2183,2192,2214]):
        obj=O.get('FX4 C08 arc '+str(i))
        if obj and i>=2:
            for v in obj.data.vertices:v.co+=dz.get(a+v.index//7,V())
    for o in list(O):
        if not o.name.startswith('FX4 C08 ') or o.parent:continue
        for label,f in [('hit 1 ',2179),('hit 2 ',2186),('hit 3 ',2199),('burst ',2221)]:
            if label in o.name:o.delta_location+=dz[f]
    neck({f:weighted(f,[(2184,2188,2195,-3),(2198,2202,2209,5),(2220,2224,2230,5)]) for f in range(2184,2231)})

def charge():
    # Change of pace across an authored slow-motion hold, followed by launch.
    # One offset up to release keeps both surfaces in registration.
    u=V((1,.85,0)).normalized()
    charge={}
    for k in range(4664,4805):
        f=k/2
        if f<=2393:
            old=.33*(f-2332)/62
            move=.125*smooth((f-2332)/6)+.062*smooth((f-2341)/13)+.095*smooth((f-2362)/10)+.048*smooth((f-2381)/12)
            move+=weighted(f,[(2333,2337,2343,.035),(2348,2354,2362,.016),(2375,2384,2393,-.023)])
            delta=move-old
        else:
            # No discontinuous jump in horizontal speed. Decompress over 5 frames.
            x=f-2394
            old=max(x,0)*.9925-.0925*max(0,x-4)
            new=.0053*max(0,-x)+.058*max(0,x)+.075*max(0,x)**2-.075*max(0,x-5.4)**2
            delta=new-old
        rise=.123*smooth((f-2329)/3)+.249*pulse(f,2392,2394,2396)
        charge[f]=u*delta+V((0,0,rise))
    for k in range(4658,4664):charge[k/2]=V((0,0,.123*smooth((k/2-2329)/3)))
    # Ensure temporally continuous quaternion signs across the release.
    for obj in [O[T],O['TITAN_RIG'],O[G],O[D],O[D+P],O['德蕾琪娜_arm']]:
        for c in list(obj.animation_data.action.fcurves):
            if c.array_index or not c.data_path.endswith('rotation_quaternion'):continue
            cs=channels(obj,c.data_path)
            q=[Q(read(cs,f)) for f in range(2392,2403)]
            if all(a.dot(b)>=0 for a,b in zip(q,q[1:])):continue
            for i in range(1,len(q)):q[i].make_compatible(q[i-1])
            write(cs,dict(enumerate(q,2392)))
    translate([T],charge)
    # At release the two silhouettes must stop accelerating together.
    translate([D],{f:d-u*(.039*max(f-2394,0)**2+.0015*smooth((f-2330)/2)+.024*pulse(f,2393,2393.5,2394.5)) for f,d in charge.items()})
    neck({f:weighted(f,[(2332,2335,2345,8),(2342,2351,2360,-5),(2360,2366,2378,4),(2380,2391,2395,-6),(2394,2397,2402,9)]) for f in range(2332,2403)})
    turn(O['德蕾琪娜_arm'],'頭',(1,0,0),{f:weighted(f,[(2332,2336,2346,-6),(2345,2354,2365,5),(2378,2391,2396,6),(2394,2398,2402,-8)]) for f in range(2332,2403)})

def shield():
    rig=O['TITAN_RIG']
    interpolate(O[T],1263,1265,['location'])
    translate([D],{1262:V(),1262.5:V((0,0,.031)),1263:V(),1263.5:V((0,0,.004)),1264:V()})
    translate([T],{1263:V(),1263.5:V((0,0,.028)),1264:V(),1133:V(),1133.5:V((0,0,.008)),1134:V()})
    for a,b in [(1125,1130),(1120,1123),(1131,1135),(1263,1265)]:
        interpolate(O[G],a,b,['rotation_quaternion','location'])
        props={c.data_path for c in rig.animation_data.action.fcurves if c.data_path.endswith('rotation_quaternion') and any(x in c.data_path for x in ['upperarm_','lowerarm_','hand_','clavicle_','CTRL_Armor'])}
        interpolate(rig,a,b,props)
    # Retract from the contact plane before the release.
    translate([T],{1130:V(),1130.5:V((0,.012,0)),1131:V(),1131.5:V()})
    turn(rig,'hand_r',(1,.6,0),{k/2:14*pulse(k,2263,2267.5,2271) for k in range(2263,2272)})
    neck({f:weighted(f,[(1262,1265,1273,-6),(1271,1275,1282,2)]) for f in range(1262,1283)})


def half_keys(a,b):
    """Interpolate quaternion pairs on the same hemisphere at actual shutter times.
    Don't change a pose on either side of an editorial cut."""
    for o in bpy.context.scene.objects:
        if o.type not in ('EMPTY','ARMATURE'):continue
        if not o.animation_data or not o.animation_data.action:continue
        if o.library or o.name.startswith(('FX','EPIC','PLACEHOLDER')):continue
        curves=o.animation_data.action.fcurves
        for c in list(curves):
            if c.array_index or not c.data_path.endswith('rotation_quaternion'):continue
            cs=channels(o,c.data_path)
            if len(cs)!=4:continue
            data={}
            for f in range(a,b):
                q0=Q(read(cs,f));q1=Q(read(cs,f+1))
                if q0.dot(q1)<0:
                    data[f+.5]=q0.normalized().slerp(q1.normalized(),.5)
            if data:write(cs,data)

def floor_clear(lo,hi,with_prop=True):
    """World floor of evaluated meshes; correct only frames that go below it."""
    import numpy as np
    s=bpy.context.scene
    s.frame_set(lo//2)
    obs=[o for o in O[T].children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name and not o.hide_render]
    if with_prop:obs.extend(o for o in O[G].children_recursive if o.type=='MESH' and not o.hide_render)
    offset={}
    for k in range(lo,hi+1):
        s.frame_set(k//2,subframe=k%2*.5);dg=bpy.context.evaluated_depsgraph_get()
        zmin=1e5
        for o in obs:
            ob=o.evaluated_get(dg);v=np.empty((len(ob.data.vertices),3),np.float32)
            if not len(v):continue
            ob.data.vertices.foreach_get('co',v.ravel());w=np.array(ob.matrix_world)[2]
            zmin=min(zmin,float((v@w[:3]).min()+w[3]))
        offset[k*.5]=V((0,0,max(0,.003-zmin)))
    translate([T],offset)

def impulse(f,start,peak=3,damping=.73):
    """Impulse response of a damped joint, zero displacements ahead of onset."""
    t=max(0,(f-start)/peak);w=math.sqrt(1-damping*damping)
    return math.exp(-damping*t)*math.sin(w*t)/w*2.18

def reaction(rig,prefix,frames,delta,axis=(1,0,0)):
    # Local rotation after the pose. The controller below this pivot retains its keys.
    turn(O[rig],prefix,axis,{k*.5:delta(k*.5) for k in frames})

def lock():
    half_keys(600,675)
    rig=O['TITAN_RIG']
    for b in rig.pose.bones:
        if not b.name.startswith(('upperarm_','lowerarm_','hand_','clavicle_','CTRL_Armor','spine_','pelvis_')):continue
        cs=channels(rig,b.path_from_id('rotation_quaternion'))
        if len(cs)!=4:continue
        data={}
        for f in range(600,675):
            q=Q(read(cs,f)).normalized()
            data[f+.5]=q.slerp(Q(read(cs,f+1)).normalized(),.5)
        write(cs,data)
    # Opposite compression at impact. The two free ends lag differently.
    # Contact anchors and support feet stay authored during the hold.
    def load(f):
        return (8*impulse(f,607,3)-4*impulse(f,621,5)+5*impulse(f,631,3)-5*impulse(f,646,5)+6*impulse(f,657,2.6)+8*impulse(f,666,3))*smooth((675-f)/5)
    neck({k/2:load(k/2) for k in range(1200,1351)})
    reaction('艾尔妲_arm','頭',range(1200,1351),lambda f:-1.21*load(f-.7)*smooth((675-f)/4))
def block():
    def load(f):
        return 10*impulse(f,1020,3.3)-3.5*impulse(f,1033,3)+4*impulse(f,1046,4)-4*impulse(f,1054,3.5)+5*impulse(f,1063,4)
    # Independent head & free arm motion around a supported contact.
    def response(f):return load(f)*smooth((1085-f)/6)
    reaction('德蕾琪娜_arm','頭',range(2040,2171),response)
    reaction('德蕾琪娜_arm','右ひじ',range(2040,2171),lambda f:-1.4*response(f-1)*smooth((1085-f)/4))
    neck({k/2:-.66*response(k/2) for k in range(2040,2171)})
def run():
    # Velocity-driven follow-through. Preserve the planted leg curves.
    s=bpy.context.scene;rig=O['TITAN_RIG'];samples=[]
    for k in range(726,810):
        s.frame_set(k//2,subframe=k%2*.5)
        v=bone(rig,'foot_l').head.y-bone(rig,'foot_r').head.y
        samples.append(max(-1,min(1,v/103)))
    def wt(i):return smooth(i/8)*smooth((83-i)/9)
    turn(rig,'spine_03',(0,1,0),{363+i*.5:3.4*x*wt(i) for i,x in enumerate(samples)})
    turn(rig,'head',(0,1,0),{363+i*.5:-3.1*samples[max(0,i-3)]*wt(i) for i in range(len(samples))})
    turn(rig,'lowerarm_l',(1,0,0),{363+i*.5:6.5*(samples[max(0,i-4)]-x)*wt(i) for i,x in enumerate(samples)})
def cross():
    half_keys(1384,1407)
    neck({k*.5:7*impulse(k/2,1393,3)*smooth((1407-k*.5)/4) for k in range(2768,2815)})
    floor_clear(2768,2814,False)
def tumble():
    half_keys(2403,2447)
    floor_clear(4806,4894)
def brace():
    half_keys(1929,1960)
    floor_clear(3858,3920)
    neck({k*.5:5*impulse(k/2,1938,4)*smooth((1960-k*.5)/4) for k in range(3858,3921)})
def rebound():
    neck({k*.5:8*impulse(k/2,796,3.4)*smooth((816-k*.5)/4) for k in range(1592,1633)})
def rise():
    rig=O['TITAN_RIG']
    neck({k*.5:-7*pulse(k,4924,4966,4982)+3*pulse(k,4953,4974,4982) for k in range(4920,4983)})
def balance():
    """Horizontal impulse, in relative mass units. Ground support and energy field
    provide the vertical launch. Measure proxies after evaluating FK + constraints."""
    charge()
    tr=O['TITAN_RIG']; dr=O['德蕾琪娜_arm'];s=bpy.context.scene
    ax=V((1,.85,0)).normalized()
    def pt(r,n):return r.matrix_world@bone(r,n).head
    def center():
        t=.285*pt(tr,'pelvis')+.26*pt(tr,'spine_03')+.085*pt(tr,'head')
        for side in ('l','r'):
            for b,w in [('upperarm',.028),('lowerarm',.022),('hand',.015),('calf',.08),('foot',.04)]:t+=w*pt(tr,b+'_'+side)
        d=.28*pt(dr,'上半身')+.21*pt(dr,'上半身2')+.15*pt(dr,'頭')
        for side in ('左','右'):d+=.095*pt(dr,side+'足首')+.045*pt(dr,side+'腕')+.04*pt(dr,side+'手首')
        return t,d
    def sample(k):
        s.frame_set(k//2,subframe=.5*(k%2));return center()
    trace={k:sample(k) for k in range(4786,4805)}
    a,b=trace[4788]
    vt=(a-trace[4786][0]).dot(ax)*30
    vd=(b-trace[4786][1]).dot(ax)*30
    # The next camera follows local +X. Mean COM speed over its first four intervals.
    target=6.934855
    ratio=2.4
    assert -3<vt<target and -3<vd<9, (vt,vd)
    # A short shield discharge converts stored energy into opposing impulses.
    # Weights sum to one. Integrate momentum changes, no extra horizontal force.
    xt=a.dot(ax);xd=b.dot(ax);dt={};dd={};records=[]
    for k in range(4788,4805):
        i=k-4788
        u,v=trace[k]
        if i:
            dv=(target-(a-trace[4786][0]).dot(ax)*30)*{1:.56,2:.31,3:.13}.get(i,0)
            vt+=dv;vd-=ratio*dv
            xt+=vt/60;xd+=vd/60
        # Fit the vertical arc from the incoming camera after the lift.
        t=(k-4806)/60
        z_in=2.534526-.732*t-4.905*t*t
        dt[k/2]=ax*(xt-u.dot(ax))+V((0,0,smooth((k-4791)/5)*(z_in-u.z)))
        # After discharge the lighter character recoils and descends.
        lift=max(0,i-2)/60
        dd[k/2]=ax*(xd-v.dot(ax))+V((0,0, (trace[4790][1].z+1.7*lift-4.905*lift**2-v.z) if i>=2 else 0))
        records.append([k,vt,vd,xt,xd])
    translate([T],dt);translate([D],dd)
    for row in records:
        a,b=sample(row[0])
        row.extend([a.dot(ax),b.dot(ax),a.z,b.z])
        assert abs(row[5]-row[3])<.0001 and abs(row[6]-row[4])<.0001
    print('MOMENTUM',records,flush=True)

def apply(s,part):
    {'balance':balance,'leap':leap,'charge':charge,'shield':shield,'run':run,'lock':lock,'block':block,'tumble':tumble,'cross':cross,'brace':brace,'rise':rise,'rebound':rebound}[part]()
    s.frame_set(s.frame_start)
