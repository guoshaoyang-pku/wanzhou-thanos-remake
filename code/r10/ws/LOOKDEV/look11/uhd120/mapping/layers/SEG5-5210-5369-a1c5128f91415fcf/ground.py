"""Friction from the touched blade and grit from evaluated foot contacts."""
import json
import math
from pathlib import Path
import random

# Start frame, last frame before cut, XY, outward XY direction, strength.
EVENTS = {
    'SEG2': [(743,760,(-.549,-1.208),(.08,1),.52)],
    'SEG3': [(1385,1421,(.286,1.849),(1,.20),.68),
             (1396,1432,(.112,.626),(1,.18),.37),
             (1403,1432,(2.239,-.016),(-1,-.46),.42),
             (1479,1515,(.372,.524),(.93,.36),.56)]
}
BEATS = [(2610,4),(2616,12),(2622,3),(2627,14),(2634,4),
         (2645,11),(2654,5),(2661,4),(2670,19),(2676,6)]

def stones(event):
    frame,end,pos,direction,power=event
    rng=random.Random(frame*100+round(power*10))
    for i in range(round(8*power)):
        start=frame+rng.choice([0,.5,1,1.5])
        angle=math.atan2(direction[1],direction[0])+rng.uniform(-1.08,1.08)
        dx,dy=math.cos(angle),math.sin(angle)
        radius=rng.uniform(.013,.039)*math.sqrt(power)
        speed=rng.uniform(1.5,3.25)*math.sqrt(power)
        up=rng.uniform(1.28,2.64)*math.sqrt(power)
        spin=rng.uniform(-17,17)
        x,y=pos[0]+dx*.16,pos[1]+dy*.16
        t=h=roll=0.
        points=[]
        # Sample at delivery cadence. Resolve the sub-step at each bounce.
        while start+t*30 <= end+1e-6:
            points.append((start+t*30,(x,y,radius+h),roll))
            dt=1/60
            if up or h:
                hit=(up+math.sqrt(up*up+19.62*h))/9.81
                if hit<=dt:
                    up=(9.81*hit-up)*.38
                    if up<.35: up=0.
                    speed*=.58
                    spin*=-.46
                    remaining=dt-hit
                    h=max(0.,up*remaining-4.905*remaining**2)
                    if up: up-=9.81*remaining
                else:
                    h=max(0.,h+up*dt-4.905*dt*dt)
                    up-=9.81*dt
            else:
                speed=max(0.,speed-3.9*dt)
                spin=speed/radius
                if not speed:break
            x+=dx*dt*speed
            y+=dy*dt*speed
            roll+=spin*dt
            t+=dt
        yield radius,angle,points

def key(obj,prop,frame,val):
    setattr(obj,prop,val)
    obj.keyframe_insert(prop,frame=frame)

def linear(obj):
    for curve in obj.animation_data.action.fcurves:
        for pt in curve.keyframe_points:
            pt.interpolation='CONSTANT' if curve.data_path=='hide_render' else 'LINEAR'

def add_ground(fx,col,event):
    from mathutils import Vector
    frame,end,pos,direction,power=event
    axis=Vector((*direction,0)).normalized()
    bed=fx.bpy.data.materials.get('Look5 dry basalt')
    if bed is None:
        bed=fx.bpy.data.materials.new('Dark slate')
        bed.diffuse_color=(.095,.076,.062,1)
    for radius,angle,points in stones(event):
        stone=fx.primitive('Tumbling shale',False)
        col.objects.link(stone)
        stone.data.materials.append(bed)
        stone.scale=(radius*1.1,radius*.74,radius*.94)
        fx.visibility(stone,points[0][0],end)
        for f,p,roll in points:
            key(stone,'location',f,p)
            key(stone,'rotation_euler',f,(.25,roll,angle))
        if end - frame >= 35:
            # A settled flake sinks into the soft ground over the last five frames.
            # Shorter shots cut while the grit is still in shot.
            last_pos = list(points[-1][1])
            key(stone,'location',end-5,last_pos)
            key(stone,'location',end,(last_pos[0],last_pos[1],-radius*1.8))
        linear(stone)
    # Thin drifting suspension beyond the compact, inherited impact clouds.
    start=frame+3
    life=min(end-start,round(49*power))
    mist=fx.primitive('Settling silt',True)
    col.objects.link(mist)
    mat=fx.dust_material('Silt drift',start,life,1.10,frame*.014)
    mist.data.materials.append(mat)
    fx.visibility(mist,start,end)
    for ratio,s,drift in [(0,.34,.12),(.25,.84,.68),(1,1.47,1.53)]:
        at=start+life*ratio
        p=Vector((*pos,.045))+power*(drift*axis+Vector((.29*ratio,0,.20*ratio)))
        key(mist,'location',at,p)
        key(mist,'scale',at,power*s*Vector((1.2,.86,.23)))

def add_sparks(fx,col,contacts):
    from mathutils import Vector as V
    rng=random.Random(10275)
    palette=[fx.spark_material('Cooling copper',(1,.21,.028),3.6),
             fx.spark_material('Gold streak',(1,.49,.085),5.4)]
    end=2684
    for beat,count in BEATS:
        for i in range(count):
            birth=beat+rng.randrange(0,6)*.5
            k=math.floor(birth)
            a,b=contacts[str(k)],contacts[str(k+1)]
            origin=V(a['point']).lerp(V(b['point']),birth-k)
            face_normal=V(a['normal']).lerp(V(b['normal']),birth-k).normalized()
            eye=V(a['camera_dir']).lerp(V(b['camera_dir']),birth-k).normalized()
            origin+=eye*.012 + face_normal*.002
            v=V((rng.choice((-1,1))*rng.uniform(.2,.9),rng.uniform(-.65,-.2),
                 rng.uniform(-.4,1.12))).normalized()*rng.uniform(2.7,6.1)
            width=rng.uniform(.0025,.0045)
            fleck=fx.primitive('Friction trail',False)
            col.objects.link(fleck)
            fleck.visible_shadow=False
            fleck.data.materials.append(rng.choice(palette))
            fleck.rotation_mode='QUATERNION'
            life=min(end-birth,rng.uniform(4,9))
            fx.visibility(fleck,birth,birth+life)
            for age,scale in [(0,.12),(.5,1.),(.46*life,.66),(.76*life,.34),(life,0.)]:
                t=age/30
                velocity=v*math.exp(-3*t)-V((0,0,9.81*t))
                p=origin+v*((1-math.exp(-3*t))/3)-V((0,0,4.905*t*t))
                key(fleck,'location',birth+age,p)
                key(fleck,'rotation_quaternion',birth+age,velocity.to_track_quat('Z','Y'))
                key(fleck,'scale',birth+age,(width*scale,width*scale,.010*velocity.length*scale))
            linear(fleck)

def apply(scene):
    if scene.get('look11_ground_fx'):
        return
    import ground_support as fx
    tag={730:'SEG2',1384:'SEG3',2492:'SEG5'}[scene.frame_start]
    col=fx.bpy.data.collections.new('Look11 steel friction' if tag=='SEG5' else 'Look11 foot impacts')
    scene.collection.children.link(col)
    if tag=='SEG5':
        assert scene.get('look10_reverse_press')
        contacts=json.loads(Path(__file__).with_name('press_metal.json').read_text())
        add_sparks(fx,col,contacts)
    else:
        for event in EVENTS[tag]:
            add_ground(fx,col,event)
    scene['look11_ground_fx']=tag
    scene.frame_set(scene.frame_current,subframe=scene.frame_subframe)
