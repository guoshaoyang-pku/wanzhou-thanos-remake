"""S3. Contact accents at 60 Hz in the existing camera."""
import math,bpy,json
from pathlib import Path
from mathutils import Vector as V, Quaternion as Q
from math import radians as rad
X,Y,Z=[V(c) for c in ((1,0,0),(0,1,0),(0,0,1))]
def pt(b):return b.id_data.matrix_world@b.head
def r(v):return [round(x,3) for x in v]
def bone(T,n):return next(b for b in T.pose.bones if b.name.startswith(n+'_'))
def say(*a):print('DATA',*a,flush=True)
def probe(s):
 T=s.objects['TITAN_RIG'];A=s.objects['林德薇恩_arm']
 for t in [5210,5221,5232,5254,5268,5290,5317,5340,5354]:
  s.frame_set(t//2,subframe=t%2*.5)
  say(t,*[r(pt(bone(T,n))) for n in ('spine_01','head','upperarm_r','lowerarm_r','hand_r','upperarm_l','lowerarm_l','hand_l')])
  for side in ['r','l','w']:
   a,b,c=[pt(bone(T,n+'_'+side)) for n in ('upperarm','lowerarm','hand')] if side!='w' else [pt(A.pose.bones[n]) for n in ('右腕','右ひじ','右手首')]
   say(side,'available',round((a-b).length+(b-c).length-(c-a).length,3),r(c-a))
# Four strong hits separated by irregular, smaller kicks. Rise times are kept short.
BEATS=[(5221,.62),(5232,1.),(5243,.55),(5254,1.12),(5268,.56),(5280,.79),(5290,1.08),
       (5304,.65),(5317,.61),(5329,.75),(5340,1.22),(5354,.85),(5364,.58)]
def ease(t):return min(1,max(0,t))**2*(3-2*min(1,max(0,t)))
def pulse(t,delay,rise,duration):
    def hit(q):
        if q<=0 or q>=duration:return 0
        if q<=rise:return 1-(1-q/rise)**2
        return 1-ease((q-rise)/(duration-rise))
    return sum(m*(hit(t-k-delay)-.18*hit(t-k-delay-duration+1.4)) for k,m in BEATS)*(1-ease((t-5366)/3))
def rot(axis,degrees):return Q(axis,rad(degrees))
def solve(s,folder,slug):
    from stance import insert
    from solve_stance import sample
    o=s.objects;T=o['TITAN_RIG'];A=o['林德薇恩_arm'];ring=o['SEG5 spinning ring / sword-local'];grip=o['TITAN_SWORD_GRIP']
    def tb(n):return bone(T,n)
    keys={};samples=[]
    def turn(b,parent,current):
        ref=(b.id_data.matrix_world@b.matrix).to_quaternion()
        a=keys.setdefault((b.id_data.name,b.name,'rotation_quaternion'),[])
        v=(b.rotation_quaternion@ref.inverted()@parent.inverted()@current@ref).normalized()
        if a and Q(a[-1][1]).dot(v)<0:v.negate()
        a.append([t/2,list(v)])
    def arm(chain,parent,pivot,slide,pole_offset,end=Q()):
        a,b,c=chain
        upper,lower=pt(b)-pt(a),pt(c)-pt(b)
        shoulder=pivot+parent@(pt(a)-pivot)
        v=pt(c)+slide-shoulder
        d=min(upper.length+lower.length-.002,max(v.length,abs(upper.length-lower.length)+.002));u=v.normalized()
        mid=(d*d+upper.length_squared-lower.length_squared)/(2*d)
        pole=parent@upper+pole_offset
        fore=u*mid+(pole-u*pole.dot(u)).normalized()*math.sqrt(max(0,upper.length_squared-mid**2))
        qu=(parent@upper).rotation_difference(fore)@parent
        qe=(qu@lower).rotation_difference(u*d-fore)@qu
        turn(a,parent,qu);turn(b,qu,qe);turn(c,qe,end)
        return (d-v.length)*u
    for i in range(160):
        t=5210+i;sample(s,i)
        snap=pulse(t,-.45,1.85,6.2);body=pulse(t,.45,3.25,9.7);late=pulse(t,1.35,3.6,10.75)
        # Let the weaker catches deflect across his body and dip instead of repeating the same nod.
        side=math.sin(.146*(t-5210))
        twist=(10.0+3.6*side)*body+2.5*snap
        # Rotate the ribcage about the waist. Leave pelvis, knees and feet pinned.
        spine=tb('spine_01');base=pt(spine)
        q=rot(Z,twist)@rot(Y,11.35*body-1.25*snap)@rot(X,(2.9+4.*side)*body)
        turn(spine,Q(),q)
        head=rot(Z,-8*late)@rot(Y,17.5*late-4.6*snap)@rot(X,(-4+6*side)*late)
        turn(tb('neck_01'),q,head)
        # Re-solve both arms back onto their respective constrained points.
        shift=V((.026*snap+.014*body,-.005*snap,(.009+.007*side)*snap-.015*body))
        hsp=A.pose.bones['上半身'];qp=rot(Y,4.1*body+2.6*snap)
        turn(hsp,Q(),qp)
        turn(A.pose.bones['首'],qp,rot(Y,2.2*late-2*snap))
        shift+=arm([A.pose.bones[n] for n in ('右腕','右ひじ','右手首')],qp,pt(hsp),shift,V((0,-.015,.018))*snap)
        err=arm([tb(n+'_r') for n in ('upperarm','lowerarm','hand')],q,base,shift,V((.02,.025,.06))*body)
        if err.length>.001:say('limited',t,err.length)
        free=V((.135*snap+.112*body,-.09*snap-.055*body,(.097+.052*side)*snap-.118*late))
        arm([tb(n+'_l') for n in ('upperarm','lowerarm','hand')],q,base,free,V((.07,-.095,-.16))*body,rot(Y,14*body)@rot(Z,-7*late))
        samples.append(dict(t=t,head=list(pt(tb('head'))),shift=list(shift),hub=list(ring.matrix_world.translation),hand=list(pt(tb('hand_r'))),right=list(pt(tb('foot_r'))),left=list(pt(tb('foot_l')))))
    data=dict(tracks=[[*k,v] for k,v in keys.items()],samples=samples)
    (folder/(slug+'-kick.json')).write_text(json.dumps(data,separators=(',',':')))
def apply(s):
    if s.get('look11_pulse'):return
    import opposition,teeth,stance
    opposition.apply(s)
    teeth.apply(s)
    data=json.loads(Path(__file__).with_name('kick.json').read_text())
    stance.insert(s,data['tracks'])
    shifts=[V(k['shift']) for k in data['samples']]
    for ob in s.objects:
        if ob.type!='MESH' or not ob.name.startswith(('Tooth shaving','Grinding','Friction trail','Look10 fleck','Hot outward spark')):continue
        if not ob.animation_data or not ob.animation_data.action:continue
        for c in ob.animation_data.action.fcurves:
            if c.data_path!='location':continue
            birth=c.keyframe_points[0].co.x
            k=max(0,min(159,round(birth*2)-5210))
            for key in c.keyframe_points:key.co.y+=shifts[k][c.array_index]
            c.update()
    s['look11_pulse']=True
    s.frame_set(2605)
def check(s,folder,slug):
    from solve_stance import sample,shoe_indices,world_coords
    T=s.objects['TITAN_RIG'];ring=s.objects['SEG5 spinning ring / sword-local']
    data=json.loads((folder/'kick.json').read_text())
    results=[];indices=shoe_indices(s)
    for i,row in enumerate(data['samples']):
        sample(s,i)
        def err(name,pos,shift):return round((pt(bone(T,name))-V(row[pos])-shift).length,7)
        a=pt(bone(T,'head'))-V(row['head']);vv=world_coords(s)
        off=V(row['shift']);h=err('hand_r','hand',off)
        change=ring.matrix_world.translation-V(row['hub'])
        rec=[row['t'],r(a),r(off),h,round((change-off).length,7),err('foot_r','right',V()),err('foot_l','left',V()),*[float(vv[indices[n],2].min()) for n in '右左']]
        if not i%7:say(*rec[:7])
        results.append(rec)
    (folder/(slug+'-reaction.json')).write_text(json.dumps(results))
