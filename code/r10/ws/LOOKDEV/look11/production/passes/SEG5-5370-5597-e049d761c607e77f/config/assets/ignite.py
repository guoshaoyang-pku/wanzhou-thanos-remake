"""S4 after the frozen Look8 and Look10 performances."""
import json
from pathlib import Path
from mathutils import Vector as V
import bpy
def apply(scene):
    if scene.get('look11_lodged'):return
    assert scene.get('look10_fall') and scene.get('look8_clash')
    data=json.loads(Path(__file__).with_name('contacts.json').read_text())
    obj=scene.objects['SB_LINDVERNE']
    for f,pos in data['keys']:
        obj.location=pos
        obj.keyframe_insert('location',frame=f)
    for c in obj.animation_data.action.fcurves:
        if c.data_path=='location':
            for v in c.keyframe_points:
                if 2685<=v.co.x<2798:v.interpolation='LINEAR'
    scene['look11_lodged']=True
    glints(scene,data)
    scene.frame_set(2685)

def glints(scene,data):
    import math,random,ground9 as fx,after_contact
    # Move the existing light and sparks away from the old free-air contact.
    c=bpy.data.collections['S4 impact']
    cold=next(ob for ob in c.objects if ob.type=='LIGHT' and ob.name.startswith('Cool bounce'))
    def point(t,top=0):
        k=min(2797,max(2685,math.floor(t)))
        rows=data['upper' if top else 'fall']
        return V(rows[str(k)]).lerp(V(rows[str(k+1)]),t-k)
    def key(ob,prop,frame,v):after_contact.key(ob,prop,frame,v)
    for x in range(2685,2799):
        u=min(1,max(0,(x-2725)/10))
        centre=point(x).lerp(point(x,1),.46)
        delta=V((-.19,-.18,.01)).lerp(V((.05,-.2,.25)),u)
        key(cold,'location',x,centre+delta)
    for ob in c.objects:
        if not ob.name.startswith('Scuff'):continue
        curves=[fc for fc in ob.animation_data.action.fcurves if fc.data_path=='location']
        birth=curves[0].keyframe_points[0].co.x
        if birth<2687 or birth>2733:
            # Emit only while locked against the plate.
            for fc in ob.animation_data.action.fcurves:
                if fc.data_path=="scale":
                    for p in fc.keyframe_points:p.co.y=0.
                    fc.update()
            continue
        for fc in curves:
            d=point(birth)[fc.array_index]-fc.keyframe_points[0].co.y
            for p in fc.keyframe_points:
                p.co.y+=d
            fc.update()
    after_contact.apply(scene)
    sparks=bpy.data.collections.new('Look11 armour spray')
    scene.collection.children.link(sparks)
    rng=random.Random(112701)
    material=[fx.spark_material('Amber dust',(1,.16,.013),9.0),
              fx.spark_material('Molten gold',(1,.345,.044),14.),
              fx.spark_material('White core',(1,.69,.26),25.)]
    pulse=bpy.data.lights.new('Hot contact','POINT')
    pulse.color=(1.,.275,.046);pulse.shadow_soft_size=.17
    pulse.use_shadow=False;pulse.use_custom_distance=True;pulse.cutoff_distance=.79
    spark=bpy.data.objects.new('Hot contact',pulse);sparks.objects.link(spark)
    for x in range(2685,2739):
        key(spark,'location',x,point(x)+V((-.086,-.175,-.003)))
    for k,en in [(0,0),(2,6),(4,36),(7,21),(10,27),(12,14),(16,31),(18,19),(21,10),(24,33),(29,17),(33,26),(36,14),(38,10),(39,23),(40,52),(41,46),(44,42),(48,6),(49,0),(52,0)]:
        key(pulse,'energy',2685+k,en)
    # Two asymmetrical streams, curling past the rim as they cool.
    for k in range(4,97):
        age=k*.5; f=2685+age
        factor=max(.22,max(w*math.exp(-((age-m)/r)**2) for m,r,w in
                [(4,2.6,.85),(10,1.6,.56),(15,2.4,1.11),(24,2,.8),(33,2.1,.75),(40.6,2.2,1.86),(44,2,1.26),(47,1,.37)]))
        for j in range(int(rng.uniform(.1,1.1)+factor*7.4)):
            top=rng.random()<.27
            start=point(f,top)+V((-.025,-.06,.005))
            direction=V((rng.uniform(-1.94,.76),rng.uniform(-1.80,-.82),rng.uniform(.86,2.32)*(1 if top else -1)))
            if top:direction.x-=.52
            v=direction.normalized()*rng.uniform(4.55,9.66)*(.91+factor*.27)
            chip=fx.primitive('Shearing cinder',False);sparks.objects.link(chip)
            chip.rotation_mode='QUATERNION';chip.visible_shadow=False
            kind=rng.choices([0,1,2],[.37,.45,.18])[0]
            chip.data.materials.append(material[kind])
            life=rng.uniform(4.5,10.3)
            rad=rng.uniform(.0033,.0064)
            stretch=rng.uniform(.004,.0125)
            fx.visibility(chip,f,f+life)
            for dt,grow in [(0,.22),(.48,1.),(.40*life,.77),(.67*life,.45),(life,0.)]:
                t=dt/30;g=V((0,0,9.81))
                vt=v*math.exp(-3.2*t)-g*t
                loc=start+v*((1-math.exp(-3.2*t))/3.2)-g*(.5*t*t)
                key(chip,'location',f+dt,loc)
                key(chip,'rotation_quaternion',f+dt,vt.to_track_quat('Z','Y'))
                key(chip,'scale',f+dt,(rad*grow,rad*grow,.003*grow+stretch*grow*vt.length))
            after_contact.linear(chip)
