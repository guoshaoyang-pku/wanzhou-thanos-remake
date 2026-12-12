"""SEG4 round3 animation pass. Input ../round2/SEG4-r2.blend (read only). Re-keys every frame of the reworked
shots, resolves weapon/body crossings per frame with BVH (qa4 criteria) and solves real blade contacts.
Blender -b ../round2/SEG4-r2.blend -P src/anim_r3.py -- --out SEG4-r3-anim.blend [--only C09,C08] [--test 2244,2261]"""
import bpy,sys,os,json,math,time
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from chore import *
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
def arg(k,d=None):return argv[argv.index(k)+1] if k in argv else d
ONLY=arg('--only','C02,C04,C08,C09,C11,C12,C13,C14').split(',')
TEST=[int(x) for x in arg('--test','').split(',') if x]
PATCH=[int(x) for x in arg('--frames','').split('-') if x]   # patch mode: re-key only frames PATCH[0]..PATCH[1] (then save)
W=Path(__file__).resolve().parents[1]
LOG={'shots':{},'contacts':{},'resolve':{}}
def P(*a):print(*a,flush=True)
def _clip(a,b):
    return (max(a,PATCH[0]),min(b,PATCH[1])) if PATCH else (a,b)
def clear_T(a,b):
    a,b=_clip(a,b)
    clear_keys(T,a,b,lambda dp:dp in('location','rotation_quaternion','scale'));clear_keys(ta,a,b,titan_paths)
def clear_H(tag,a,b):
    a,b=_clip(a,b);r,ar,m,p,w=H[tag];clear_keys(r,a,b);clear_keys(ar,a,b,hero_paths(tag));clear_keys(p,a,b)
def frames(a,b):
    if TEST:return [f for f in TEST if a<=f<b]
    if PATCH:return [f for f in range(a,b) if PATCH[0]<=f<=PATCH[1]]
    return list(range(a,b))
# ---------------------------------------------------------------- resolvers
def resolve_L(f,pose,blade,hand,chest_fn,tag='L',extra=None):
    """pose(blade,hand) sets the hero pose. Try nominal, then blend blade toward the radial direction
    (chest->hand) and push the hand outward, until the own-blade BVH test is clean."""
    best=None
    for w in (0,.2,.4,.6,.8,1.):
        for push in (0,.06,.12,.2):
            if w==0 and push>0:continue
            pose(blade,hand);c=chest_fn();rad=(hb_w(tag)-c);rad.normalize()
            b2=nl(blade,rad,w) if w else V(blade);h2=V(hand)+rad*push
            pose(b2,h2);n=self_hits(tag)+(extra() if extra else 0)
            if n==0:return (w,push)
            if best is None or n<best[0]:best=(n,w,push,b2,h2)
    pose(best[3],best[4]);return ('FAIL',best[0])
def closest_seg(p1,q1,p2,q2):
    d1=q1-p1;d2=q2-p2;r=p1-p2;a=d1.dot(d1);e=d2.dot(d2);f_=d2.dot(r);c=d1.dot(r);b=d1.dot(d2);den=a*e-b*b
    s_=clamp((b*f_-c*e)/den) if den>1e-9 else 0.;t_=(b*s_+f_)/e
    if t_<0:t_=0.;s_=clamp(-c/a)
    elif t_>1:t_=1.;s_=clamp((b-c)/a)
    return p1+d1*s_,p2+d2*t_
def hb_w(tag):return hpt(tag,'左手首' if tag=='D' else '右手首')
LASTT={'v':None}
def resolve_T(f,pose,axis,center,extra=None):
    """Thanos double blade: rotate staff toward perpendicular-to-forearm, then about the forearm, then
    move the grip outward from the chest, until the body/blade test (and extra()) is clean."""
    tries=[(0,0,0)]+[(w,0,0) for w in (.25,.5,.75,1)]+[(1,r,0) for r in (20,-20,40,-40,60,-60,90)]+[(1,r,p) for p in (.15,.3) for r in (0,30,-30,60,-60)]
    if LASTT['v'] is not None:   # temporal coherence: closest to last frame's correction first (after nominal)
        lv=LASTT['v'];tries=[tries[0]]+sorted(tries[1:],key=lambda t:abs(t[0]-lv[0])*40+abs(t[1]-lv[1])+abs(t[2]-lv[2])*100)
    best=None
    for w,rr,push in tries:
        pose(axis,center);el=tpt('lowerarm_r');hd=thand();fa=(hd-el).normalized()
        a=V(axis);perp=a-fa*a.dot(fa)
        if perp.length<1e-3:perp=fa.orthogonal()
        a2=nl(a,perp.normalized()*(1 if a.dot(perp)>=0 else -1),w) if w else a
        if rr:a2=Q(fa,math.radians(rr))@a2
        c2=V(center)
        if push:
            ch=tpt('spine_04');d=(V(center)-ch);d.z=0;d.normalize();c2=c2+d*push
        pose(a2,c2);n=self_hits('T')+(extra() if extra else 0)
        if n==0:LASTT['v']=(w,rr,push);return (w,rr,push)
        if best is None or n<best[0]:best=(n,a2,c2,(w,rr,push))
    pose(best[1],best[2]);return ('FAIL',best[0],best[3])
