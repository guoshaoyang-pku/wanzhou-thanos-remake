"""SEG4 round3 choreography: per-shot world-space targets for TITAN / Lindverne / Dracaene.
Every frame of a reworked shot is keyed (no sparse-key interpolation can re-introduce crossings).
Beats/directions follow the source frames (see REPORT.md shot table)."""
import math
from mathutils import Vector as V,Quaternion as Q
from r3lib import *
PO=V((.584,-.584,1.83))           # TITAN pelvis offset from TITAN_ROOT in tbase pose (calib2)
T_ANKLE=.265                       # foot IK z giving flat sole at ~0.01 (flat_feet, measured)
def troot(pelvis,q):return V(pelvis)-q@PO
def tfeet(ground,q,half=.34,stride=0.,lift=(0,0),slideL=V(),slideR=V()):
    fw,lf,up=t_axes(q);g=V(ground);g.z=0
    return {'L':g+lf*half+fw*stride+V((0,0,T_ANKLE+lift[0]))+slideL,'R':g-lf*half-fw*stride+V((0,0,T_ANKLE+lift[1]))+slideR}
def tpoles(ground,q):
    fw,lf,up=t_axes(q);g=V(ground);g.z=0
    goal(ta,ta.pose.bones['CTRL_Knee_Pole.L'],g+lf*.45+fw*1.4+up*1.0);goal(ta,ta.pose.bones['CTRL_Knee_Pole.R'],g-lf*.45+fw*1.4+up*1.0);U()
def T_stand(f,ground,yaw,ph=1.55,lean=0.,twist=0.,side=0.,stride=0.,half=.34,sword=None,off=None,off_pole=None,sword_pole=None,head=0.,feet=None,pitch=0.):
    q=qz(yaw)@qx(pitch);fw,lf,up=t_axes(qz(yaw));g=V(ground);g.z=0
    pel=g+V((0,0,ph))
    T.location=troot(pel,q);T.rotation_quaternion=q;U();t_reset();tpoles(g,qz(yaw))
    ft=feet or tfeet(g,qz(yaw),half,stride)
    # re-run full pose with explicit feet (tpose resets bones, so poles are set again afterwards)
    tpose(troot(pel,q),q,lean=lean,twist=twist,side=side,head=head,feet=ft,sword=sword,off=off,off_pole=off_pole,sword_pole=sword_pole)
    tpoles(g,qz(yaw))
    for s in 'LR':goal(ta,ta.pose.bones['CTRL_Foot_IK.'+s],ft[s])
    U()
    return q
HR=1.0  # hero helpers
def hfeet(tag,root,q,half=.11,fwd=(0.,0.),lift=(0.,0.)):
    fw,lf,up=q@V((0,-1,0)),q@V((1,0,0)),q@V((0,0,1));r=V(root)
    z0={'D':.091,'L':.111,'E':.10}[tag]+.012
    return {'左':r+lf*half+fw*fwd[0]+V((0,0,z0+lift[0])),'右':r-lf*half+fw*fwd[1]+V((0,0,z0+lift[1]))}
def hframe(q):return q@V((0,-1,0)),q@V((1,0,0)),q@V((0,0,1))
def run_feet(tag,root,q,phase,stride=.62,lift=.29,half=.11):
    fw,lf,up=hframe(q);r=V(root);r.z=0;z0={'D':.091,'L':.111,'E':.10}[tag]+.012;out={}
    for s,off in [('左',0.),('右',.5)]:
        ph=(phase+off)%1
        if ph<.62:y=stride/2-stride*ph/.62;z=0
        else:
            u=(ph-.62)/.38;y=-stride/2+stride*sm(u);z=lift*math.sin(math.pi*u)
        side=half if s=='左' else -half
        out[s]=r+lf*side+fw*y+V((0,0,z0+z))
    return out

def yaw_to(fw):return math.degrees(math.atan2(fw[0],-fw[1]))
def nl(a,b,t):
    v=V(a).normalized().lerp(V(b).normalized(),t)
    return v.normalized() if v.length>1e-6 else V(b).normalized()
def vtrack(f,ks):
    """normalized-lerp of direction knots with smoothstep spans."""
    if f<=ks[0][0]:return V(ks[0][1]).normalized()
    for (a,x),(b,y) in zip(ks,ks[1:]):
        if f<=b:return nl(x,y,sm((f-a)/(b-a)))
    return V(ks[-1][1]).normalized()
def loc3(o,fr,x):
    """local (forward,right,up) -> world vector for frame triple fr=(fw,lf,up)"""
    fw,lf,up=fr;return fw*x[0]-lf*x[1]+up*x[2]
