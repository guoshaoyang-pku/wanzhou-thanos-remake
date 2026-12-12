from mathutils import Vector as V,Quaternion as Q,Matrix as M
from pathlib import Path
import json,bpy,sys,math
from math import radians as R,cos,sin,pi
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def r(v):return [round(x,3) for x in v]
def say(*a):print('DATA',*a,flush=True)
def inspect(s,timing):
 A=s.objects['林德薇恩_arm'];L=s.objects['SB_LINDVERNE'];b=A.pose.bones
 for f in map(int,timing):
  s.frame_set(f);w=A.matrix_world
  say(f,r(L.location),r(L.rotation_quaternion),r(w.to_scale()),r(s.objects['SEG5 spinning ring / sword-local'].matrix_world.translation))
  def pt(n):return w@b[n].head
  for names in [['右腕','右ひじ','右手首','左腕','左ひじ','左手首','頭','上半身','上半身2','下半身'],[p+n for p in '右左' for n in ['足','ひざ','足首','足ＩＫ','つま先ＩＫ']]]:
   say(*[(n,r(pt(n))) for n in names if n in b])
  if f==2685:
   for n in ['センター','グルーブ','上半身','上半身2','首','頭','下半身','右足','右ひざ','右足首','右足ＩＫ','右つま先ＩＫ','右腕','右ひじ','右手首','左腕','左ひじ']:
    if n in b:say(n,b[n].parent and b[n].parent.name,b[n].rotation_mode,r(b[n].rotation_quaternion),[(c.name,c.type,c.influence) for c in b[n].constraints],r(w@b[n].tail))
   say('shoes',[(i,m.name) for i,m in enumerate(s.objects['林德薇恩_mesh'].data.materials)][:20])

def aim(R,d,n,z):
    lo,hi=-.44,1.4
    sign=1 if n.cross(d).z>0 else -1
    for _ in range(18):
        m=(lo+hi)/2
        q=Q(n,m*sign)
        if (R-q@d).z>z:lo=m
        else:hi=m
    return R-q@d,q
def survey(s,timing):
 A=s.objects['林德薇恩_arm'];L=s.objects['SB_LINDVERNE'];b=A.pose.bones
 for f in range(2685,2731,1):
  s.frame_set(f);w=A.matrix_world
  ring=s.objects['SEG5 spinning ring / sword-local'];R=ring.matrix_world.translation
  d=R-w@b['右手首'].head;n=ring.matrix_world.to_quaternion()@X
  hp,q=aim(R,d,n,1.25)
  if f%2==0 or f==2685 or f==2725:say(f,'wrist',r(hp),'R',r(R),'rot',r(q),'axis',r(n))

def sm(a,b,t):
 v=max(0,min(1,(t-a)/(b-a)));return v*v*(3-2*v)
def cv(t,p):
 for (a,x),(b,y) in zip(p,p[1:]):
  if t<=b:return x+sm(a,b,t)*(y-x)
 return p[-1][1]
def boot(side,t):
 if side=='右':
  v=sm(37,45,t)
  return V((-.538+.413*v,.258-.218*v,.132+.103*sin(pi*v)))
 v=sm(45,55,t)
 return V((-1.08+.53*v,.6-.22*v,.132+.147*sin(pi*v)))

