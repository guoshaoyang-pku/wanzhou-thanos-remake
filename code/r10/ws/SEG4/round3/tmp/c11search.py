import bpy,sys
sys.path.insert(0,'src');import framelib as FL
from mathutils import Vector as V
s=bpy.context.scene;ob=bpy.data.objects;s.frame_set(2345)
T=ob['TITAN_ROOT'];Tb=FL.mesh_pts([o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and o.name!='TITAN.helmet'])
D=FL.mesh_pts([ob['德蕾琪娜_mesh']])
res=[]
for lens in (16,20,24,28,32):
  for az in range(-60,41,5):
    for el in (0,4,8,12):
      C,q,bb=FL.solve(Tb,(.45,.10,.85,.90),FL.dirvec(az,el),lens,0,'h')
      if bb is None or C.z<.2:continue
      b2=FL.clip_bbox(FL.bbox(D,C,q,lens))
      if not b2:continue
      e=abs((b2[2]-b2[0])-.40)/.4+abs((b2[3]-b2[1])-.45)/.45+abs((bb[2]-bb[0])-.40)/.4+abs((b2[0]+b2[2])/2-.30)
      res.append((round(e,3),lens,az,el,[round(x,2) for x in bb],[round(x,2) for x in b2]))
res.sort()
for r in res[:12]:print('R',r)
