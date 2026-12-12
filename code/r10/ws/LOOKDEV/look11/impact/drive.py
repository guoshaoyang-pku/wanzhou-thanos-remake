from mathutils import Vector as V,Quaternion as Q
from mathutils.bvhtree import BVHTree as BVH
from bpy_extras.object_utils import world_to_camera_view as uv
import bpy,math,json
from pathlib import Path
from valid import tree
from math import cos,sin,tau
def parts(s):
 o=s.objects
 return [c for c in o['TITAN_ROOT'].children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render]
def fmt(p):return [round(x,3) for x in p]
def probe(s,times):
 o=s.objects;L=o['SB_LINDVERNE'];ring=o['SEG5 spinning ring / sword-local'];T=o['TITAN_RIG']
 s.frame_set(2718)
 print('DATA root',L.parent,L.rotation_mode,fmt(L.scale),L.constraints[:],fmt(L.location),fmt(L.matrix_world.translation))
 print('DATA props',[(p.name,fmt(p.dimensions),p.parent.name) for p in ring.children if p.type=='MESH'][:5])
 print('DATA ring',fmt(ring.matrix_world.to_scale()),len(ring.children))
 for ob in parts(s):
  print('DATA p',ob.name,fmt(ob.dimensions),[m.name for m in ob.data.materials][:6])
 for f in map(float,times):
  s.frame_set(int(f),subframe=f%1)
  core=T.matrix_world@next(b for b in T.pose.bones if b.name.startswith('spine_04_')).head
  R=ring.matrix_world.translation
  d=R-o['林德薇恩_arm'].matrix_world@o['林德薇恩_arm'].pose.bones['右手首'].head
  q=ring.matrix_world.to_quaternion()
  c=R+d.normalized()*.56
  print('DATA pose',f,fmt(R),fmt(d.normalized()),fmt(c),fmt(core),'normal',fmt(q@V((1,0,0))))
  dst=[]
  for ob in parts(s):
   tr=tree([ob])[2]
   if not tr:continue
   pt,n,i,g=tr.find_nearest(c)
   if pt is None or g>.62:continue
   ray=tr.ray_cast(R,d.normalized(),2)
   dst.append((ob.name,round(g,3),fmt(pt),round(ray[3]-.56,3) if ray[0] else '-'))
  print('DATA dst',f,sorted(dst,key=lambda k:k[1])[:5])
def smooth(a,b,t):
 u=max(0,min(1,(t-a)/(b-a)));return u*u*(3-2*u)
def curve(t,knots):
 for (a,x),(b,y) in zip(knots,knots[1:]):
  if t<=b:return x+(y-x)*smooth(a,b,t)
 return knots[-1][1]

def bodyframe(s):
 T=s.objects['TITAN_RIG']
 def pos(n):return T.matrix_world@next(b for b in T.pose.bones if b.name.startswith(n+'_')).head
 core=pos('spine_04');up=(core-pos('pelvis')).normalized()
 axis=V((up.z,0,-up.x)).normalized();return core,up,axis
def sweep(s,R,step=256):
 o=s.objects;q=o['SEG5 spinning ring / sword-local'].matrix_world.to_quaternion()
 core,up,axis=bodyframe(s)
 shell=tree([o['TITAN.shell.Chest']])[2]
 # Sample the surface depth at the edge of the illuminated ring.
 records=[]
 for i in range(step):
  a=i*tau/step;v=q@V((0,.56*cos(a),.56*sin(a))); edge=R+v
  hit=shell.ray_cast(edge-axis*.78,axis,1.8)
  if hit[0] is not None:records.append((.78-hit[3],hit[0],edge,v))
 return records
