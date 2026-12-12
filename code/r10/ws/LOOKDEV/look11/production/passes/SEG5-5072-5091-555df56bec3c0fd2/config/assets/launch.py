"""SEG5 S2. Give the charge a grounded push-off before the authored blade close-up."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector as V,Quaternion as Q


def ramp(value,keys):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if value<=b:
            t=max(0.,(value-a)/(b-a));u=t*t*(3-2*t)
            return x+(y-x)*u
    return keys[-1][1]


def insert(s,tracks):
    for name,bone,prop,keys in tracks:
        ob=s.objects[name]
        if bone:ob=ob.pose.bones[bone]
        elif prop=='lens':ob=ob.data
        for f,val in keys:
            setattr(ob,prop,val);ob.keyframe_insert(prop,frame=f)
        path=ob.path_from_id(prop)
        for c in ob.id_data.animation_data.action.fcurves:
            if c.data_path!=path:continue
            for p in c.keyframe_points:
                if 2536<=p.co.x<2548:
                    p.interpolation='LINEAR'
                    if not bone and name.startswith('S2 ') and p.co.x==2545.5:p.interpolation='CONSTANT'
            c.update()


def bake(s,folder):
    rig=s.objects['林德薇恩_arm'];root=s.objects['SB_LINDVERNE'];bones=rig.pose.bones
    cam=s.objects['S2 2536 whip sword lock']
    def pt(n):return rig.matrix_world@bones[n].head
    def ori(n):return (rig.matrix_world@bones[n].matrix).to_quaternion()
    def rec(ob,prop,f,val):
        if isinstance(ob,bpy.types.PoseBone):name,bone=rig.name,ob.name
        else:name,bone=(cam.name if isinstance(ob,bpy.types.Camera) else ob.name),''
        a=tracks.setdefault((name,bone,prop),[])
        if isinstance(val,Q):
            val.normalize()
            if a and Q(a[-1][1]).dot(val)<0:val.negate()
        a.append([f,list(val) if isinstance(val,(V,Q)) else val])
    def rows():return [[*k,v] for k,v in tracks.items()]
    def at(i):
        f=2536+i*.5;s.frame_set(int(f),subframe=f%1);return f
    alpha=[(0,13),(3,17),(8,23),(12,13),(16,0)]
    dx=[(0,-.69),(3,-.73),(6,-.60),(10,-.28),(14,-.04),(16,0)]
    dz=[(0,-.16),(3,-.22),(6,-.17),(10,-.035),(14,.005),(16,0)]
    tracks={};base=[]
    for i in range(25):
        f=at(i);hips=(pt('右足')+pt('左足'))*.5;k=ramp(i,alpha);q=Q((0,1,0),math.radians(k))
        loc=hips+V((ramp(i,dx),0,ramp(i,dz)))+q@(root.location-hips)
        rec(root,'location',f,loc);rec(root,'rotation_quaternion',f,q@root.rotation_quaternion)
        # Preserve the wrist/shaft/ring basis while the torso leans into the thrust.
        h=ori('右手首')
        rec(bones['右手首'],'rotation_quaternion',f,bones['右手首'].rotation_quaternion@h.inverted()@q.inverted()@h)
        # Keep her eyes raised towards the opposing blade.
        h=ori('頭')
        rec(bones['頭'],'rotation_quaternion',f,bones['頭'].rotation_quaternion@h.inverted()@Q((0,1,0),math.radians(-.64*k))@h)
        if i<20:
            u=ramp(i,[(0,0),(4,.02),(12,.72),(19,1)])
            target=V((-.97+.35*u,.17,1.30+.02*u))
            pos=V((-.47+.28*u,-5.15+.24*u,1.53-.035*u))
            rot=(target-pos).to_track_quat('-Z','Y');lens=32.5+1.*u
        else:pos,rot,lens=cam.location.copy(),cam.rotation_quaternion.copy(),cam.data.lens
        rec(cam,'location',f,pos);rec(cam,'rotation_quaternion',f,rot);rec(cam.data,'lens',f,lens)
        base.append({side:(pt(side+'足首').copy(),bones[side+'足ＩＫ'].location.copy()) for side in '右左'})
    data=rows();insert(s,data)
    tracks={}
    for i in range(25):
        f=at(i)
        for side in '右左':
            foot=bones[side+'足ＩＫ'];orig,raw=base[i][side]
            if side=='左':
                x=ramp(i,[(0,-3.32),(6,-3.32),(10,-3.24),(14,-2.86),(19,-2.43),(24,orig.x)])
                y=.15;z=ramp(i,[(0,.123),(6,.124),(9,.18),(14,.38),(19,.32),(24,orig.z)])
            else:
                x=ramp(i,[(0,-2.70),(4,-2.69),(7,-2.57),(12,-2.07),(16,-1.82),(19,-1.80),(24,orig.x)])
                y=-.15;z=ramp(i,[(0,.123),(4,.12),(8,.27),(12,.43),(16,.32),(19,.21),(24,orig.z)])
            z+=ramp(i,[(0,.016),(2,.024),(4,.030),(6,.015),(8,0)])
            if i>=20:x,y,z=orig
            u=ramp(i,[(19,0),(20,1)])
            y=y*(1-u)+orig.y*u
            inv=(rig.matrix_world@foot.matrix@foot.matrix_basis.inverted()).to_3x3().inverted()
            rec(foot,'location',f,raw+inv@(V((x,y,z))-pt(side+'足首')))
    data+=rows();insert(s,rows())
    (folder/'launch.json').write_text(json.dumps(data,separators=(',',':')))


def apply(scene):
    if scene.get('look11_charge_start'):return
    assert scene.get('look8_lock')
    insert(scene,json.loads(Path(__file__).with_name('launch.json').read_text()))
    scene['look11_charge_start']=True
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
