"""Bake the shot from the inherited 3D contact at the disc rim."""
import bpy
import json
import math
from pathlib import Path
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree

V = Vector
Q = Quaternion
X, Y, Z = (V(axis) for axis in [(1, 0, 0), (0, 1, 0), (0, 0, 1)])
RAD = math.radians


def beat(frame, knots):
    for (lo, a), (hi, b) in zip(knots, knots[1:]):
        if frame <= hi:
            t = max(0., (frame - lo) / (hi - lo))
            return a + (b - a) * t * t * (3 - 2*t)
    return knots[-1][1]


def orientation(bone):
    return (bone.id_data.matrix_world @ bone.matrix).to_quaternion()


def position(bone):
    return bone.id_data.matrix_world @ bone.head


def rotation(axis, degrees):
    return Q(axis, RAD(degrees))


def rim_contact(ring, blades):
    vs, faces = [], []
    graph = bpy.context.evaluated_depsgraph_get()
    for part in blades:
        ob = part.evaluated_get(graph)
        k = len(vs)
        vs.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        faces.extend(tuple(k + j for j in p.vertices) for p in ob.data.polygons)
    surface = BVHTree.FromPolygons(vs, faces)
    ring_edge = [ring.matrix_world @ V((0, .56*math.cos(i*math.tau/96), .56*math.sin(i*math.tau/96))) for i in range(96)]
    gap, hit = min(((surface.find_nearest(p)[3], p) for p in ring_edge),key=lambda x:x[0])
    return hit, gap


