"""A shot-limited acting layer for Lindverne waiting out the Titan's reading."""
import math
import bpy
from mathutils import Quaternion, Vector
import wanzhou_readpaper as pose

# Frame, weight on left leg, head yaw, head tilt, sidelong eyes, toe tap.
BEATS=[
 (852,0,0,0,0,0),(861,0,0,0,0,0),(873,0,0,0,0,0),(884,.10,8,0,4,0),
 (894,.28,15,2,8,0),(905,.65,25,3,10,0),(915,1,23,5,7,0),
 (920,1,19,6,1,0),(924,1,12,7,-5,1),(927,1,10,7,-6,.2),
 (930,1,10,7,-6,0),(938,1,10,6,-3,0),(946,1,17,5,6,0),
 (954,1,17,5,6,0)]


def local_delta(bone,angles):
    r=bone.bone.matrix_local.to_quaternion()
    x,y,z=map(math.radians,angles)
    return r.inverted()@Quaternion((0,0,1),z)@Quaternion((0,1,0),y)@Quaternion((1,0,0),x)@r


def apply(scene):
    initial=scene.frame_current
    rig=scene.objects['林德薇恩_arm']
    keys=scene.objects['林德薇恩_mesh'].data.shape_keys
    bones=rig.pose.bones
    face={'じと目':.66,'怒り左':.30,'怒り右':.16,'口角下げ':.24}
    names=['センター','首','頭','両目','上半身','右足ＩＫ','左手首']
    base={}
    for f,*_ in BEATS:
        scene.frame_set(f)
        base[f]=({n:(bones[n].rotation_quaternion.copy(),bones[n].location.copy()) for n in names},
                 {n:keys.key_blocks[n].value for n in face},
                 {n:(rig.matrix_world@bones[n].head).copy() for n in ('右手首','左手首')})
    ac=pose.overlay(rig)
    facial=pose.overlay(keys)
    for f,load,yaw,tilt,eyes,tap in BEATS:
        scene.frame_set(f)
        rest,morph,wrist=base[f]
        off=Vector((.105*load,-.012*load,-.018*load))
        centre=bones['センター']
        centre.location=rest['センター'][1]+centre.bone.matrix_local.to_quaternion().inverted()@off
        pose.key(centre,'location',f)
        for n,ang in [('上半身',(0,-4.5*load,-5*load)),
                      ('首',(1.4*load,tilt*.35,yaw*.38)),('頭',(-2.5*load,tilt*.65,yaw*.62)),
                      ('両目',(-1.5*load,0,eyes)),('右足ＩＫ',(-13*tap,0,0))]:
            b=bones[n];b.rotation_quaternion=rest[n][0]@local_delta(b,ang)
            pose.key(b,'rotation_quaternion',f)
        foot=bones['右足ＩＫ']
        foot.location=rest['右足ＩＫ'][1]+foot.bone.matrix_local.to_quaternion().inverted()@Vector((0,.008*tap,.017*tap))
        pose.key(foot,'location',f)
        pose.update()
        # Keep the sword hand seated at its independently animated handle.
        facing=rig.matrix_world.to_quaternion()
        for side,target,pole in [('右',wrist['右手首'],(-.58,.22,-.30)),
                                 ('左',wrist['左手首'].lerp(rig.matrix_world@Vector((.285,-.112,.93)),load),(.94,.20,-.06))]:
            pose.arm_pose(rig,side,target,facing@Vector(pole),f)
        b=bones['左手首']
        b.rotation_quaternion=rest['左手首'][0]@local_delta(b,(-5*load,-7*load,8*load))
        pose.key(b,'rotation_quaternion',f)
        for n,end in face.items():
            shape=keys.key_blocks[n]
            shape.value=morph[n]*(1-load)+end*load
            shape.keyframe_insert(data_path='value',frame=f,group='Impatient sidelong look')
    for owner,action in [(rig,ac),(keys,facial)]:
        pose.finish(owner,action)
        owner.animation_data.nla_tracks[-1].name='S25 impatient wait'
    scene.frame_set(initial)
    print('IMPATIENT_WAIT',len(BEATS),list(face))