# ================================================================ C09 two clashes 2231-2268
def C09():
    a,b=2231,2269;clear_T(a,b-1);clear_H('L',a,b-1)
    Lg=V((-.40,-.50,0));Tg=V((1.55,.32,0));d=(Tg-Lg);d.z=0;d.normalize()
    yL=yaw_to(d);yT=yaw_to(-d);qL=qz(yL);qT=qz(yT)
    FL_=hframe(qL);FT=t_axes(qT)
    # TITAN knots in (forward,right,up) about pelvis
    TK=[(2231,(.6,.75,.45)),(2236,(.45,.7,.9)),(2239,(.2,.6,1.55)),(2242,(.5,.55,1.85)),(2244,(1.15,.32,1.05)),(2247,(1.2,.3,.98)),
        (2251,(.9,.5,1.0)),(2254,(.5,.6,1.85)),(2258,(.7,.7,1.85)),(2261,(1.12,.3,1.05)),(2264,(1.18,.27,.98)),(2268,(1.2,.25,.95))]
    TA=[(2231,(.3,.2,.93)),(2236,(-.3,.35,.88)),(2239,(-.7,.3,.65)),(2242,(-.2,.2,.96)),(2244,(.55,-.45,-.70)),(2247,(.55,-.45,-.7)),
        (2251,(.5,-.3,-.8)),(2254,(.1,0,1)),(2258,(.2,.5,.85)),(2261,(.5,-.55,-.65)),(2268,(.5,-.55,-.65))]
    LK=[(2231,(.30,.20,1.05)),(2238,(.32,.18,1.15)),(2242,(.36,.12,1.28)),(2244,(.38,.10,1.30)),(2250,(.34,.12,1.18)),
        (2254,(.30,.06,1.02)),(2257,(.30,.05,1.00)),(2260,(.36,.10,1.22)),(2261,(.38,.10,1.25)),(2268,(.36,.10,1.16))]
    LA=[(2231,(.5,-.1,.86)),(2238,(.55,-.2,.8)),(2242,(.75,-.42,.5)),(2244,(.75,-.45,.48)),(2250,(.8,-.4,.42)),
        (2254,(.25,0,.97)),(2257,(.25,0,.97)),(2260,(.78,-.4,.47)),(2261,(.8,-.4,.45)),(2268,(.82,-.38,.42))]
    def Tstate(f):
        push=.12*sm((f-2242)/3)-.05*sm((f-2249)/5)+.1*sm((f-2258)/3)
        pel=Tg+FT[0]*push;ph=1.45-.06*math.exp(-((f-2245)/3)**2)-.06*math.exp(-((f-2262)/3)**2)
        lean=8+10*sm((f-2241)/3)-6*sm((f-2249)/5)+8*sm((f-2258)/3)
        twist=-8*sm((f-2241)/3)+8*sm((f-2250)/4)-8*sm((f-2258)/3)
        hand=spline(f,[(k,V(v)) for k,v in TK]);ax=vtrack(f,TA)
        return pel,ph,lean,twist,hand,ax
    def Tpose(f,axis,center,pel,ph,lean,twist):
        T_stand(f,pel,yT,ph=ph,lean=lean,twist=twist,stride=.42,half=.40,sword=dict(center=center,axis=axis,flat=FT[1]),
                off=pel+V((0,0,ph))+loc3(None,FT,(.35,-.85,.45)),feet=tfeet(Tg,qT,.40,.42))
    def Lstate(f):
        back=.10*sm((f-2244)/4)+.08*sm((f-2261)/4)
        root=Lg-d*back;cr=.05+.05*math.exp(-((f-2246)/3)**2)+.05*math.exp(-((f-2263)/3)**2)
        hand=spline(f,[(k,V(v)) for k,v in LK]);bl=vtrack(f,LA)
        return root,cr,hand,bl
    def Lpose(f,blade,hand,root,cr):
        q=qL;fw,lf,up=FL_
        hero('L',root-up*cr,q,lean=10+6*cr*10,head=-4,feet=hfeet('L',Lg,q,.13,(.22-.0,-.20)),
             main=hand,main_pole=hand-lf*.6+up*.05-fw*.2,off=root+loc3(None,FL_,(.15,-.28,.95)),prop_q=L_sword_q(blade,up))
    contact={2244:None,2261:None}
    for f in frames(a,b):
        at(f)
        pel,ph,lean,twist,hk,ax=Tstate(f);root,cr,lhk,bl=Lstate(f)
        lhand=root+loc3(None,FL_,lhk);lblade=loc3(None,FL_,bl)
        lpose=lambda bl_,h_:Lpose(f,bl_,h_,root,cr)
        r=resolve_L(f,lpose,lblade,lhand,lambda:hpt('L','上半身2'))
        LOG['resolve'].setdefault('C09_L',{})[f]=str(r)
        center=pel+V((0,0,ph))+loc3(None,FT,hk);axis=loc3(None,FT,ax)
        tp=lambda ax_,c_:Tpose(f,ax_,c_,pel,ph,lean,twist)
        extraB=lambda:overlap(G('T','body'),G('L','weapon'))+overlap(G('L','body'),G('T','weapon'))
        extraW=lambda:overlap(G('T','weapon'),G('L','weapon'))
        if f in contact:
            LASTT['v']=None   # contact frames: deterministic candidate order (no carry-over from the wind-up)
            rt=resolve_T(f,tp,axis,center,extraB)
            # L's block meets the blade: slide her grip along the common normal of the two blade axes until touching
            tsw=tw.matrix_world;tc=tsw.translation;ta_=(tsw.to_3x3()@V((0,1,0))).normalized()
            lsw=H['L'][3].matrix_world;lc=lsw.translation;la_=(lsw.to_3x3()@V((-1,0,0))).normalized()
            pa,pb=closest_seg(tc+ta_*.26,tc+ta_*1.55,lc,lc+la_*1.25)
            nvec=(pa-pb);dist0=nvec.length;nvec.normalize()
            def ov(s_):
                lpose(lblade,lhand+nvec*s_);return extraW()
            lo,hi=-.6,dist0+.15
            if ov(lo):P('C09 contact: overlap at 0',f)
            if not ov(hi):P('C09 contact: no overlap at hi',f,dist0)
            for _ in range(22):
                mid=(lo+hi)/2
                if ov(mid):hi=mid
                else:lo=mid
            ov(lo);dd=distance(G('T','weapon'),G('L','weapon'))
            pa2,pb2=closest_seg(tw.matrix_world.translation+ta_*.26,tw.matrix_world.translation+ta_*1.55,H['L'][3].matrix_world.translation,H['L'][3].matrix_world.translation+(H['L'][3].matrix_world.to_3x3()@V((-1,0,0))).normalized()*1.25)
            contact[f]=nvec*lo;LOG['contacts'][f]={'point':list((pa2+pb2)/2),'L_grip_shift_m':lo,'axis_gap_before_m':dist0,'upper_bound_dist_m':dd,'L_self':self_hits('L'),'bodies':extraB()}
            P('CONTACT',f,LOG['contacts'][f])
        else:
            for c0,span in ((2244,4),(2261,7)):
                if contact.get(c0) is not None and c0<f<=c0+span:
                    lpose(lblade,lhand+contact[c0]*(1-sm((f-c0)/span)))
            rt=resolve_T(f,tp,axis,center,lambda:extraB()+extraW())
        LOG['resolve'].setdefault('C09_T',{})[f]=str(rt)
        tkey(f);hkey('L',f)
    P('C09 done')

