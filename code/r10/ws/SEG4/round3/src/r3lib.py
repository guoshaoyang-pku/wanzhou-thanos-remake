"""SEG4 round3 shared posing + collision helpers (Blender side).
Pose functions follow round1 build.py (same rigs, same Child-Of grips, same bone sets) but take explicit
world-space targets so the choreography scripts can control hand paths, blade axes and stances.
Collision criteria are byte-for-byte the ones in round2/src/qa4.py (own-weapon grip exclusion 0.16 m)."""
import bpy,math,json,numpy as np
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q,Matrix as M
from mathutils.bvhtree import BVHTree
S=bpy.context.scene;O=bpy.data.objects
HERE=Path(__file__).resolve().parent
def U():bpy.context.view_layer.update()
def at(f):S.frame_set(int(f));U()
def clamp(t,a=0.,b=1.):return max(a,min(b,t))
def sm(t):t=clamp(t);return t*t*(3-2*t)
def lerp(a,b,t):
    if isinstance(a,(tuple,list,V)):return V(a).lerp(V(b),t)
    return a+(b-a)*t
def track(f,ks,ease=True):
    """piecewise interpolation through (frame,value) knots; smoothstep per span when ease."""
    if f<=ks[0][0]:return ks[0][1] if not isinstance(ks[0][1],(tuple,list)) else V(ks[0][1])
    for (a,x),(b,y) in zip(ks,ks[1:]):
        if f<=b:
            t=(f-a)/(b-a);return lerp(x,y,sm(t) if ease else t)
    return ks[-1][1] if not isinstance(ks[-1][1],(tuple,list)) else V(ks[-1][1])
def spline(f,ks):
    """Catmull-Rom through knots (frame,value or vector) - continuous velocity for arcs."""
    fs=[k[0] for k in ks];vs=[V(k[1]) if isinstance(k[1],(tuple,list,V)) else V((k[1],0,0)) for k in ks]
    scalar=not isinstance(ks[0][1],(tuple,list,V))
    if f<=fs[0]:r=vs[0]
    elif f>=fs[-1]:r=vs[-1]
    else:
        i=max(j for j in range(len(fs)-1) if fs[j]<=f);t=(f-fs[i])/(fs[i+1]-fs[i])
        p0=vs[max(0,i-1)];p1=vs[i];p2=vs[i+1];p3=vs[min(len(vs)-1,i+2)]
        t2=t*t;t3=t2*t
        r=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
    return r.x if scalar else r
def qz(d):return Q((0,0,1),math.radians(d))
def qx(d):return Q((1,0,0),math.radians(d))
def qy(d):return Q((0,1,0),math.radians(d))
def qaxis(axis,d):return Q(V(axis).normalized(),math.radians(d))
def dirv(az,el):
    """unit vector, az degrees from +X toward +Y, el up."""
    a=math.radians(az);e=math.radians(el);return V((math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)))
# ---------------------------------------------------------------- objects
T=O['TITAN_ROOT'];ta=O['TITAN_RIG'];tw=O['TITAN_SWORD_GRIP']
H={'D':(O['SB_DRACAENE'],O['德蕾琪娜_arm'],O['德蕾琪娜_mesh'],O['SB_DRACAENE_PROP'],O['武器_mesh']),
   'E':(O['SB_ELDREDA'],O['艾尔妲_arm'],O['艾尔妲_mesh'],O['SB_ELDREDA_PROP'],O['武器_mesh.001']),
   'L':(O['SB_LINDVERNE'],O['林德薇恩_arm'],O['林德薇恩_mesh'],O['SB_LINDVERNE_PROP'],O['武器_mesh.002'])}
