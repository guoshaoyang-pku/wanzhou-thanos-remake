import math
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector as V,Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view
from stance import insert
X,Y,Z=(V((1,0,0)),V((0,1,0)),V((0,0,1)))
rad=math.radians
def ease(a,b,t):
    x=max(0,min(1,(t-a)/(b-a)));return x*x*(3-2*x)
def line(t,keys):
    for (a,v),(b,w) in zip(keys,keys[1:]):
        if t<=b:return v+(w-v)*ease(a,b,t)
    return keys[-1][1]
def sample(s,i):s.frame_set(2605+i//2,subframe=.5*(i%2))
def ankle(side,t):
    if side=='右':
        u=ease(0,5,t);return V((-1.52+.257*u,-.168-.040*u,.188+.135*(1-u)))
    u=ease(0,10,t);return V((-1.93+.124*u,.089+.045*u,.188+.14*(1-u)+.055*math.sin(math.pi*u)))
def gap(side,t):
    return .0005+(.118*(1-ease(0,5,t)) if side=='右' else .13*(1-ease(0,10,t))+.032*math.sin(math.pi*ease(0,10,t)))
def world_coords(s):
    ob=s.objects['林德薇恩_mesh'].evaluated_get(bpy.context.evaluated_depsgraph_get());m=np.array(ob.matrix_world)
    xyz=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3)@m[:3,:3].T+m[:3,3]
def shoe_indices(s):
    sample(s,0);ob=s.objects['林德薇恩_mesh']
    oe=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    ids=sorted({i for p in oe.data.polygons if p.material_index in (26,27,55) for i in p.vertices})
    xyz=world_coords(s)[ids]
    A=s.objects['林德薇恩_arm'];right=np.array(A.matrix_world@A.pose.bones['右足首'].head);left=np.array(A.matrix_world@A.pose.bones['左足首'].head)
    select=np.linalg.norm(xyz-right,axis=1)<np.linalg.norm(xyz-left,axis=1)
    return {'右':np.array(ids)[select],'左':np.array(ids)[~select]}