# ================================================================ C08 spin slash + leap plunge 2159-2230 (L only re-keyed)
def C08():
    a,b=2159,2231;clear_H('L',a,b-1)
    X=[(2159,-1.75),(2171,-.55),(2182,-.1),(2192,.2),(2200,.3),(2220,.33),(2227,.1),(2230,-.2)]
    Z=[(2159,0),(2171,0),(2177,0),(2184,.55),(2192,1.1),(2200,.95),(2221,.8),(2226,.0),(2230,0)]
    YW=[(2159,65),(2168,90),(2178,450),(2230,450)]
    HK=[(2159,(.10,.35,1.45)),(2164,(.45,.05,.95)),(2167,(.35,-.20,.80)),(2170,(.35,.35,.95)),(2172,(.10,.55,1.0)),(2178,(.10,.55,1.0)),
        (2184,(.20,.45,1.30)),(2188,(.15,.05,1.55)),(2191,(.05,-.30,1.05)),(2195,(.05,-.30,1.05)),(2198,(.25,.05,1.50)),(2200,(.25,.40,1.25)),(2203,(.40,.05,.95)),
        (2220,(.42,.05,.90)),(2224,(.45,.05,.75)),(2230,(.40,.15,.70))]
    BA=[(2159,(-.3,.3,.9)),(2164,(.7,-.4,-.3)),(2167,(.3,-.8,-.5)),(2170,(.6,.6,-.1)),(2172,(.1,1,-.05)),(2178,(.1,1,-.05)),
        (2184,(.2,.7,.7)),(2188,(-.2,0,1)),(2191,(-.4,-.6,-.6)),(2195,(-.4,-.6,-.6)),(2198,(.2,0,.98)),(2200,(.05,.95,.1)),(2203,(.25,.55,-.8)),(2207,(.5,.1,-.86)),
        (2220,(.5,0,-.86)),(2224,(.6,0,-.8)),(2230,(.6,.2,-.75))]
    for f in frames(a,b):
        at(f)
        x=track(f,X);z=track(f,Z);yw=track(f,YW,ease=False) if 2168<=f<=2178 else track(f,YW)
        q=qz(yw);fr=hframe(q);fw,lf,up=fr
        root=V((x,0,z));air=z>.12
        cr=0 if air else .06+.08*math.exp(-((f-2166)/3)**2)+.12*math.exp(-((f-2227)/2)**2)+.06*math.exp(-((f-2176)/2)**2)
        hand=root+loc3(None,fr,track(f,HK) if False else spline(f,[(k,V(v)) for k,v in HK]))
        blade=loc3(None,fr,vtrack(f,BA))
        feet=hfeet('L',root,q,.14,(.18,-.18),(.30,.14) if air else (0,0))
        lean=12+10*math.exp(-((f-2165)/4)**2)+15*sm((f-2200)/4)*(1-sm((f-2226)/3))
        def pose(bl,h):
            hero('L',root-up*cr,q,lean=lean,head=-5,feet=feet,main=h,main_pole=h-lf*.6-fw*.25,off=root+loc3(None,fr,(.18,-.30,.95)),prop_q=L_sword_q(bl,up if abs(V(bl).z)<.9 else fw))
        r=resolve_L(f,pose,blade,hand,lambda:hpt('L','上半身2'),extra=lambda:overlap(G('T','body'),G('L','weapon')))
        LOG['resolve'].setdefault('C08_L',{})[f]=str(r)
        hkey('L',f)
    P('C08 done')