TBODY=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and 'helmet' not in o.name]
TSW_ALL=[o for o in tw.children_recursive if o.type=='MESH']
TSW_BLADE=[o for o in TSW_ALL if 'Sable' in o.name or 'Cobertor' in o.name]
GRIP_LOCAL={'D':(0,.047,-.62870985),'E':(.824,0,1.3682),'L':(0,0,0)}
def tbone(n):return next(p for p in ta.pose.bones if p.name==n or p.name.startswith(n+'_'))
TB={k:(v['mode'],M(v['basis'])) for k,v in json.loads((HERE/'tbase.json').read_text()).items()}
TKEY=tuple(('spine','head','neck','clavicle','upperarm','lowerarm','hand_','CTRL_','thigh','calf','foot','pelvis'))
def key(o,f,props):
    for k in props:o.keyframe_insert(data_path=k,frame=f)
# ---------------------------------------------------------------- key surgery
def clear_keys(idblock,f0,f1,paths=None):
    """remove keys with f0<=frame<=f1 on idblock's action; paths: predicate on data_path."""
    ad=idblock.animation_data
    if not ad or not ad.action:return 0
    n=0
    for fc in ad.action.fcurves:
        if paths and not paths(fc.data_path):continue
        ks=[k for k in fc.keyframe_points if f0-.5<=k.co.x<=f1+.5]
        for k in reversed(ks):fc.keyframe_points.remove(k);n+=1
    return n
def linearize(idblock):
    ad=idblock.animation_data
    if not ad or not ad.action:return
    for fc in ad.action.fcurves:
        for k in fc.keyframe_points:k.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
# ---------------------------------------------------------------- generic bone ops (world space)
def head_w(ar,p):return ar.matrix_world@p.head
def tail_w(ar,p):return ar.matrix_world@p.tail
def rot_world(ar,p,axis,deg):
    """rotate pose bone (and children) about a WORLD axis through its head."""
    a=(ar.matrix_world.to_3x3().inverted()@V(axis))
    if a.length<1e-9 or abs(deg)<1e-6:return
    q=Q(a.normalized(),math.radians(deg))
    p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
def setdir(ar,p,ch,d):
    d=ar.matrix_world.to_3x3().inverted()@V(d);a=(ch.head-p.head)
    if min(a.length,d.length)<1e-6:return
    q=a.normalized().rotation_difference(d.normalized());p.matrix=M.Translation(p.head)@q.to_matrix().to_4x4()@M.Translation(-p.head)@p.matrix;U()
def goal(ar,p,xyz):
    m=p.matrix.copy();m.translation=ar.matrix_world.inverted()@V(xyz);p.matrix=m
def arm(ar,u,l,h,target,pole):
    a=head_w(ar,u);v=V(target)-a
    if v.length<1e-4:return
    n=v.normalized();L1=(head_w(ar,l)-a).length;L2=(head_w(ar,h)-head_w(ar,l)).length
    D=max(abs(L1-L2)+.004,min(v.length,L1+L2-.004))
    p=V(pole)-a;p-=n*p.dot(n)
    if p.length<.001:p=n.cross(V((0,0,1)))
    if p.length<.001:p=n.cross(V((0,1,0)))
    x=(D*D+L1*L1-L2*L2)/(2*D);el=a+n*x+p.normalized()*math.sqrt(max(0,L1*L1-x*x))
    setdir(ar,u,l,el-a);setdir(ar,l,h,a+n*D-head_w(ar,l))
def orient(ar,p,worldq):
    sz=ar.matrix_world.to_scale();p.matrix=ar.matrix_world.inverted()@M.Translation(head_w(ar,p))@worldq.to_matrix().to_4x4()@M.Diagonal((*sz,1));U()
def frame_q(axis,hint,axis_slot):
    """orthonormal basis quaternion with column axis_slot ('x','y') = axis, a second column close to hint."""
    a=V(axis).normalized();h=V(hint)-a*a.dot(V(hint))
    if h.length<1e-3:
        h=V((0,0,1))-a*a.z
        if h.length<1e-3:h=V((1,0,0))-a*a.x
    h.normalize()
    if axis_slot=='y':x=h;y=a;z=x.cross(y)       # blade along local Y, local X = hint
    else:x=a;y=h;z=x.cross(y)                    # blade along local X, local Y = hint
    return M((x,y,z.normalized())).transposed().to_quaternion()