def wrist(t,rp,base,n):
 h=cv(t,[(0,1.34),(5,1.29),(12,1.23),(18,1.19),(24,1.224),(30,1.18),(38,1.082),(39,1.087),(42,1.24)])
 w,q=aim(rp,base,n,h)
 if t<=40:return w,q
 u=sm(40,43,t)
 h=cv(t,[(40,1.24),(43,1.18),(47,1.12),(53,1.02),(57,1.04),(70,1.089),(112,1.06)])
 x=cv(t,[(40,-.49),(43,-.32),(47,-.15),(52,.07),(60,.05),(78,.126),(113,.116)])
 y=cv(t,[(40,.295),(43,.25),(47,.13),(52,.04),(58,-.048),(80,.012),(113,.048)])
 w=w.lerp(V((x,y,h)),u)
 az=R(cv(t,[(40,10),(44,6),(49,-17),(56,-30),(70,-46),(85,-49),(113,-31)]))
 el=R(cv(t,[(40,29),(43,34),(48,33),(54,23),(58,13),(70,1),(85,-3),(113,14)]))
 to=V((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
 final=base.normalized().rotation_difference(to)
 return w,q.slerp(final,u)

def solve(s,folder,slug):
 from fall import insert
 o=s.objects;A=o['林德薇恩_arm'];L=o['SB_LINDVERNE'];b=A.pose.bones;cam=o['S4 2685 diagonal lunge']
 ring=o['SEG5 spinning ring / sword-local']
 def pt(n):return A.matrix_world@b[n].head
 def ori(n):return (A.matrix_world@b[n].matrix).to_quaternion()
 tracks={};original={}
 def key(ob,k,v):
  bone=isinstance(ob,bpy.types.PoseBone)
  a=tracks.setdefault(((ob.id_data.name if bone else ob.name),(ob.name if bone else ''),k),[])
  if isinstance(v,Q):
   v.normalize()
   if a and Q(a[-1][1]).dot(v)<0:v.negate()
  a.append([f,list(v) if isinstance(v,(V,Q)) else v])
 def turn(n,delta):
  q=ori(n);key(b[n],'rotation_quaternion',b[n].rotation_quaternion@q.inverted()@delta@q)
 def flat():return [[*k,p] for k,p in tracks.items()]
 for i in range(227):
  t=i*.5;f=2685+t
  s.frame_set(int(f),subframe=f%1)
  rp=ring.matrix_world.translation
  w0=pt('右手首');a=pt('右腕');e=pt('右ひじ')
  n=ring.matrix_world.to_quaternion()@X
  w,q=wrist(t,rp,rp-w0,n)
  original[i]=w+q@(rp-w0)
  z1=cv(t,[(0,7),(4,27),(8,24),(12,14),(18,6),(25,14),(31,11),(38,5),(42,16),(48,24),(54,23),(65,10),(80,7),(113,2)])
  yaw=cv(t,[(0,11),(6,2),(19,2),(27,6),(39,-3),(49,-11),(66,9),(113,28)])
  face=Q(Z,R(yaw));qr=face@Q(Y,R(z1))@Q(Z,R(90))
  delta=qr@L.rotation_quaternion.inverted()
  jw=w.copy()
  dx=cv(t,[(0,.33),(5,.366),(12,.336),(18,.268),(24,.325),(30,.31),(38,.215),(39,.225),(42,.343),(47,.355),(53,.343),(65,.294),(113,.335)])
  centre=(pt('右足')+pt('左足'))*.5
  hrel=delta@(a-centre)
  hips=jw-hrel-V((dx,-.11,0))
  hips.y=cv(t,[(0,.612),(5,.524),(13,.502),(35,.488),(38,.442),(45,.34),(52,.16),(67,.12),(113,.14)])
  hips.x=max(-1.055,min(hips.x,-.618+sm(37,54,t)*.31))
  hips.z=cv(t,[(0,.805),(4,.705),(12,.777),(18,.737),(24,.772),(34,.719),(38,.682),(42,.743),(46,.695),(52,.693),(64,.773),(113,.817)])
  for side in '右左':
   v=hips+delta@(pt(side+'足')-centre)-boot(side,t)
   hips.z-=max(0.,v.z-math.sqrt(max(.10,.767**2-v.x**2-v.y**2)))
  d=jw-hips-hrel
  U=delta@(e-a);F=delta@(w0-e)
  upper=U.length;lower=F.length
  reach=min(upper+lower-.005,d.length)
  if d.length>reach:
   hips+=d.normalized()*(d.length-reach);d=d.normalized()*reach
  along=d.normalized();proj=(reach**2+upper**2-lower**2)/(2*reach)
  pole=face@V((-.22,-.77,-1.))
  ua=proj*along+(pole-pole.dot(along)*along).normalized()*math.sqrt(max(.000001,upper**2-proj**2))
  fa=d-ua
  qu=U.rotation_difference(ua)
  qe=(qu@F).rotation_difference(fa)@qu
  turn('右腕',delta.inverted()@qu@delta)
  turn('右ひじ',delta.inverted()@qu.inverted()@qe@delta)
  turn('右手首',delta.inverted()@qe.inverted()@q)
  key(b['頭'],'rotation_quaternion',Q(X,R(-z1-23+28*sm(43,59,t)))@Q(Y,R(-.3*yaw)))
  key(L,'rotation_quaternion',qr)
  key(L,'location',hips+delta@(L.location-centre))
  follow=sm(38,56,t)
  tar=V((.38+.83*follow,.345-.08*follow,1.46-.596*follow))
  tar.z+=cv(t,[(0,0),(38,-.053),(40,-.071),(44,0),(50,0),(51,.087),(52,-.024),(54,.003),(58,0)])
  az=R(-112-5*sm(1,33,t)+33*follow+4*sm(67,106,t))
  el=R(12+3*sm(1,33,t)+11*follow)
  dist=6.62-.56*sm(2,36,t)+1.14*follow-.6*sm(66,113,t)
  pos=tar+dist*V((cos(az)*cos(el),sin(az)*cos(el),sin(el)))
  bank=R(-3+6*sm(39,52,t)-2*sm(53,68,t))
  key(cam,'location',pos);key(cam,'rotation_quaternion',(tar-pos).to_track_quat('-Z','Y')@Q(Z,bank))
  if i%10==0:say(f,'w',r(w),'hip',r(hips),'d',r(d))
 data=flat();insert(s,data)
 for iteration in range(3):
  if iteration==1:ind=indices(s)
  tracks={}
  for i in range(227):
   t=i*.5;f=2685+t;s.frame_set(int(f),subframe=f%1)
   if iteration==0:
    error=ring.matrix_world.translation-original[i]
    if i%20==0:say('error',f,r(error))
   if iteration:v=coords(s)
   for side in '右左':
    h=b[side+'足ＩＫ']
    inv=(A.matrix_world@h.matrix@h.matrix_basis.inverted()).to_3x3().inverted()
    target=boot(side,t)
    correction=target-pt(side+'足首')
    if iteration:correction.z=target.z-.129-float(v[ind[side],2].min())
    key(h,'location',h.location+inv@correction)
  insert(s,flat())
 data.extend(flat())
 # Override the inherited location key at the outgoing half frame, too.
 for _,_,_,keys in data:
  assert keys[-1][0]==2798
  keys.append([2798.5,keys[-1][1]])
 (folder/(slug+'-plant.json')).write_text(json.dumps(data,separators=(',',':')))

def apply(scene):
 if scene.get("look11_planted"):return
 import ignite,fall,after_contact,ground9
 ignite.apply(scene)
 fall.insert(scene,json.loads(Path(__file__).with_name('plant.json').read_text()))
 # Particles born before breakaway finish cooling. No later births.
 for ob in scene.objects:
  if not ob.name.startswith(('Scuff','Friction trail','Shearing cinder')):continue
  curves=ob.animation_data.action.fcurves
  start=next(c for c in curves if c.data_path=='location').keyframe_points[0].co.x
  if start>2726.5:
   for c in curves:
    if c.data_path=='scale':
     for k in c.keyframe_points:k.co.y=0
     c.update()
 for name in ('Hot contact','Cool bounce'):
  light=scene.objects[name].data
  for c in light.animation_data.action.fcurves:
   if c.data_path=='energy':
    for k in c.keyframe_points:
     if k.co.x>2726.5:k.co.y=0.
    c.update()
  after_contact.key(light,'energy',2728.5,0.)
 debris=bpy.data.collections['Additional friction and debris']
 for side,t,p in [('右',45,.42),('左',55,.32)]:
  after_contact.add_ground(ground9,debris,(2685+t,2798,tuple(boot(side,t).xy),(-1,-.38),p))
 scene['look11_planted']=True
 scene.frame_set(2685)

def coords(s):
 import numpy as np
 ob=s.objects['林德薇恩_mesh'].evaluated_get(bpy.context.evaluated_depsgraph_get())
 mm=np.asarray(ob.matrix_world)
 co=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get("co",co)
 return co.reshape(-1,3)@mm[:3,:3].T+mm[:3,3]
def indices(s):
 import numpy as np
 s.frame_set(2700); A=s.objects['林德薇恩_arm']; v=coords(s)
 return {n:np.where(np.linalg.norm(v-np.array(A.matrix_world@A.pose.bones[n+'足首'].head),axis=1)<.26)[0] for n in '右左'}
def audit(s,folder,slug,timing):
 from bpy_extras.object_utils import world_to_camera_view
 import drive
 A=s.objects['林德薇恩_arm'];b=A.pose.bones
 def pt(n):return A.matrix_world@b[n].head
 ind=indices(s);rows=[]
 for i in range(0,227 if slug.startswith('auditpos') else 228,int(timing[0])):
  t=i/2;f=2685+t;s.frame_set(int(f),subframe=f%1)
  v=coords(s);p=[pt(n+'足首') for n in '右左']
  hp=pt('右手首')
  row=[i+5370,*[round(float(v[ind[n],2].min()),5) for n in '右左'],*[round((w-boot(n,t)).length,5) for w,n in zip(p,'右左')],*[r(world_to_camera_view(s,s.camera,w)) for w in [*p,pt('頭')]],r(hp),round(float(v[:,2].min()),5)]
  rows.append(row)
  if not i%12:say(*row[:7])
 (folder/(slug+'-plant-check.json')).write_text(json.dumps(rows))
 if not slug.startswith('auditpos'):drive.audit(s,folder,slug,timing)
