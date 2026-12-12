"""Bake the strike, asynchronous foot response and shot-local reframing at native 60 Hz."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view

s=bpy.context.scene;T=s.objects['TITAN_ROOT'];A=s.objects['TITAN_RIG'];cam=s.objects['SEG4_C08'];hero=s.objects['林德薇恩_arm']
def bone(n):return next(b for b in A.pose.bones if b.name==n or b.name.startswith(n+'_'))
def channel(b,p):return b,p
def curve(t,keys):
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<=b:
            u=(t-a)/(b-a);return x+(y-x)*(u*u*(3-2*u))
    return keys[-1][1]
def points(*a):return list(zip(a[::2],a[1::2]))
def pos(t):return V((curve(t,points(4380,0,4403,-.012,4408,-.018,4410,.009,4416,.13,4425,.32,4435,.44,4444,.40,4460,.39)),
                      curve(t,points(4406,0,4422,.035,4435,.065,4460,.06)),
                      curve(t,points(4404,0,4409,-.016,4416,.035,4422,.002,4430,-.085,4436,-.15,4444,-.115,4460,-.125))))
def left_plant(t):
    return V((curve(t,points(4413,0,4418,.025,4430,.402,4436,.465,4460,.465)),
              curve(t,points(4413,0,4429,.055,4436,.065)),
              curve(t,points(4413,0,4421,.107,4425,.115,4430,.068,4434,.004,4436,0))))
def right_plant(t):
    return V((curve(t,points(4436,0,4448,.045,4456,.052)),0,0))
def angle(t):return curve(t,points(4407,0,4410,6,4414,21,4418,22,4424,13,4433,-4,4440,3,4450,5,4460,4.5))
def headangle(t):return curve(t,points(4408,0,4413,-7,4418,8,4422,9,4429,1,4438,-7,4450,-3))
def twist(t):return curve(t,points(4407,0,4416,-8,4424,-7,4436,3,4450,2))
def guard(t):return curve(t,points(4406,0,4411,6,4417,13,4425,5,4436,-3,4451,1.5))
def step_roll(t):return curve(t,points(4413,0,4420,-6,4426,1,4431,5,4436,0))
def vec(v):return list(map(float,v))
spines={'spine_01':.18,'spine_02':.20,'spine_03':.21,'spine_04':.22,'spine_05':.19}
from collections import defaultdict
tracks=defaultdict(list)
first,last=4356,4460
incoming={}
basecam={}
for t in range(first,last+1):
    s.frame_set(t//2,subframe=(t%2)/2)
    dp=pos(t)
    tracks[T.name,'','location'].append([t,vec(T.location+dp)])
    for short in [*spines,'neck_01','head','clavicle_r','upperarm_r']:
        b=bone(short)
        local=b.rotation_quaternion.copy()
        world=(A.matrix_world@b.matrix).to_quaternion()
        if short in spines:pitch,yaw=angle(t)*spines[short],twist(t)*spines[short]
        elif short in ('head','neck_01'):pitch,yaw=headangle(t)*.5,twist(t)*.12
        elif short=='foot_l':pitch,yaw=step_roll(t),0
        else:pitch,yaw=-guard(t)*.32,guard(t)*(.55 if short=='clavicle_r' else .9)
        dq=Q((0,1,0),math.radians(pitch))@Q((0,0,1),math.radians(yaw))
        tracks[A.name,b.name,'rotation_quaternion'].append([t,vec((local@world.inverted()@dq@world).normalized())])
    incoming[t]={}
    for side in ('l','r'):
        for name in ('thigh','calf','foot'):
            b=bone(name+'_'+side)
            m=A.matrix_world@b.matrix
            incoming[t][name+side]=(m.translation.copy(),m.to_quaternion())
    basecam[t]=(cam.data.lens,cam.data.shift_x,cam.data.shift_y,cam.location.copy(),cam.matrix_world.copy())
for side in ('l','r'):
    for con in bone('calf_'+side).constraints:
        if con.type=='IK':con.mute=True
worst=0.
for t in range(first,last+1):
    s.frame_set(t//2,subframe=(t%2)/2)
    T.location=V(tracks[T.name,'','location'][t-first][1]);bpy.context.view_layer.update()
    for side in ('l','r'):
        old=incoming[t]
        h,ht=old['thigh'+side];k,kt=old['calf'+side];a,at=old['foot'+side]
        hip=h+pos(t);target=a+(left_plant(t) if side=='l' else right_plant(t))
        axis=target-hip;dist=axis.length;axis.normalize()
        l1=(k-h).length;l2=(a-k).length
        reach=min(max(dist,abs(l1-l2)+.00001),l1+l2-.00001)
        worst=max(worst,abs(reach-dist))
        target=hip+axis*reach
        pole=(k-h)-axis*(k-h).dot(axis)
        near=(l1*l1-l2*l2+reach*reach)/(2*reach)
        knee=hip+axis*near+pole.normalized()*math.sqrt(max(0,l1*l1-near*near))
        goals=[('thigh',(k-h).rotation_difference(knee-hip)@ht),
               ('calf',(a-k).rotation_difference(target-knee)@kt),
               ('foot',Q((0,1,0),math.radians(step_roll(t) if side=='l' else 0))@at)]
        for n,desired in goals:
            b=bone(n+'_'+side);world=(A.matrix_world@b.matrix).to_quaternion()
            b.rotation_quaternion=(b.rotation_quaternion@world.inverted()@desired).normalized()
            bpy.context.view_layer.update()
            values=tracks[A.name,b.name,'rotation_quaternion'];v=b.rotation_quaternion.copy()
            if values and Q(values[-1][1]).dot(v)<0:v.negate()
            values.append([t,vec(v)])
    # Pull the camera backwards along its view axis to retain a natural perspective.
    # Lateral and vertical shift give the near boot and head room at the instant of recoil.
    lens,sx,sy,cpos,mc=basecam[t]
    cam.location=cpos;cam.data.lens,cam.data.shift_x,cam.data.shift_y=lens,sx,sy
    bpy.context.view_layer.update()
    w=curve(t,points(first,0,4368,.13,4387,.80,4398,1,4460,1))
    head=A.matrix_world@bone('head').head+V((.20*math.sin(math.radians(angle(t))),0,.28))
    floor=(A.matrix_world@bone('foot_l').head);floor.z=-.02
    heropt=hero.matrix_world@hero.pose.bones['頭'].head+V((0,0,.21))
    pts=[head,floor,heropt]
    uv=[world_to_camera_view(s,cam,pt) for pt in pts]
    asp=s.render.resolution_x/s.render.resolution_y
    cx,cy=.5-sx,.5-sy*asp
    def projected(d):
        return [(cx+(v.x-cx)*v.z/(v.z+d),cy+(v.y-cy)*v.z/(v.z+d)) for v in uv]
    lo,hi=0.,9.
    for _ in range(20):
        d=(lo+hi)/2
        xy=projected(d);xs,ys=zip(*xy)
        if max(ys)-min(ys)>.79 or max(xs)-min(xs)>.72:lo=d
        else:hi=d
    dolly=hi*w;uv2=projected(dolly);xs,ys=zip(*uv2)
    # An animated camera may be parented to a non-identity carrier.
    local_dir=(cam.matrix_parent_inverse.inverted().to_3x3()@cam.parent.matrix_world.inverted().to_3x3()@mc.to_quaternion()@V((0,0,1))) if cam.parent else mc.to_quaternion()@V((0,0,1))
    tracks[cam.name,'','location'].append([t,vec(cpos+local_dir*dolly)])
    tracks[cam.name,'','shift_x'].append([t,sx+w*((max(xs)+min(xs))*.5-.52)])
    tracks[cam.name,'','shift_y'].append([t,sy+w*((max(ys)+min(ys))*.5-.50)/asp])
print('WORST_REACH',worst,flush=True)
for track in tracks.values():track.append([4461,track[-1][1]])
out=Path(__file__).with_name('recoil_keys.json')
out.write_text(json.dumps([[*key,values] for key,values in tracks.items()],separators=(',',':')))
print('RECOIL_BAKE',len(tracks),first,4461,flush=True)
