"""R4 fit lunge body projected size; refine local teaser shading and stitched sole."""
import bpy,math,json,random
from mathutils import Vector as V,Quaternion as Q
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view as uv
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;B=bpy.data.objects
la=B['林德薇恩_arm'];fx=B['SEG5 spinning ring / sword-local'];ta=B['TITAN_RIG'];c=B['S4 2685 diagonal lunge']
def U():bpy.context.view_layer.update()
def key(o,f,*ps):
 for p in ps:o.keyframe_insert(data_path=p,frame=f)
def w(a,n):return a.matrix_world@a.pose.bones[n].head
def eye(a):return (w(a,'左目')+w(a,'右目'))*.5
rows=[]
for f in [2685,2708,2744,2780,2798]:
 s.frame_set(f);U()
 T=fx.matrix_world.translation.copy();H=eye(la);hip=w(la,'下半身');THead=ta.matrix_world@next(p for p in ta.pose.bones if p.name.startswith('head_')).head
 rs=[fx.matrix_world@V((0,.56*math.cos(a*math.tau/16),.56*math.sin(a*math.tau/16))) for a in range(16)]
 center=(.69,.31);ht=(.39,.43);hipt=(.16,.75);tht=(.80,.13)
 guess=[-122,22,2.5,42,-20];bounds=[(-175,-40),(0,55),(1.4,4.0),(24,68),(-50,38)]
 def fun(p,ret=False):
  az,el,dist,lens,roll=p;az,el,roll=map(math.radians,(az,el,roll))
  loc=T+V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el)))*dist
  if loc.z<.08:return 100
  q=(T-loc).to_track_quat('-Z','Y')@Q((0,0,1),roll);iv=q.inverted()
  def proj(p):
   v=iv@(p-loc)
   if v.z>=-.04:return (100,100)
   return (center[0]+v.x/-v.z*lens/36,center[1]-v.y/-v.z*lens/36*16/9)
  h=proj(H);k=proj(hip);th=proj(THead);rr=[proj(x) for x in rs]
  rh=max(x[1] for x in rr)-min(x[1] for x in rr);rw=max(x[0] for x in rr)-min(x[0] for x in rr)
  e=lambda a,b:sum((x-y)**2 for x,y in zip(a,b))
  score=7*e(h,ht)+6*e(k,hipt)+1.3*e(th,tht)+2*(rh-.66)**2+2*(rw-.24)**2+.000008*(p[0]-guess[0])**2+.00002*(p[4]-guess[4])**2
  if ret:return loc,q,lens,h,k,th,rh,rw,score
  return score
 rng=random.Random(f);best=guess;score=fun(best)
 for i in range(1700):
  if i<500:p=[rng.uniform(l,h) for l,h in bounds]
  else:
   m=max(.008,.16*(1-(i-500)/1200));p=[max(l,min(h,v+rng.gauss(0,(h-l)*m))) for v,(l,h) in zip(best,bounds)]
  n=fun(p)
  if n<score:best,score=p,n
 loc,q,lens,h,k,th,rh,rw,score=fun(best,True)
 c.location=loc;c.rotation_quaternion=q;c.data.lens=lens;c.data.shift_x=.5-center[0];c.data.shift_y=(center[1]-.5)*9/16;key(c,f,'location','rotation_quaternion');key(c.data,f,'lens','shift_x','shift_y')
 rows.append({'f':f,'params':best,'eye':h,'hip':k,'titan_head':th,'ring_hw':[rh,rw],'score':score})
# Local shoe geometry, not character asset: darker fabric/skin and native stitch accents.
for name,color in [('SEG5 teaser sock/skin',(.075,.065,.07)),('SEG5 teaser dark fabric',(.012,.012,.016)),('SEG5 teaser strap',(.016,.014,.013)),('SEG5 teaser slipper sole',(.009,.008,.008))]:
 m=bpy.data.materials[name];m.diffuse_color=(*color,1);m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
st=bpy.data.materials.new('SEG5 seam stitch');st.diffuse_color=(.30,.24,.16,1);st.use_nodes=True;st.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.30,.24,.16,1)
for j in range(2):
 root=B['SEG5 teaser foot '+str(j)]
 cu=bpy.data.curves.new('SEG5 slipper stitching '+str(j),'CURVE');cu.dimensions='3D';cu.bevel_depth=.004;cu.bevel_resolution=0
 for i in range(30):
  a=math.tau*i/30;b=a+.10
  sp=cu.splines.new('POLY');sp.points.add(1)
  for p,t in zip(sp.points,[a,b]):p.co=(.174*math.cos(t),-.10+.341*math.sin(t),.087,1)
 ob=B.new(cu.name,cu);s.collection.objects.link(ob);ob.parent=root;cu.materials.append(st)
 for f,v in [(2492,True),(2799,False),(2888,True)]:ob.hide_render=v;key(ob,f,'hide_render')
for ob in [c,c.data]:
 for fc in ob.animation_data.action.fcurves:
  for kp in fc.keyframe_points:kp.interpolation='LINEAR'
s.frame_set(2492);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG5-r4.blend'),compress=True)
(O/'lunge-fit.json').write_text(json.dumps(rows,indent=2))
print('LUNGE_FIT',rows,flush=True)
