import bpy,math,json,random
from mathutils import Vector as V, Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view as uv
from pathlib import Path
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;B=bpy.data.objects
fx=B['SEG5 spinning ring / sword-local'];la=B['林德薇恩_arm'];ea=B['艾尔妲_arm']
def U():bpy.context.view_layer.update()
def key(o,f,*ps):
 for p in ps:o.keyframe_insert(data_path=p,frame=f)
def eye(a):return sum((a.matrix_world@a.pose.bones[n].head for n in ['左目','右目']),V())*.5
def camkey(c,f,loc,q,lens,shift):
 c.location=loc;c.rotation_mode='QUATERNION';c.rotation_quaternion=q;c.data.lens=lens;c.data.shift_x=shift[0];c.data.shift_y=shift[1]
 key(c,f,'location','rotation_quaternion');key(c.data,f,'lens','shift_x','shift_y')
def fit(c,f,center,hero,hspan,guess,bounds):
 s.frame_set(f);U();T=fx.matrix_world.translation.copy();H=eye(la)
 ring=[fx.matrix_world@V((0,.56*math.cos(a*math.tau/16),.56*math.sin(a*math.tau/16))) for a in range(16)]
 def eval(p,ret=False):
  az,el,dist,lens,roll=p
  az,el,roll=map(math.radians,(az,el,roll))
  loc=T+V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*dist
  if loc.z<.08:return (100+abs(loc.z)) if not ret else None
  q=(T-loc).to_track_quat('-Z','Y')@Q((0,0,1),roll);iv=q.inverted()
  def project(p):
   v=iv@(p-loc)
   if v.z>-.04:return (100,100)
   return (center[0]+v.x/-v.z*lens/36,center[1]-v.y/-v.z*lens/36*16/9)
  h=project(H);rs=[project(v) for v in ring];span=max(p[1] for p in rs)-min(p[1] for p in rs);width=max(p[0] for p in rs)-min(p[0] for p in rs)
  val=8*((h[0]-hero[0])**2+(h[1]-hero[1])**2)+2*(span-hspan)**2 + .00002*(p[0]-guess[0])**2+.00002*(p[1]-guess[1])**2+.003*(p[2]-guess[2])**2+.00006*(p[3]-guess[3])**2+.00003*(p[4]-guess[4])**2
  # Avoid edge-on projected ring; source ring has ellipse width at least 0.13.
  val+=8*max(0,.15-width)**2
  if ret:return loc,q,lens,(.5-center[0],(center[1]-.5)*9/16),h,span,width,val
  return val
 best=list(guess);score=eval(best)
 rng=random.Random(f)
 for i in range(500):
  if i<120:
   x=[rng.uniform(l,h) for l,h in bounds]
  else:
   scale=max(.015,.2*(1-(i-120)/380))
   x=[max(l,min(h,v+rng.gauss(0,(h-l)*scale))) for v,(l,h) in zip(best,bounds)]
  v=eval(x)
  if v<score:score=v;best=x
 loc,q,lens,shift,h,span,width,val=eval(best,True);camkey(c,f,loc,q,lens,shift)
 U();a=uv(s,c,H);b=uv(s,c,T)
 return {'f':f,'camera':c.name,'hero_target':hero,'hero_projected':[a.x,1-a.y],'ring_target':center,'ring_projected':[b.x,1-b.y],'ring_height_est':span,'ring_width_est':width,'params':best,'score':score}
rows=[]
# S2 keep established first broad / fast push up to f2549, then shoulder shot.
c=B['S2 2536 whip sword lock']
for f,center,hero,h,guess in [
 (2553,(.62,.49),(.13,.24),.90,(-140,-15,2.4,43,0)),
 (2564,(.60,.48),(.12,.27),.89,(-140,-15,2.4,43,0)),
 (2588,(.63,.49),(.14,.28),.88,(-140,-15,2.4,43,-2)),
 (2604,(.69,.65),(.12,.32),.75,(-140,-15,2.4,43,-5))]:
 rows.append(fit(c,f,center,hero,h,guess,[(-177,-105),(-45,20),(1.1,3.4),(23,64),(-15,15)]))
# S3 reverse shoulder lock; primary mid character visible left and boss right.
c=B['S3 2605 reverse lock']
for f,center,hero,h,guess in [
 (2605,(.60,.60),(.10,.30),1.0,(-135,-12,1.8,43,-9)),
 (2612,(.76,.39),(.20,.34),1.0,(-60,-15,2.4,43,18)),
 (2640,(.77,.37),(.20,.32),.92,(-60,-12,2.4,43,18)),
 (2684,(.77,.37),(.22,.32),.92,(-60,-10,2.4,43,18))]:
 b=[(-170,-100),(-45,30),(1.0,3.5),(22,65),(-15,15)] if f==2605 else [(-110,-25),(-45,35),(1.2,3.7),(22,65),(0,30)]
 rows.append(fit(c,f,center,hero,h,guess,b))
# S4 diagonal lunge: tight overhead/side, actor and boss upper body, not boots.
c=B['S4 2685 diagonal lunge']
for f,center,hero,h,guess in [
 (2685,(.67,.31),(.39,.46),.59,(-92,28,2.8,42,-20)),
 (2708,(.69,.32),(.36,.46),.65,(-92,28,2.8,42,-20)),
 (2744,(.68,.30),(.34,.46),.68,(-92,28,2.8,42,-20)),
 (2780,(.68,.30),(.35,.46),.68,(-92,28,2.8,42,-20)),
 (2798,(.68,.31),(.36,.46),.66,(-92,28,2.8,42,-20))]:
 rows.append(fit(c,f,center,hero,h,guess,[(-150,-35),(8,55),(1.4,4.0),(25,70),(-35,-5)]))
# Scale face closeup, retain orientation and mouth keys.
c=B['S1 2492 determined face']
for f,dist,lens in [(2492,1.05,69),(2528,1.02,69),(2535,.63,68)]:
 s.frame_set(f);U();p=eye(la);loc=p+V((.09,-dist,.035));q=(p+V((0,0,-.038))-loc).to_track_quat('-Z','Y');camkey(c,f,loc,q,lens,(0,0))
c=B['S7 2919 red collar reaction']
for f in (2919,2979):
 s.frame_set(f);U();p=eye(ea);loc=p+V((.16,-1.38,.035));q=(p+V((0,0,-.10))-loc).to_track_quat('-Z','Y');camkey(c,f,loc,q,65,(.03,0))
# Foot silhouette is absent from subsequent face shots; explicitly hide only teaser objects.
for j in range(2):
 for o in B['SEG5 teaser foot '+str(j)].children_recursive:
  for f,v in [(2492,True),(2799,False),(2888,True)]:
   o.hide_render=v;key(o,f,'hide_render')
# D/E/Titan and props remain untouched outside their authorized shots.
for o in [*bpy.data.cameras,*[ob for ob in s.objects if ob.type=='CAMERA']]:
 if o.animation_data and o.animation_data.action:
  for fc in o.animation_data.action.fcurves:
   for kp in fc.keyframe_points:kp.interpolation='LINEAR'
(O/'camera-fit.json').write_text(json.dumps(rows,indent=2))
for r in rows:print('FIT',r,flush=True)
s.frame_set(2492);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG5-r3.blend'),compress=True)