def solve(s):
    o = s.objects
    titan = o['TITAN_RIG']
    hero = o['林德薇恩_arm']
    root = o['SB_LINDVERNE']
    grip = o['TITAN_SWORD_GRIP']
    ring = o['SEG5 spinning ring / sword-local']
    blades = [child for child in grip.children_recursive if child.type=='MESH' and child.name.startswith('Line')]
    cam = o['S3 2605 reverse lock']
    track, contacts = {}, []
    def tb(name):return next(b for b in titan.pose.bones if b.name.startswith(name+'_'))
    def key(ob, prop, value):
        b = ob.name if isinstance(ob,bpy.types.PoseBone) else ''
        name = ob.id_data.name if b else ob.name
        arr = track.setdefault((name,b,prop),[])
        if isinstance(value,Q):
            value = value.normalized()
            if arr and Q(arr[-1][1]).dot(value)<0:value.negate()
        arr.append([frame, list(value) if isinstance(value,(Q,V)) else value])
    def turn(b, parent, current):
        old = orientation(b)
        key(b,'rotation_quaternion',b.rotation_quaternion @ old.inverted() @ parent.inverted() @ current @ old)
    def arm(chain, parent, anchor, target, pole_delta):
        a,e,h = chain
        upper = position(e)-position(a); lower = position(h)-position(e)
        v = target-anchor
        direction=v.normalized()
        length=max(.03, min(v.length,upper.length+lower.length-.0001))
        foot = (length*length+upper.length_squared-lower.length_squared)/(2*length)
        pole=parent@upper + pole_delta
        perpendicular=(pole-direction*pole.dot(direction)).normalized()
        lifted=direction*foot+perpendicular*math.sqrt(max(0, upper.length_squared-foot*foot))
        down=direction*length-lifted
        qu=(parent@upper).rotation_difference(lifted)@parent
        qe=(qu@lower).rotation_difference(down)@qu
        turn(a,parent,qu);turn(e,qu,qe);turn(h,qe,Q())
        return (target-anchor).length-length
    press_knots=[(2605,0.),(2610,.01),(2617,.09),(2622,.082),(2629,-.14),(2634,-.16),(2639,-.11),(2647,.075),(2651,.06),(2659,-.10),(2663,-.115),(2671,.11),(2675,.148),(2680,.118),(2684,.132)]
    spine_knots=[(2605,0.),(2617,3.),(2622,2.),(2629,-4.8),(2634,-6.0),(2641,-1.2),(2647,4.0),(2653,1.1),(2660,-4.),(2664,-3.),(2672,7.0),(2676,8.2),(2684,5.5)]
    for frame in range(2605,2685):
        s.frame_set(frame)
        drive=beat(frame,press_knots); back=beat(frame,spine_knots)
        dz=beat(frame,[(2605,0),(2617,.018),(2631,-.04),(2647,.034),(2661,-.045),(2674,.055),(2684,.025)])
        delta=V((drive - .22*max(0.,drive),.10*drive + .092*max(0.,drive/.148),dz))
        torso=tb('spine_01');pivot=position(torso)
        lean=rotation(Y,back + .72*max(back,0.))@rotation(Z,-back*.25)
        turn(torso,Q(),lean)
        # Keep the chin and eyes engaged as the chest yields; the free elbow
        # opens to counterbalance without forcing the forearm through the sword.
        neck=tb('neck_01');turn(neck,lean,rotation(Y,back*.52)@rotation(Z,-back*.42))
        errs=[]
        for side in ('r','l'):
            parts=[tb(name+'_'+side) for name in ('upperarm','lowerarm','hand')]
            start=pivot+lean@(position(parts[0])-pivot)
            slide=delta if side=='r' else delta*.62+V((0,-.025*back/7., .012*back))
            target = position(parts[2]) + slide
            if side == 'l':
                # The unarmed hand follows the chest once its forearm is close
                # to extension. Leave a visible bend rather than locking the elbow.
                upper_len = (position(parts[1])-position(parts[0])).length
                lower_len = (position(parts[2])-position(parts[1])).length
                reach = math.sqrt(upper_len**2 + lower_len**2 + 2*upper_len*lower_len*math.cos(RAD(30)))
                toward = target-start
                target = start + toward.normalized()*min(reach,toward.length)
            errs.append(arm(parts,lean,start,target,V((0,.025 if side=='r' else -.065,.02))*back/7.))
        # Countermotion of the floating fighter's hips loads the shoulder.
        # The folded arm solves back to the original palm orientation and to
        # exactly the same translated contact as the opposing blade.
        delay=beat(frame,[(2605,0.),(2617,-.035),(2628,.05),(2634,.055),(2647,-.042),(2659,.06),(2664,.065),(2672,-.082),(2676,-.086),(2684,-.050)])
        root_delta=delta+V((delay,0, -.12*abs(delay)))
        body=hero.pose.bones['上半身'];pivot=position(body)
        pitch=rotation(Y,-back*.72)
        turn(body,Q(),pitch)
        a,e,h=[hero.pose.bones[n] for n in ('右腕','右ひじ','右手首')]
        start=pivot+root_delta+pitch@(position(a)-pivot)
        upper = position(e) - position(a)
        elbow = position(e) + delta
        target_upper = elbow - start
        correction = target_upper.normalized() * (target_upper.length-upper.length)
        key(root,'location',root.location + root_delta + correction)
        qu = (pitch @ upper).rotation_difference(elbow - start - correction) @ pitch
        turn(a,pitch,qu)
        turn(e,qu,Q())
        turn(h,Q(),Q())
        errs.append(abs((elbow - start-correction).length-upper.length))
        neck=hero.pose.bones['首'];turn(neck,pitch,rotation(Y,-back*.30))
        # The crossing is held in a two-shot. A short low-angle entrance and
        # a restrained push preserve the action axis through the next cut.
        u=beat(frame,[(2605,0.),(2618,1.)]);finish=beat(frame,[(2605,0.),(2658,0.),(2684,1.)])
        camera_pos=V((-.3+.44*u,-4.42+.21*finish,1.40+.54*u))
        target=V((-.13+.09*u+.050*finish,.21,1.72+.10*u))
        roll=11.+7.*u-1.25*finish
        camq=(target-camera_pos).to_track_quat('-Z','Y')@rotation(Z,roll)
        key(cam,'location',camera_pos);key(cam,'rotation_quaternion',camq)
        key(cam,'lens',38.+2.6*u+1.1*finish);key(cam,'shift_x',0.);key(cam,'shift_y',0.)
        tip,gap=rim_contact(ring,blades)
        contacts.append([frame,list(tip+delta),gap,errs])
    return {'tracks':[[*k,v] for k,v in track.items()], 'contact':contacts}