# ================================================================ C11 shield charge 2302-2402
C11P={}
def C11():
    a,b=2302,2403;clear_T(a,b-1);clear_H('D',a,b-1)
    # charge comes from camera-left-near (source perspective: her legs large at left)
    u=V((1,.85,0)).normalized();Tg0=V((3.0,.85,0));yD=yaw_to(u);yT=yaw_to(-u);qT=qz(yT);FT=t_axes(qT)
    S0=-7.6   # D start (metres along u from Tg0)
    def Dstate(f):
        # distance along u, height, pitch
        s_=track(f,[(2302,S0),(2328,-2.35),(2332,-1.45),(2394,-1.12),(2398,4.5),(2402,8.0)],ease=False)
        z=track(f,[(2302,0),(2327,0),(2331,1.55),(2394,1.62),(2398,2.6),(2402,3.2)])
        pitch=track(f,[(2302,0),(2327,8),(2331,58),(2394,60),(2402,62)])
        return s_,z,pitch
    def Tstate(f):
        push=track(f,[(2302,0),(2332,0),(2394,.33),(2398,4.3),(2402,7.9)],ease=False)
        back=track(f,[(2302,0),(2331,0),(2336,-10),(2394,-14),(2398,-40),(2402,-60)])
        lift=track(f,[(2302,0),(2394,0),(2398,1.0),(2402,1.6)])
        return push,back,lift
    contact={}
    for f in frames(a,b):
        at(f)
        s_,z,pitch=Dstate(f);push,back,lift=Tstate(f)
        if f>=2394:s_=-1.12+(push-.33);z=1.62+lift
        Tg=Tg0+u*push
        # ---- TITAN: braced stance facing the charge, sword cocked high behind (clear of the shield)
        q=qz(yT)@qx(back if f>=2394 else 0)
        lean=14 if f<2332 else 14+back*.6+6
        pel=Tg+V((0,0,1.42+lift));R=q@qT.inverted()
        SW_C=(.0,.85,2.0);SW_A=(-.15,.9,-.35)
        def Tpose(ax_,c_):
            if f<2394:
                T_stand(f,Tg,yT,ph=1.30,lean=lean+8,twist=6,stride=.85,half=.46,sword=dict(center=c_,axis=ax_,flat=FT[0]),
                        off=pel+loc3(None,FT,(.35,-.85,.55)),feet=tfeet(Tg,qT,.46,.85))
            else:
                tpose(troot(pel,q),q,lean=lean,sword=dict(center=c_,axis=ax_,flat=R@FT[0]),off=pel+R@loc3(None,FT,(.35,-.85,.55)),feet=None)
        Tc=pel+R@loc3(None,FT,SW_C);Ta=R@loc3(None,FT,SW_A)
        rt=resolve_T(f,Tpose,Ta,Tc)
        # ---- D
        qd=qz(yD)@qx(pitch);fr=hframe(qz(yD));fw,lf,up=fr
        def dpose(shift):
            root=Tg0+u*(s_+shift)+V((0,0,z))
            if pitch<20:
                ph=((f-2302)/9.5)%1;bob=.03*math.sin(2*math.pi*ph*2)
                hero('D',root+V((0,0,bob)),qd,lean=14,head=-6,feet=run_feet('D',root,qz(yD),ph,.60,.25,.10),
                     main=root+fw*.42+lf*.10+V((0,0,1.22)),main_pole=root+lf*.6+V((0,0,1.0)),off=root-lf*.22-fw*.05+V((0,0,.80)),
                     prop_q=D_shield_q(fw))
            else:
                fd,ld,ud=hframe(qd)
                sh=hpt('D','左腕') if False else None
                hero('D',root,qd,lean=-8,head=-35,feet=hfeet('D',root,qd,.09,(0,-.12),(0,.06)),
                     main=root+ud*1.09+ld*.08+u*.48,main_pole=root+ud*1.0+ld*.6,off=root+ud*.75-ld*.25-fd*.1,
                     prop_q=D_shield_q(u))
        if 2329<=f:
            # shield face pressed on TITAN chest: slide along the charge axis to touch, zero overlap
            def ov(sh_):
                dpose(sh_);return overlap(G('T','body'),G('D','weapon'))+overlap(G('T','body'),G('D','body'))
            lo,hi=-.8,.6
            if ov(lo):P('C11 overlap at lo',f)
            if not ov(hi):P('C11 no overlap at hi',f)
            for _ in range(14):
                mid=(lo+hi)/2
                if ov(mid):hi=mid
                else:lo=mid
            if f<2332:lo=min(lo,0.)
            dpose(lo);contact[f]=lo
            if f in (2332,2342,2375):
                dd=distance(G('T','body'),G('D','weapon'));LOG['contacts'][f]={'D_slide_m':lo,'upper_bound_dist_m':dd};P('CONTACT',f,lo,dd)
        else:dpose(0.)
        LOG['resolve'].setdefault('C11',{})[f]=[str(rt),self_hits('T'),self_hits('D'),overlap(G('T','weapon'),G('D','weapon')),overlap(G('T','body'),G('D','weapon'))]
        tkey(f);hkey('D',f)
    P('C11 done')