# ---------------------------------------------------------------- TITAN
_tw0=None
def titan_K():
    """rigid hand->sword transform (Child-Of, constant through SEG4)."""
    global _tw0
    if _tw0 is None:
        h=tbone('hand_r');_tw0=((ta.matrix_world@h.matrix).inverted()@tw.matrix_world,tw.matrix_world.to_scale().copy())
    return _tw0
def t_axes(q):
    """character frame for TITAN root quaternion: forward (-Y), left (+X), up (+Z)."""
    return q@V((0,-1,0)),q@V((1,0,0)),q@V((0,0,1))
def t_reset():
    for p in ta.pose.bones:
        m,b=TB[p.name];p.rotation_mode=m;p.matrix_basis=b
    for n in ('foot_l','foot_r'):tbone(n).matrix_basis=M.Identity(4)   # flat soles (tbase had pitched ankles)
    U()
def tpose(loc,q,lean=0.,twist=0.,side=0.,head=0.,feet=None,sword=None,off=None,off_pole=None,sword_pole=None,neck=0.):
    """feet: {'L':world,'R':world} ankle targets (CTRL_Foot_IK). sword: dict(center=world point of grip centre,
    axis=world blade (+Y local) axis, flat=world hint for local X). off: world target for left wrist."""
    T.location=V(loc);T.rotation_mode='QUATERNION';T.rotation_quaternion=q;U()
    t_reset()
    fw,lf,up=t_axes(q)
    for n,w in [('spine_02',.40),('spine_03',.35),('spine_04',.25)]:
        p=tbone(n);rot_world(ta,p,lf,lean*w);rot_world(ta,p,up,twist*w);rot_world(ta,p,fw,side*w)
    if head or neck:rot_world(ta,tbone('neck_01'),lf,neck);rot_world(ta,tbone('head'),lf,head-lean*.25)
    if feet:
        for s in 'LR':
            if feet.get(s) is not None:goal(ta,ta.pose.bones['CTRL_Foot_IK.'+s],feet[s])
        U()
    flat_feet()
    K,tws=titan_K()
    if sword:
        qq=frame_q(sword['axis'],sword.get('flat',fw),'y')
        WS=M.Translation(V(sword['center']))@qq.to_matrix().to_4x4()@M.Diagonal((*tws,1))
        WH=WS@K.inverted()
        u,l,h=[tbone(n+'_r') for n in ['upperarm','lowerarm','hand']]
        arm(ta,u,l,h,WH.translation,sword_pole if sword_pole is not None else V(loc)-lf*1.4+up*1.2-fw*.4)
        orient(ta,h,WH.to_quaternion())
    if off is not None:
        ul,ll,hl=[tbone(n+'_l') for n in ['upperarm','lowerarm','hand']]
        arm(ta,ul,ll,hl,off,off_pole if off_pole is not None else V(loc)+lf*1.4+up*1.2-fw*.2);U()
    for s in 'lr':
        c=tbone('clavicle_'+s);p=tbone('upperarm_'+s);a=ta.pose.bones['CTRL_Armor.'+s.upper()]
        dc=(c.matrix.to_3x3()@c.bone.matrix_local.to_3x3().inverted()).to_quaternion();du=(p.matrix.to_3x3()@p.bone.matrix_local.to_3x3().inverted()).to_quaternion()
        aq=dc.slerp(du,.45);a.matrix=M.Translation(p.head)@aq.to_matrix().to_4x4()@M.Translation(-a.bone.head_local)@a.bone.matrix_local
    U()
def flat_feet(on=True):
    """soles parallel to the armature rest (standing) orientation, i.e. flat on the ground for an upright root."""
    for n in ('foot_l','foot_r'):
        p=tbone(n);p.matrix=M.Translation(p.head)@p.bone.matrix_local.to_3x3().to_4x4();U()
def tkey(f):
    key(T,f,['location','rotation_quaternion','scale'])
    for p in ta.pose.bones:
        if p.name.startswith(TKEY):key(p,f,['location','rotation_quaternion','scale'])
