"""Framing solver (Blender side). Places a camera so that a world point set projects to a target
screen box (u right, v down, 0..1). Fixed lens; camera direction given; iterate distance + aim.
Shared by SEG3/SEG4 round2 scripts."""
import bpy,math,numpy as np
from mathutils import Vector as V,Quaternion as Q,Matrix as M
Z=V((0,0,1))
SW=36.0;SH=36.0*9/16

def mesh_pts(objs,step=7):
    dg=bpy.context.evaluated_depsgraph_get();out=[]
    for o in objs:
        e=o.evaluated_get(dg);me=e.data;n=len(me.vertices)
        if n==0:continue
        a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)[::step]
        mw=np.array(e.matrix_world,dtype=np.float64);out.append(a@mw[:3,:3].T+mw[:3,3])
    return np.concatenate(out) if out else np.zeros((0,3))

_alpha_cache={}
def alpha_mask(o,thr=.5,flip=False):
    """Vertex indices whose texture alpha (first image node of their material) is visible."""
    key=(o.name,flip)
    if key in _alpha_cache:return _alpha_cache[key]
    me=o.data;uv=me.uv_layers.active.data;vis=np.zeros(len(me.vertices),bool);imgs={}
    for i,m in enumerate(me.materials):
        im=next((n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image),None) if m and m.use_nodes else None
        if im:
            w,h=im.size;px=np.empty(w*h*4,np.float32);im.pixels.foreach_get(px);imgs[i]=(w,h,px.reshape(h,w,4)[:,:,3])
    for p in me.polygons:
        t=imgs.get(p.material_index)
        for li,vi in zip(p.loop_indices,p.vertices):
            if t is None:vis[vi]=True;continue
            w,h,a=t;u,v=uv[li].uv;v=1-v if flip else v
            if a[int(min(h-1,max(0,(v%1)*h))),int(min(w-1,max(0,(u%1)*w)))]>thr:vis[vi]=True
    _alpha_cache[key]=vis;return vis

def mesh_pts_alpha(o,flip=False):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.data;n=len(me.vertices)
    a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
    vis=alpha_mask(o,flip=flip)
    mw=np.array(e.matrix_world,dtype=np.float64);return a[vis]@mw[:3,:3].T+mw[:3,3]

def project(P,C,q,lens):
    R=np.array(q.to_matrix(),dtype=np.float64);pc=(P-np.array(C))@R  # world->cam: R^T (p-C)
    z=-pc[:,2];ok=z>0.05;pc=pc[ok];z=z[ok]
    u=.5+pc[:,0]/z*lens/SW;v=.5-pc[:,1]/z*lens/SH
    return u,v

def bbox(P,C,q,lens):
    u,v=project(P,C,q,lens)
    if len(u)==0:return None
    return (float(u.min()),float(v.min()),float(u.max()),float(v.max()))

def clip_bbox(b):
    if b is None:return None
    u0,v0,u1,v1=b
    if u1<0 or u0>1 or v1<0 or v0>1:return None
    return (max(0,u0),max(0,v0),min(1,u1),min(1,v1))

def look(C,Qp,aim,lens,roll):
    base=(V(Qp)-V(C)).to_track_quat('-Z','Y')@Q(Z,math.radians(roll))
    ray=V(((aim[0]-.5)*SW/lens,(.5-aim[1])*SH/lens,-1)).normalized()
    return base@ray.rotation_difference(V((0,0,-1)))

def dirvec(az,el):
    az=math.radians(az);el=math.radians(el)
    return V((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))

def solve(P,box,d,lens,roll=0.0,fit='h',dist=None,iters=14):
    """box=(u0,v0,u1,v1) target (may exceed 0..1 for parts out of frame). d: unit vector subject->camera."""
    P=np.asarray(P,np.float64);lo=P.min(0);hi=P.max(0);ctr=V(((lo+hi)/2).tolist())
    d=V(d).normalized();tu=(box[0]+box[2])/2;tv=(box[1]+box[3])/2
    tw=box[2]-box[0];th=box[3]-box[1]
    if dist is None:
        ext=float(np.linalg.norm(hi-lo));dist=max(.3,ext/max(.05,th)*lens/SH*0.8)
    aim=[tu,tv]
    for i in range(iters):
        C=ctr+d*dist;q=look(C,ctr,aim,lens,roll);b=bbox(P,C,q,lens)
        if b is None:dist*=1.5;continue
        mw=b[2]-b[0];mh=b[3]-b[1]
        if fit=='h':s=mh/th
        elif fit=='w':s=mw/tw
        else:s=math.sqrt((mh/th)*(mw/tw))
        s=max(.4,min(2.5,s));dist*=s**0.9
        C=ctr+d*dist;q=look(C,ctr,aim,lens,roll);b=bbox(P,C,q,lens)
        if b is None:continue
        aim[0]+=tu-(b[0]+b[2])/2;aim[1]+=tv-(b[1]+b[3])/2
    C=ctr+d*dist;q=look(C,ctr,aim,lens,roll)
    return C,q,bbox(P,C,q,lens)

def aim(P,C,box,lens,roll=0.0,iters=8):
    """Fixed camera position: rotate so the point set's box centre lands on the target centre."""
    P=np.asarray(P,np.float64);ctr=V(((P.min(0)+P.max(0))/2).tolist());C=V(C)
    tu=(box[0]+box[2])/2;tv=(box[1]+box[3])/2;a=[tu,tv]
    for i in range(iters):
        q=look(C,ctr,a,lens,roll);b=bbox(P,C,q,lens)
        if b is None:break
        a[0]+=tu-(b[0]+b[2])/2;a[1]+=tv-(b[1]+b[3])/2
    q=look(C,ctr,a,lens,roll);return C,q,bbox(P,C,q,lens)

def keycam(cam,f,C,q,lens):
    cam.rotation_mode='QUATERNION';cam.location=C;cam.rotation_quaternion=q;cam.data.lens=lens
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)

def clear_cam_keys(cam,f0,f1):
    for ad in (cam.animation_data,cam.data.animation_data):
        if not ad or not ad.action:continue
        for fc in ad.action.fcurves:
            for k in [k for k in fc.keyframe_points if f0-.5<=k.co.x<=f1+.5][::-1]:fc.keyframe_points.remove(k)

def smooth(t):t=max(0.,min(1.,t));return t*t*(3-2*t)

def hold_constant(o,f_prev,f_new,setter):
    """Key o's current (evaluated at f_prev) state at f_prev, then setter() new state keyed at f_new, constant step."""
    s=bpy.context.scene;s.frame_set(f_prev)
    props=('location','rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler','scale')
    for p in props:o.keyframe_insert(p,frame=f_prev)
    s.frame_set(f_new);setter()
    for p in props:o.keyframe_insert(p,frame=f_new)
    # remove keys strictly after f_new so the new state holds through the segment
    for fc in o.animation_data.action.fcurves:
        for k in [k for k in fc.keyframe_points if k.co.x>f_new+.5][::-1]:fc.keyframe_points.remove(k)
        for k in fc.keyframe_points:
            if abs(k.co.x-f_prev)<.5:k.interpolation='CONSTANT'