# ================================================================ C12-C14 tumble, prone, push-up 2403-2491
QPRONE=M(((0,0,-1),(-1,0,0),(0,1,0))).to_quaternion()   # columns X=(0,-1,0) Y=(0,0,1) Z=(-1,0,0): face down, head to -X
def T_lying(f,pel,q,arch=0.,offhand=None):
    fw,lf,up=t_axes(q)
    def Tpose(ax_,c_):
        tpose(troot(pel,q),q,lean=-arch,head=-arch*.6,sword=dict(center=c_,axis=ax_,flat=fw),
              off=offhand if offhand is not None else pel+up*.95+lf*.95+fw*.25,off_pole=pel+up*.6+lf*1.2-fw*.5)
    c=pel+up*2.35-lf*.30;ax=-lf
    rt=resolve_T(f,Tpose,ax,c)
    # ground: nothing (body or sword) below z=0.01 -> lift pelvis
    for _ in range(2):
        lo=min(lowest('T'),float(G('T','weapon')[0][:,2].min()))
        if lo<.01:pel=pel+V((0,0,.012-lo));Tpose(*LASTAX['v'])
    return rt,pel
LASTAX={'v':None}
def C12_14():
    a,b=2403,2492;clear_T(a,b-1);clear_H('L',2460,b-1)
    Y0=-.9
    for f in frames(a,b):
        at(f)
        if f<2448:
            x=track(f,[(2403,-2.6),(2415,.0),(2428,1.7),(2440,2.35),(2447,2.4)],ease=False)
            z=track(f,[(2403,2.5),(2412,1.6),(2422,.75),(2434,.5),(2447,.42)])
            ang=track(f,[(2403,-400),(2412,-290),(2425,-180),(2435,-60),(2443,0),(2447,0)],ease=False)
            q=Q((0,1,0),math.radians(ang))@QPRONE;arch=0
        else:
            x=2.4;z=.42;q=QPRONE;arch=track(f,[(2448,0),(2459,6),(2470,10),(2491,24)])
        fw,lf,up=t_axes(q);pel=V((x,Y0,z)) if f<2460 else V((x+.3,1.0,z))   # C14: prone behind-right of Lindverne (source 2465)
        off=None
        if f>=2448:
            off=pel+up*.95+lf*.90;off.z=.30                       # left palm planted on the ground beside the shoulder
        def remember(ax_,c_):LASTAX['v']=(ax_,c_)
        fw_,lf_,up_=fw,lf,up
        def Tpose(ax_,c_):
            LASTAX['v']=(ax_,c_)
            lz=max(.12,pel.z-.25)
            ft={'L':pel-up_*1.5+lf_*.32+V((0,0,lz-pel.z+.1)),'R':pel-up_*1.5-lf_*.32+V((0,0,lz-pel.z+.1))} if f>=2436 else None
            tpose(troot(pel,q),q,lean=-arch,head=-arch*.6,sword=dict(center=c_,axis=ax_,flat=fw_),feet=ft,
                  off=off if off is not None else pel+up_*.95+lf_*.95-fw_*.10,off_pole=pel+up_*.6+lf_*1.2-fw_*.5)
        c=pel+up*2.35-lf*.30;ax=-lf
        if f>=2430:
            h_=-lf;h_.z=0
            if h_.length>.2:ax=h_.normalized()
        if 2433<=f<2448:   # settling on the ground: sword arm out to the side, staff lying along the body
            k=sm((f-2433)/6);ax=nl(ax,up,k);c=c.lerp(pel+up*1.05-lf*1.45,k)
        rt=resolve_T(f,Tpose,ax,c)
        if 'FAIL' in str(rt):
            rt=('ALT',resolve_T(f,Tpose,up,pel+up*1.05-lf*1.45))
        for _ in range(3):
            gb=G('T','body');hl=np.array(tpt('hand_l'));far=np.linalg.norm(gb[0]-hl,axis=1)>.45 if off is not None else np.ones(len(gb[0]),bool)
            lo=min(float(gb[0][far,2].min()),float(G('T','weapon')[0][:,2].min()))
            if lo<.01 or (f>=2420 and lo>.03):
                dz=V((0,0,.012-lo));pel=pel+dz;ax_,c_=LASTAX['v'];Tpose(ax_,c_+dz)
            if off is not None:
                gb=G('T','body');hz=float(gb[0][~far,2].min()) if (~far).any() else 1
                if hz<.008:off=off+V((0,0,.01-hz));Tpose(*LASTAX['v'])
        if self_hits('T'):
            ax_,c_=LASTAX['v'];rt=('POST',resolve_T(f,Tpose,ax_,c_))
        LOG['resolve'].setdefault('C12_14',{})[f]=[str(rt),self_hits('T'),round(lowest('T'),3)]
        tkey(f)
        if f>=2460:
            qL=qz(yaw_to(V((1.0,-.9,0))));fr=hframe(qL);fw2,lf2,up2=fr;root=V((-.35,.55,0))
            br=.02*math.sin((f-2460)*.25)
            rise=sm((f-2460)/14)   # raises the greatsword (charging the blade light) - source 2465/2485
            hand=root+loc3(None,fr,(.25,.35,1.05+.40*rise+br));blade=loc3(None,fr,(.35,.65,-.3+1.05*rise))
            def lp(bl,h):hero('L',root-up2*.10,qL,lean=6,twist=-20,head=-8,feet=hfeet('L',root,qL,.30,(.26,-.26)),main=h,main_pole=h-lf2*.5-fw2*.2,off=root+loc3(None,fr,(.05,-.50,.95)),off_pole=root+loc3(None,fr,(-.3,-.6,.9)),prop_q=L_sword_q(bl,fw2))
            r=resolve_L(f,lp,blade,hand,lambda:hpt('L','上半身2'))
            LOG['resolve'].setdefault('C14_L',{})[f]=str(r)
            hkey('L',f)
    P('C12-14 done')
