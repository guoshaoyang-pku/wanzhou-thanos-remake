"""Repair continuous shot framing after evaluating the actual native animated meshes.
No new cuts, no change to body, weapon, light or environment."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene;Z=V((0,0,1));Y=V((0,1,0));X=V((1,0,0))
test='--test' in sys.argv
D=json.loads((O/('sample_build_receipt.json' if test else 'build_receipt.json')).read_text())
L,lr,lm,LP,lpm=[bpy.data.objects[n] for n in D['roles']['L']];E,er,em,EP,epm=[bpy.data.objects[n] for n in D['roles']['E']]
tr=bpy.data.objects['TITAN_RIG'];T=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP'];magic=bpy.data.objects['SEG3 giant star spear']
def up():bpy.context.view_layer.update()
def cl(x):return max(0,min(1,x))
def ss(x):x=cl(x);return x*x*(3-2*x)
def cv(f,keys,sm=True):
 if f<=keys[0][0]:return V(keys[0][1]) if isinstance(keys[0][1],(list,tuple)) else keys[0][1]
 for (a,x),(b,y) in zip(keys,keys[1:]):
  if f<=b:
   t=(f-a)/(b-a);t=ss(t) if sm else t
   return V(x).lerp(V(y),t) if isinstance(x,(tuple,list)) else x+(y-x)*t
 return V(keys[-1][1]) if isinstance(keys[-1][1],(list,tuple)) else keys[-1][1]
def wp(r,n):return r.matrix_world@r.pose.bones[n].head
def tp(prefix):return tr.matrix_world@next(p for p in tr.pose.bones if p.name.startswith(prefix)).head
def setcam(c,loc,look,lens,roll,f,alpha=1):
 loc=V(loc);q=(V(look)-loc).to_track_quat('-Z','Y')@Q(Z,math.radians(roll))
 c.location=c.location.lerp(loc,alpha);c.rotation_quaternion=c.rotation_quaternion.slerp(q,alpha);c.data.lens=c.data.lens*(1-alpha)+lens*alpha
 c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);c.data.keyframe_insert('lens',frame=f)
def place_uv(loc,point,lens,u,v,roll=0):
 q=(V(point)-loc).to_track_quat('-Z','Y')@Q(Z,math.radians(roll));d=(V(point)-loc).length
 # positive screen u requires aim to left; v below center requires aim above.
 return V(point)+q@V(((.5-u)*d*36/lens,(v-.5)*d*36/lens*9/16,0))
def aim_magic(f):
 # actual updated world matrix, not the previous evaluated frame.
 mp=magic.matrix_world;q=mp.to_quaternion()
 z=cv(f,[(1645,-1.18),(1649,-.92),(1689,-.62),(1698,-.18),(1725,.65),(1752,.34),(1764,-1.20)])
 p=mp@V((0,0,z));side=q@Y
 d=cv(f,[(1645,18),(1649,8.5),(1689,7.7),(1698,7.0),(1725,6.3),(1752,5.7),(1764,16)])
 dz=cv(f,[(1645,-3),(1689,-1.0),(1732,3.5),(1764,9)])
 loc=p+side*d+Z*dz
 lens=cv(f,[(1645,33),(1650,43),(1689,43),(1725,45),(1764,35)])
 roll=cv(f,[(1645,-12),(1650,-14),(1689,-6),(1725,4),(1764,10)])
 return loc,p,lens,roll
# Get exact preceding endpoint for the camera continuation.
s.frame_set(1764);up();end=aim_magic(1764)
frames=[1428,1536,1698,1878] if test else list(range(1419,1433))+list(range(1524,1577))+list(range(1645,1883))
receipt={}
for f in frames:
 s.frame_set(f);up();c=s.camera
 if f<1433:
  h=wp(lr,'頭');face=L.rotation_quaternion@V((0,-1,0));right=L.rotation_quaternion@X
  loc=h+face*.42-right*1.12-Z*.13;lens=32
  look=place_uv(loc,h,lens,.29,.34,-7)
  setcam(c,loc,look,lens,-7,f,ss((f-1419)/6))
 elif f<1577:
  # keep actual face in same shot; enlarge until close-up, then continue the old wrist orbit.
  if f<=1545:
   h=wp(er,'頭');face=E.rotation_quaternion@V((0,-1,0));d=.68;loc=h+face*d+Z*.09
   lens=65;look=place_uv(loc,h+Z*.085,lens,.50,.52,0)
   setcam(c,loc,look,lens,0,f,ss((f-1524)/5)*(1-ss((f-1544)/5)))
 elif f<=1764:
  loc,look,lens,roll=aim_magic(f)
  if f<1650:
   alpha=ss((f-1644)/6);loc=V((0,-6,1)).lerp(loc,alpha);look=V((-3.6,4,12)).lerp(look,alpha)
  setcam(c,loc,look,lens,roll,f)
 elif f<=1837:
  dest=cv(f,[(1765,(11,17,36)),(1783,(8,12,31)),(1810,(4,6,25)),(1833,(2.8,3.9,13)),(1837,(2.8,3.7,10))])
  look=cv(f,[(1765,(15,23,5)),(1783,(7,11,0)),(1810,(4,5,0)),(1833,(2.46,2,0)),(1837,(2.46,2,1.3))])
  t=ss((f-1764)/16)
  loc=end[0].lerp(dest,t);look=end[1].lerp(look,t)
  lens=cv(f,[(1765,35),(1783,31),(1833,35),(1837,36)]);roll=cv(f,[(1765,10),(1790,-8),(1837,0)])
  setcam(c,loc,look,lens,roll,f)
 else:
  # Eye midpoint from real facial bones. Camera faces the actual cornea normal, not root forward.
  eyes=(tp('R_eye_89_')+tp('L_eye_92_'))/2
  lids=(tp('R_eye_lid_upper_mid_')+tp('L_eye_lid_upper_mid_'))/2
  face=lids-eyes;face.z=0;face.normalize()
  d=cv(f,[(1838,8.5),(1842,5.0),(1846,2.6),(1851,1.48),(1860,1.24),(1868,.92),(1874,.48),(1882,.24)])
  a=math.radians(cv(f,[(1838,80),(1846,48),(1851,20),(1868,8),(1882,0)]))
  look=eyes+Z*cv(f,[(1838,-1.2),(1846,-.18),(1851,-.10),(1868,-.06),(1874,-.025),(1882,-.012)])
  loc=look+face*(d*math.cos(a))+Z*(d*math.sin(a))
  lens=cv(f,[(1838,36),(1846,42),(1851,46),(1868,52),(1882,56)])
  if f<1843:
   u=ss((f-1837)/6);loc=V((2.8,3.7,10)).lerp(loc,u);look=V((2.46,2,1.3)).lerp(look,u)
  setcam(c,loc,look,lens,0,f)
 up()
 receipt[f]={'camera':c.name,'location':list(c.location),'lens':c.data.lens}
if test:
 for f in frames:
  s.frame_set(f);s.render.filepath=str(O/'samples'/f'polish_test_{f}.png');bpy.ops.render.render(write_still=True)
else:
 s.frame_set(1384);bpy.context.preferences.filepaths.save_version=0;s.render.filepath=str(O/'frames/f')
 bpy.ops.wm.save_as_mainfile(filepath=str(O/'SEG3-blocking.blend'));(O/'camera_polish_receipt.json').write_text(json.dumps(receipt,indent=1))
print('CAMERA_POLISH',len(receipt),flush=True)