def titan_paths(dp):
    return dp.startswith('pose.bones') and any(('pose.bones["'+p.name+'"]') in dp for p in ta.pose.bones if p.name.startswith(TKEY))
def thand():return head_w(ta,tbone('hand_r'))
def tpt(n):return head_w(ta,tbone(n))
# ---------------------------------------------------------------- heroes (MMD rigs; forward -Y, left +X)
HERO_BONES=['上半身','上半身2','首','頭','左腕','右腕','左ひじ','右ひじ','左手首','右手首','左足ＩＫ','右足ＩＫ','左つま先ＩＫ','右つま先ＩＫ']
def hb(tag,n):return H[tag][1].pose.bones[n]
def hpt(tag,n):return head_w(H[tag][1],hb(tag,n))
def hero(tag,loc,q,lean=0.,twist=0.,side=0.,head=0.,feet=None,main=None,main_pole=None,off=None,off_pole=None,prop_q=None,headturn=0.):
    """main: world wrist target of the weapon hand (L: right, D: left). prop_q: world quaternion of the prop.
    feet: {'左':world,'右':world} ankle IK targets."""
    r,ar,m,p,w=H[tag];r.location=V(loc);r.rotation_mode='QUATERNION';r.rotation_quaternion=q;r.scale=(1,1,1);U()
    for n in HERO_BONES:
        if n in ar.pose.bones:b=ar.pose.bones[n];b.rotation_mode='QUATERNION';b.matrix_basis=M.Identity(4)
    U()
    fw,lf,up=q@V((0,-1,0)),q@V((1,0,0)),q@V((0,0,1))
    for n,wt in [('上半身',.6),('上半身2',.4)]:
        b=hb(tag,n);rot_world(ar,b,lf,lean*wt);rot_world(ar,b,up,twist*wt);rot_world(ar,b,fw,side*wt)
    if head or headturn:rot_world(ar,hb(tag,'頭'),lf,head-lean*.3);rot_world(ar,hb(tag,'頭'),up,headturn)
    if feet:
        for s in ['左','右']:
            if feet.get(s) is not None:goal(ar,hb(tag,s+'足ＩＫ'),feet[s])
        U()
    mh,oh=('左','右') if tag=='D' else ('右','左')
    if main is not None:arm(ar,hb(tag,mh+'腕'),hb(tag,mh+'ひじ'),hb(tag,mh+'手首'),main,main_pole if main_pole is not None else V(main)+up*.1+(lf if mh=='左' else -lf)*.4)
    if off is not None:arm(ar,hb(tag,oh+'腕'),hb(tag,oh+'ひじ'),hb(tag,oh+'手首'),off,off_pole if off_pole is not None else V(off)+(lf if oh=='左' else -lf)*.4)
    U()
    if prop_q is not None:place_prop(tag,prop_q)
def place_prop(tag,qw):
    r,ar,m,p,w=H[tag];hand=hb(tag,'左手首' if tag=='D' else '右手首')
    scale={'D':1.32,'E':.86,'L':1.0}[tag]
    palm=head_w(ar,hand)+(ar.matrix_world.to_quaternion()@V((0,-.035,0)))
    W=M.Translation(palm-qw@(V(GRIP_LOCAL[tag])*scale))@qw.to_matrix().to_4x4()@M.Diagonal((scale,scale,scale,1))
    p.rotation_mode='QUATERNION';p.matrix_basis=(ar.matrix_world@hand.matrix).inverted()@W;U()
def hkey(tag,f):
    r,ar,m,p,w=H[tag];key(r,f,['location','rotation_quaternion','scale'])
    for n in HERO_BONES:
        if n in ar.pose.bones:key(ar.pose.bones[n],f,['location','rotation_quaternion','scale'])
    key(p,f,['location','rotation_quaternion','scale'])
def hero_paths(tag):
    names=['pose.bones["%s"]'%n for n in HERO_BONES]
    return lambda dp:any(dp.startswith(n) for n in names)