# ================================================================ C02 / C04 TITAN raised blade (profile / back to camera)
def C02():
    a,b=1929,1961;clear_T(a,b-1)
    g=V((1.7,0,0));yT=-90;q=qz(yT);FT=t_axes(q)
    for f in frames(a,b):
        at(f);u=(f-a)/(b-a-1)
        pel=g+V((0,0,1.48))
        def Tpose(ax_,c_):
            T_stand(f,g,yT,ph=1.48,lean=8+4*math.sin(u*math.pi),stride=.40,half=.30,sword=dict(center=c_,axis=ax_,flat=FT[1]),
                    off=pel+loc3(None,FT,(.42,-.30,.62)),off_pole=pel+loc3(None,FT,(-.3,-.9,.6)))
        c=pel+loc3(None,FT,(.55,.25,1.95+.05*math.sin(u*6)));ax=loc3(None,FT,(.35,.05,.94))
        rt=resolve_T(f,Tpose,ax,c);LOG['resolve'].setdefault('C02',{})[f]=[str(rt),self_hits('T')];tkey(f)
    P('C02 done')
def C04():
    a,b=2004,2041;clear_T(a,b-1)
    g=V((0,0,0));yT=-5;q=qz(yT);FT=t_axes(q)
    for f in frames(a,b):
        at(f);u=(f-a)/(b-a-1)
        pel=g+V((0,0,1.5))
        def Tpose(ax_,c_):
            T_stand(f,g,yT,ph=1.5,lean=-4,stride=.30,half=.42,sword=dict(center=c_,axis=ax_,flat=FT[0]),
                    off=pel+loc3(None,FT,(.25,-.70,.35)))
        c=pel+loc3(None,FT,(.45,.12,2.05+.06*sm(u)));ax=loc3(None,FT,(.08,0,1))
        rt=resolve_T(f,Tpose,ax,c);LOG['resolve'].setdefault('C04',{})[f]=[str(rt),self_hits('T')];tkey(f)
    P('C04 done')