def bake(s,folder,slug):
 o=s.objects;L=o['SB_LINDVERNE'];ring=o['SEG5 spinning ring / sword-local']
 data={'keys':[],'fall':{},'hot':{},'upper':{},'depth':{}}
 baseline=json.loads((folder/'fall.json').read_text())['contacts']
 for i in range(228):
  t=i*.5;f=2685+t;s.frame_set(int(f),subframe=f%1)
  core,up,axis=bodyframe(s);R=ring.matrix_world.translation
  weight=smooth(0,5,t)*(1-smooth(44,49.5,t))
  R2=R.copy()
  if weight:
   level=curve(t,[(0,.06),(5,-.03),(12,-.035),(19,.002),(25,-.05),(32,-.018),(37,.017),(39,.01),(42,-.06),(48,-.10)])
   R2+=up*(level+.031-(R-core).dot(up))
   R2.y=core.y+curve(t,[(0,-.08),(13,-.078),(19,-.04),(25,-.015),(33,.002),(39,.008),(42,-.054),(47,-.26),(49,-.388)])
   samples=sweep(s,R2)
   depth=curve(t,[(0,.04),(5,.108),(11,.077),(18,.049),(24,.108),(30,.076),(34,.068),(38,.041),(39,.052),(41,.184),(44,.151),(47,.08),(51,0)])
   R2+=axis*(depth-max(x[0] for x in samples))
   R2=R.lerp(R2,weight)-up*(.105*smooth(0,1.4,t)*(1-smooth(2.5,5,t)))
  data['keys'].append([f,list(L.location+R2-R)])
  k=str(int(f))
  if i%2:continue
  primary=secondary=V(baseline[int(t)])
  if t<=52:
   edge=sweep(s,R2,512)
   peak=max((x[0] for x in edge),default=-.5)
   embedded=[r for r in edge if r[0]>=0]
   if embedded:
    primary=min(embedded,key=lambda r:r[2].dot(up))[1]
    secondary=max(embedded,key=lambda r:r[2].dot(up))[1]
   data['depth'][k]=round(peak,4)
   if not t%3:print('DATA bake',k,fmt(R2-R),round(peak,3),len(embedded),fmt(primary),flush=True)
  data['fall'][k]=list(primary); data['upper'][k]=list(secondary)
 (folder/(slug+'-contacts.json')).write_text(json.dumps(data,separators=(',',':')))

def audit(s,folder,slug,timing):
 o=s.objects; L=o['林德薇恩_mesh']; prop=o['武器_mesh'];ring=o['SEG5 spinning ring / sword-local']
 blades=[c for c in o['TITAN_SWORD_GRIP'].children_recursive if c.type=='MESH' and c.name.startswith('Line')]
 rim=[c for c in ring.children if c.type=='MESH']
 head=o['TITAN.face'];shell=o['TITAN.shell.Chest'];skin=o['TITAN.body']
 abd=o["TITAN.shell.Abdomen"]
 outer=[c for c in parts(s) if c not in (head,shell,skin,abd)]
 def overlaps(x,y):return len(x.overlap(y))
 result=[]
 for tick in range(5370,5598,int(timing[0])):
  f=tick/2
  if tick==5597:
   import sys
   sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config'); import cut_guard
   s.frame_set(2798);cut_guard.apply(s,2798)
  s.frame_set(int(f),subframe=f%1)
  core,u,a=bodyframe(s)
  H,S,B,E=[tree(k)[2] for k in ([head],[shell],[skin],outer)]
  w=tree(blades)[2];v=tree([L]);g=tree([prop])[2];r=tree(rim)[2]
  h=v[2]
  plane=abs((ring.matrix_world.to_quaternion()@V((1,0,0))).dot(o['SB_LINDVERNE_PROP'].matrix_world.to_quaternion()@V((1,0,0))))
  row=[tick,overlaps(r,S),overlaps(r,B),overlaps(r,H),overlaps(r,E),overlaps(r,w),overlaps(r,h),overlaps(w,h),overlaps(w,g),*(sum(overlaps(d,p) for d in [B,E,H,S]) for p in [h,g]),round(min(x.z for x in v[0]),5),round(plane,8)]
  row.append(overlaps(r,tree([abd])[2]))
  if row[4]:print("DATA EXT",f,[(q.name,overlaps(r,tree([q])[2])) for q in outer],flush=True)
  result.append(row)
  if f<2740 and (not tick%6 or any(row[3:11])):print('DATA valid',row,flush=True)
 (folder/(slug+'-check.json')).write_text(json.dumps(result))