def solve(s,folder):
    o=s.objects;A=o['林德薇恩_arm'];b=A.pose.bones;L=o['SB_LINDVERNE'];cam=o['S3 2605 reverse lock'];ring=o['SEG5 spinning ring / sword-local']
    def pt(n):return A.matrix_world@b[n].head
    def ori(n):return (A.matrix_world@b[n].matrix).to_quaternion()
    keys={};refs=[]; savedq=[]
    def key(ob,p,val):
        is_bone=isinstance(ob,bpy.types.PoseBone);name=ob.id_data.name if is_bone else ob.name
        seq=keys.setdefault((name,ob.name if is_bone else '',p),[])
        if isinstance(val,Q):
            val=val.normalized()
            if seq and Q(seq[-1][1]).dot(val)<0:val.negate()
        seq.append([f,list(val) if isinstance(val,(V,Q)) else val])
    def rows():return [[*k,v] for k,v in keys.items()]
    def turn(name,delta):
        q=ori(name);key(b[name],'rotation_quaternion',b[name].rotation_quaternion@q.inverted()@delta@q)
    ind=shoe_indices(s)
    for i in range(160):
        sample(s,i);t=i*.5;f=2605+t
        rp=ring.matrix_world.translation.copy();rq=ring.matrix_world.to_quaternion()
        head=pt('頭');a=pt('右腕');e=pt('右ひじ');w=pt('右手首')
        refs.append(list(rp));savedq.append(list(rq))
        # Rotate shaft at the centre of the rotating weapon. A separate motor
        # compensation restores the disk's exact original phase and teeth.
        n=rq@X;d=rp-w
        rise=(1.34-w.z)*ease(57,79,t)
        lo=-.48;hi=.48
        for _ in range(18):
            mid=(lo+hi)*.5
            if (rp-Q(n,mid)@d).z < w.z+rise:lo=mid
            else:hi=mid
        if abs((rp-Q(n,mid)@d).z-w.z-rise)>.006:
            lo=-.48;hi=.48
            for _ in range(18):
                mid=(lo+hi)*.5
                if (rp-Q(n,mid)@d).z>w.z+rise:lo=mid
                else:hi=mid
        shaft=Q(n,mid);jw=rp-shaft@d
        lean=line(t,[(0,20),(5,27),(10,15),(16,18),(24,24),(30,26),(40,16),(47,19),(56,24),(65,17),(73,19),(79.5,10)])
        face=line(t,[(0,-4),(12,1),(32,-4),(48,3),(65,-2),(79.5,10)])
        qr=Q(Z,rad(face))@Q(Y,rad(lean))@Q(Z,rad(90));delta=qr@L.rotation_quaternion.inverted()
        centre=(pt('右足')+pt('左足'))*.5
        hrel=delta@(a-centre)
        extension=line(t,[(0,.30),(6,.275),(15,.315),(23,.32),(30,.245),(40,.26),(46,.315),(58,.235),(67,.29),(74,.315),(79.5,.33)])
        hips=jw-hrel-V((extension,-.10,0))
        hips.y=jw.y+.16
        hips.z=line(t,[(0,.82),(6,.725),(11,.75),(18,.77),(28,.73),(35,.76),(47,.78),(58,.735),(70,.748),(79.5,.748)])
        U=delta@(e-a);F=delta@(w-e)
        vec=jw-(hips+hrel);length=min(U.length+F.length-.006,vec.length)
        if length<vec.length:hips+=vec.normalized()*(vec.length-length)
        direction=vec.normalized()
        proj=(length**2+U.length_squared-F.length_squared)/(2*length)
        pole=V((-.19,-.58,-1.0));pole=(pole-direction*pole.dot(direction)).normalized()
        want=direction*proj+pole*math.sqrt(max(.000001,U.length_squared-proj*proj))
        qu=U.rotation_difference(want);qe=(qu@F).rotation_difference(direction*length-want)@qu
        turn('右腕',delta.inverted()@qu@delta)
        turn('右ひじ',delta.inverted()@qu.inverted()@qe@delta)
        turn('右手首',delta.inverted()@qe.inverted()@shaft)
        key(b['頭'],'rotation_quaternion',Q(X,rad(-lean-18))@Q(Y,rad(-face*.25)))
        key(L,'rotation_quaternion',qr);key(L,'location',hips+delta@(L.location-centre))
        # Stable low side coverage. Both soles and the head of the heavier
        # opponent stay on screen during the bracing action.
        u=ease(0,13,t);finish=ease(48,79,t)
        tar=V((-.13+.08*finish,.19,1.34-.045*u+.018*finish))
        cam_pos=V((-.38+.30*u,-5.88-.16*finish,1.45+.18*u))
        bank=rad(2.8-2.0*u-2.8*finish)
        key(cam,'location',cam_pos);key(cam,'rotation_quaternion',(tar-cam_pos).to_track_quat('-Z','Y')@Q(Z,bank))
        key(cam,'lens',37.5-.05*finish);key(cam,'shift_x',0.);key(cam,'shift_y',0.)
    output=rows();insert(s,output)
    for iteration in range(4):
        keys={}
        for i in range(160):
            sample(s,i);f=2605+i*.5;t=i*.5
            if iteration==0:
                q=ring.matrix_world.to_quaternion()
                key(ring,'rotation_quaternion',ring.rotation_quaternion@q.inverted()@Q(savedq[i]))
            xyz=world_coords(s) if iteration>=2 else None
            for side in '右左':
                bone=b[side+'足ＩＫ']
                inv=(A.matrix_world@bone.matrix@bone.matrix_basis.inverted()).to_3x3().inverted()
                change=ankle(side,t)-pt(side+'足首')
                if iteration>=2:change.z=gap(side,t)-float(xyz[ind[side],2].min())
                key(bone,'location',bone.location+inv@change)
        chunk=rows();insert(s,chunk)
        if iteration==0:output.extend(x for x in chunk if x[0]==ring.name)
    output.extend(chunk)
    (folder/'stance.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')))
    (folder/'reference.json').write_text(json.dumps({'centre':refs,'orientation':savedq}))
def audit(s,folder):
    A=s.objects['林德薇恩_arm'];b=A.pose.bones;ring=s.objects['SEG5 spinning ring / sword-local']
    ref=json.loads((folder/'reference.json').read_text());out=[];ind=shoe_indices(s)
    for i in range(160):
        sample(s,i);vv=world_coords(s);feet={};cam=s.camera
        for side in '右左':
            sole=vv[ind[side]];j=np.argmin(sole[:,2]);ankle_world=A.matrix_world@b[side+'足首'].head
            feet[side]={'z':float(sole[j,2]),'ankle':list(ankle_world),'sole':sole[j].tolist(),'uv':list(world_to_camera_view(s,cam,V(sole[j])))[:2]}
        out.append({'tick':5210+i,'feet':feet,'wrist':list(A.matrix_world@b['右手首'].head),'head_uv':list(world_to_camera_view(s,cam,A.matrix_world@b['頭'].head))[:2],
                     'hub_error':(ring.matrix_world.translation-V(ref['centre'][i])).length,
                     'phase_error_rad':min(math.tau-abs(ring.matrix_world.to_quaternion().rotation_difference(Q(ref['orientation'][i])).angle),abs(ring.matrix_world.to_quaternion().rotation_difference(Q(ref['orientation'][i])).angle))})
    (folder/'stance-audit.json').write_text(json.dumps(out))