# ================================================================ FX follow the new weapons
FX={n:O[n] for n in [o.name for o in S.objects if o.name.startswith('SEG4 ') and any(k in o.name for k in ('core','wave','trail','ray','spark','point'))]}
def fxkey(o,f,pos,scale,rot=None):
    o.location=V(pos);o.scale=V(scale);o.rotation_mode='QUATERNION';o.rotation_quaternion=rot or Q()
    key(o,f,['location','scale','rotation_quaternion'])
def shaft(o,f,a_,b_,r):
    a_,b_=V(a_),V(b_);d=b_-a_;fxkey(o,f,(a_+b_)/2,(r,r,max(.0001,d.length/2)),d.to_track_quat('Z','Y') if d.length>.001 else Q())
def lamp(o,f,pw,pos):o.location=V(pos);o.data.energy=pw;o.keyframe_insert('location',frame=f);o.data.keyframe_insert('energy',frame=f)
def pulse(f,c,w):return math.exp(-((f-c)/w)**2)
def FXPASS():
    orb=FX['SEG4 violet contact core'];orb2=FX['SEG4 blue contact core'];vr=[FX['SEG4 violet wave %d'%i] for i in range(4)]
    br=[FX['SEG4 blue sword trail %d'%i] for i in range(3)];rays=[FX['SEG4 effect ray %d'%i] for i in range(4)];sp=[FX['SEG4 spark %d'%i] for i in range(10)]
    PL=FX['SEG4 violet point'];BL=FX['SEG4 blue point']
    off=V((0,0,-50))
    for n,(a,b) in {'C02':(1929,1961),'C04':(2004,2041),'C08':(2159,2231),'C09':(2231,2269)}.items():
        if n not in ONLY:continue
        ca,cb=_clip(a,b-1)
        for o in FX.values():
            clear_keys(o,ca,cb)
            if o.type=='LIGHT':clear_keys(o.data,ca,cb)
        for f in frames(a,b):
            at(f)
            for o in [orb,orb2,*vr,*br,*rays,*sp]:fxkey(o,f,off,(.0001,)*3)
            lamp(PL,f,0,off);lamp(BL,f,0,off)
            mw=tw.matrix_world;ax=(mw.to_3x3()@V((0,1,0))).normalized();tip=mw.translation+ax*1.55
            if n in('C02','C04'):
                pos=tip if n=='C02' else tip+t_axes(T.rotation_quaternion)[0]*1.6+V((0,0,.4))
                grow=.75+.15*math.sin((f-a)*.40)
                fxkey(orb,f,pos,(.14*grow,)*3);lamp(PL,f,280,pos)
                for i,o in enumerate(vr):
                    rr=(.45+i*.52)*grow*(1.9 if n=='C04' else .85);fxkey(o,f,pos,(rr,rr,rr),Q((1,0,0),math.pi/2)@Q((0,0,1),0))
                shaft(rays[0],f,pos-V((0,0,1.4)),pos+V((0,0,1.4)),.009);shaft(rays[1],f,pos-V((1.2,0,0)),pos+V((1.2,0,0)),.008)
            else:
                lm=H['L'][3].matrix_world;lt=lm.translation+(lm.to_3x3()@V((-1,0,0))).normalized()*.9
                if n=='C08':
                    for i,o in enumerate(br):rr=.65+i*.18;fxkey(o,f,lt,(rr,rr,rr),Q((1,0,0),1.0+.8*math.sin((f-a)*.19)))
                    amp=max(pulse(f,x0,2.1) for x0 in [2172,2179,2186,2199,2222])
                    fxkey(orb2,f,lt,(.04+.44*amp,)*3);lamp(BL,f,100+650*amp,lt)
                else:
                    amp=max(pulse(f,2244,2),pulse(f,2261,2))
                    if amp>.025:
                        c0=2244 if abs(f-2244)<abs(f-2261) else 2261
                        mid=V(LOG['contacts'].get(c0,{}).get('point',lt)) if 'point' in LOG['contacts'].get(c0,{}) else lt
                        fxkey(orb2,f,mid,(.08+.15*amp,)*3);lamp(BL,f,280*amp,mid)
                        for j,o in enumerate(sp):
                            v=V((math.cos(j*2.4),.1*math.sin(j),math.sin(j*2.4)));shaft(o,f,mid+v*.18,mid+v*(.24+.5*amp),.012)
        for o in FX.values():
            linearize(o)
    P('FX done')
