"""Bring the script to the eye line with a neutral wrist and a two-link elbow."""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector

Z=Vector((0.,0.,1.))


def ease(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


def axes(forward, thumb):
    f=forward.normalized()
    side=(thumb-f*thumb.dot(f)).normalized()
    return Matrix((f,side,f.cross(side))).transposed()


def elbow_for(shoulder, target, pole, upper, lower):
    d=target-shoulder
    distance=max(abs(upper-lower)+.001,min(upper+lower-.001,d.length))
    d.normalize()
    radial=(pole-d*pole.dot(d)).normalized()
    along=(upper*upper-lower*lower+distance*distance)/(2*distance)
    return shoulder+d*along+radial*math.sqrt(max(0,upper*upper-along*along)),shoulder+d*distance


def apply(scene):
    rig=scene.objects['TITAN_RIG']
    paper=scene.objects['R2 paper']
    def bone(stem):
        return next(p for p in rig.pose.bones if p.name==stem or p.name.startswith(stem+'_'))
    def point(b,tail=False):
        return rig.matrix_world@(b.tail if tail else b.head)
    def update():
        bpy.context.view_layer.update()
    def aim(p,child,goal):
        d=rig.matrix_world.inverted()@goal-p.head
        rot=(child.head-p.head).rotation_difference(d)
        m=(rot.to_matrix() @ p.matrix.to_3x3()).to_4x4()
        m.translation=p.head
        p.matrix=m
        update()
    arm,fore,hand=[bone(k+'_l') for k in ('upperarm','lowerarm','hand')]
    middle,index,thumb=[bone(k+'_l') for k in ('middle_01','index_03','thumb_03')]
    thumb_base=bone('thumb_01_l')
    eyes=(bone('L_eye'),bone('R_eye'))
    frame_initial=scene.frame_current
    scene.frame_set(930)
    # Use anatomical landmarks. This imported wrist bone's local Y points across
    # the hand, so aligning bone Y to the forearm would fold the actual palm.
    wrist=point(hand)
    hworld=(rig.matrix_world@hand.matrix).to_quaternion().to_matrix()
    hand_basis=axes(point(middle)-wrist,point(thumb_base)-wrist)
    orient_to_bone=hand_basis.transposed()@hworld
    grasp=(point(thumb,True)+point(index,True))*.5
    palm_offset=hand_basis.transposed()@(grasp-wrist)
    page_x,page_y=.222,-.075
    page_z=.045*(page_x/.25)**2+.012*math.sin(3.1*page_y/.36)
    grip_on_page=Vector((page_x,page_y,page_z))
    original=[]
    for f in range(852,955):
        scene.frame_set(f)
        u,e,w=map(point,(arm,fore,hand))
        eye=(point(eyes[0])+point(eyes[1]))*.5
        gaze=sum(((point(b,True)-point(b)).normalized() for b in eyes),Vector()).normalized()
        old_grip=(point(thumb,True)+point(index,True))*.5
        old_thumb=(point(thumb_base)-w).normalized()
        original.append((f,u,e,w,eye,gaze,old_grip,old_thumb,paper.matrix_world.to_quaternion()))
    for c in list(paper.constraints):
        paper.constraints.remove(c)
    paper.parent=None
    paper.rotation_mode='QUATERNION'
    child=paper.constraints.new('CHILD_OF')
    child.name='Script held at right margin'
    child.target=rig
    child.subtarget=hand.name
    child.inverse_matrix=Matrix.Identity(4)
    last_q=None
    results=[]
    for f,u,e,w,eye,gaze,old_grip,old_thumb,old_page in original:
        scene.frame_set(f)
        read=ease((f-862)/19)*ease((952-f)/15)
        n=(-gaze+Vector((0,.47,-.10))).normalized()
        camera_right=scene.camera.matrix_world.to_quaternion()@Vector((1,0,0))
        x=(camera_right-n*camera_right.dot(n)).normalized()
        reading=Matrix((x,n.cross(x),n)).transposed().to_quaternion()
        qpage=old_page.slerp(reading,read)
        target=old_grip.lerp(eye+gaze*.55+reading@grip_on_page,read)
        # Thumb leads upward along the near edge of the page; fingers and forearm
        # continue along one axis. Solve to the grip including the palm length.
        side=old_thumb.lerp((n*.58+Z*.42).normalized(),read).normalized()
        pole=(e-u).lerp(Vector((.51,-.49,-.66)),read).normalized()
        a,b=(e-u).length,(w-e).length
        fwd=(target-u).normalized()
        flex=math.radians(3.5+read*(3.5+1.1*math.sin((f-875)*.12)))
        def wrist_axes(direction):
            aligned=axes(direction,side)
            return Quaternion(aligned.col[1],flex).to_matrix() @ aligned
        for _ in range(9):
            A=wrist_axes(fwd)
            lateral=A@palm_offset-fwd*palm_offset.x
            elbow,reach=elbow_for(u,target-lateral,pole,a,b+palm_offset.x)
            fwd=(reach-elbow).normalized()
        A=wrist_axes(fwd)
        wrist=elbow+fwd*b
        aim(arm,fore,elbow)
        aim(fore,hand,wrist)
        orientation=rig.matrix_world.to_quaternion().inverted()@(A@orient_to_bone).to_quaternion()
        m=orientation.to_matrix().to_4x4()
        m.translation=hand.head
        hand.matrix=m
        update()
        for p in (arm,fore,hand):
            p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=p.name)
        # The paper pivots around the grasp while it rises. Both sides of the
        # pinch remain at the margin, including between the full reading poses.
        anchor=(point(thumb,True)+point(index,True))*.5
        world=qpage.to_matrix().to_4x4()
        world.translation=anchor-qpage@grip_on_page
        local=(rig.matrix_world@hand.matrix).inverted()@world
        loc,q,scale=local.decompose()
        if last_q is not None:q.make_compatible(last_q)
        last_q=q.copy()
        paper.location,paper.rotation_quaternion,paper.scale=loc,q,scale
        for prop in ('location','rotation_quaternion','scale'):
            paper.keyframe_insert(data_path=prop,frame=f,group='Paper edge grip')
        if read>.999:
            fa=point(hand)-point(fore)
            fd=point(middle)-point(hand)
            results.append((math.degrees(fa.angle(fd)),math.degrees((world.translation-eye).angle(gaze))))
    scene.frame_set(frame_initial)
    print('SCRIPT_READING',len(results),'peak wrist angle / gaze miss',tuple(max(col) for col in zip(*results)))
