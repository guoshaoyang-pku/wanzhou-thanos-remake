import bpy,numpy as np
from mathutils import Vector as V
S=bpy.context.scene;O=bpy.data.objects
def pts(o):
  dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.data
  a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
  m=np.array(e.matrix_world);return a@m[:3,:3].T+m[:3,3]
for f,prop,ms in [(2244,'SB_LINDVERNE_PROP',['武器_mesh.002']),(2340,'SB_DRACAENE_PROP',['武器_mesh']),(2244,'TITAN_SWORD_GRIP',None)]:
  S.frame_set(f);p=O[prop]
  obs=[O[m] for m in ms] if ms else [o for o in p.children_recursive if o.type=='MESH']
  P=np.concatenate([pts(o) for o in obs]);inv=np.array(p.matrix_world.inverted())
  L=P@inv[:3,:3].T+inv[:3,3]
  print(prop,'world scale',p.matrix_world.to_scale(),'local bbox',L.min(0).round(3),L.max(0).round(3))
  if not ms:
    for o in obs:
      Q=pts(o)@inv[:3,:3].T+inv[:3,3];print('  ',o.name,Q.min(0).round(2),Q.max(0).round(2))
  # world extents
  print('  world bbox',P.min(0).round(2),P.max(0).round(2))
ta=O['TITAN_RIG'];h=next(b for b in ta.pose.bones if b.name.startswith('hand_r'))
S.frame_set(2244);K=(ta.matrix_world@h.matrix).inverted()@O['TITAN_SWORD_GRIP'].matrix_world
print('K',[list(map(lambda x:round(x,4),r)) for r in K])
print('tw constraint inverse',[list(map(lambda x:round(x,4),r)) for r in O['TITAN_SWORD_GRIP'].constraints[0].inverse_matrix])
# Thanos dims
T=O['TITAN_ROOT'];body=[o for o in T.children_recursive if o.type=='MESH' and not o.hide_render]
P=np.concatenate([pts(o) for o in body]);print('T world bbox',P.min(0).round(2),P.max(0).round(2))
for n,a in [('D','德蕾琪娜_arm'),('L','林德薇恩_arm')]:
  ar=O[a];print(n,[ (b, [round(x,3) for x in ar.pose.bones[b].bone.head_local]) for b in ['上半身','首','頭','左腕','左ひじ','左手首','右腕','右ひじ','右手首','左足ＩＫ','右足ＩＫ','下半身','センター' if 'センター' in ar.pose.bones else '上半身']])
  print('  bones',[b.name for b in ar.pose.bones][:80])