SHOTS={'C02':C02,'C04':C04,'C08':C08,'C09':C09,'C11':C11,'C12':C12_14}
t0=time.time()
for n in ONLY:
    if n in SHOTS:SHOTS[n]();P('SHOT',n,round(time.time()-t0,1))
FXPASS()
(W/'anim_log.json').write_text(json.dumps(LOG,indent=1,default=str))
if TEST:
    cams={'C09':(((-.8,-5.2,1.5),(.7,.2,1.4),35),((.7,4.5,1.6),(.7,0,1.4),30)),'C08':(((0,-7,1.4),(0,0,1.2),30),((-6,.5,1.4),(0,0,1.2),30)),'C11':(((0.5,-6.5,1.1),(1.5,.3,1.5),30),((1.6,-3.2,1.5),(2.5,.4,1.6),35)),'C12':(((.8,-7.5,1.2),(.8,0,1.0),30),((2.0,-4.0,1.0),(1.8,-.6,.6),30)),'C02':(((1.0,-9,1.5),(1.5,0,1.8),35),((-6,0,1.5),(1.5,0,1.8),35)),'C04':(((-.8,7,2.6),(0,0,2.5),32),((0,-8,2),(0,0,2.2),32))}
    rng={'C09':(2231,2269),'C08':(2159,2231),'C11':(2302,2403),'C12':(2403,2492),'C02':(1929,1961),'C04':(2004,2041)}
    for f in TEST:
        at(f);sh=[k for k,(a,b) in rng.items() if a<=f<b]
        if sh:
            c1,c2=cams[sh[0]];dbg_still(W/f'tmp/test_{f}.png',*c1);dbg_still(W/f'tmp/test_{f}_b.png',*c2)
else:
    bpy.ops.wm.save_as_mainfile(filepath=str(W/arg('--out','SEG4-r3-anim.blend')))
P('ANIM_DONE',round(time.time()-t0,1))