def L_sword_q(d,flat=(0,1,0)):
    """greatsword: blade along local -X, local Y = flat normal (thin axis)."""
    return frame_q(-V(d),flat,'x')
def D_shield_q(front,up=(0,0,1)):
    """shield: front face local -Y, local Z up-ish (shield extends along local -Z from grip)."""
    f=V(front).normalized();u=V(up)-f*f.dot(V(up));u.normalize()
    y=-f;z=u;x=y.cross(z)    # identity == build.py body-aligned shield (front -Y, clover up +Z)
    return M((x,y,z)).transposed().to_quaternion()
# ---------------------------------------------------------------- geometry / BVH (same as qa4)
def geom(obs):
    dg=bpy.context.evaluated_depsgraph_get();vs=[];fs=[];off=0
    for o in obs:
        if o.hide_render:continue
        ev=o.evaluated_get(dg);me=ev.data;me.calc_loop_triangles()
        v=np.empty(len(me.vertices)*3,dtype=np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
        mat=np.array(ev.matrix_world);v=np.einsum('ij,kj->ik',v,mat[:3,:3])+mat[:3,3]
        tri=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tri)
        if len(v) and len(tri):vs.append(v);fs.append(tri.reshape(-1,3)+off);off+=len(v)
    if not vs:return None
    v=np.concatenate(vs);t=np.concatenate(fs);return [v,t,v.min(0),v.max(0),None]
def geom_force(obs):
    """same as geom but ignores hide_render (used while a character is hidden in the build pass)."""
    hid=[(o,o.hide_render) for o in obs]
    for o,_ in hid:o.hide_render=False
    g=geom(obs)
    for o,h in hid:o.hide_render=h
    return g
def tree(g):
    if g[4] is None:g[4]=BVHTree.FromPolygons(g[0].tolist(),g[1].tolist(),all_triangles=True)
    return g[4]
def overlap(a,b):
    if a is None or b is None or np.any(a[3]<b[2]) or np.any(b[3]<a[2]):return 0
    return len(tree(a).overlap(tree(b)))
def distance(a,b):
    if a is None or b is None:return None
    return min(min(tree(b).find_nearest(V(v))[3] for v in a[0]),min(tree(a).find_nearest(V(v))[3] for v in b[0]))
def own_weapon(k,g):
    if g is None:return None
    p=H[k][3];grip=np.array(p.matrix_world@V(GRIP_LOCAL[k]));v,t=g[0],g[1]
    tt=t[np.linalg.norm(v[t].mean(1)-grip,axis=1)>.16]
    if len(tt)==0:return None
    return [v,tt,v.min(0),v.max(0),None]
def G(tag,what):
    if tag=='T':return geom_force(TBODY if what=='body' else TSW_ALL if what=='weapon' else TSW_BLADE)
    r,ar,m,p,w=H[tag]
    return geom_force([m] if what=='body' else [w])
def self_hits(tag):
    if tag=='T':return overlap(G('T','body'),G('T','blade'))
    return overlap(G(tag,'body'),own_weapon(tag,G(tag,'weapon')))
def lowest(tag):
    g=G(tag,'body');return float(g[0][:,2].min())
# ---------------------------------------------------------------- debug stills
def dbg_still(path,loc,target,lens=35,res=(480,270),spp=4):
    d=bpy.data.cameras.get('R3DBG') or bpy.data.cameras.new('R3DBG');c=O.get('R3DBG')
    if c is None:c=O.new('R3DBG',d);S.collection.objects.link(c)
    c.location=V(loc);c.rotation_mode='QUATERNION';c.rotation_quaternion=(V(target)-V(loc)).to_track_quat('-Z','Y');d.lens=lens
    old=S.camera;mk=[(m,m.camera) for m in S.timeline_markers if m.camera]
    for m,_ in mk:m.camera=c
    S.camera=c;S.render.resolution_x,S.render.resolution_y=res;S.eevee.taa_render_samples=spp
    S.render.filepath=str(path);bpy.ops.render.render(write_still=True)
    for m,cc in mk:m.camera=cc
    S.camera=old
