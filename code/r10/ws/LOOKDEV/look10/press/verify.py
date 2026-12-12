import bpy,math
from mathutils.bvhtree import BVHTree as BVH
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as pr
import json
def tree(obs):
 vs=[];faces=[];dg=bpy.context.evaluated_depsgraph_get()
 for o in obs:
  ob=o.evaluated_get(dg);me=ob.data;off=len(vs)
  vs.extend(ob.matrix_world@v.co for v in me.vertices)
  faces.extend(tuple(i+off for i in p.vertices) for p in me.polygons)
 return vs,faces,BVH.FromPolygons(vs,faces)
def audit(scene,step,folder):
 s=scene;o=s.objects;L=o['林德薇恩_arm'];T=o['TITAN_RIG'];grip=o['TITAN_SWORD_GRIP'];p=o['SB_LINDVERNE_PROP'];fx=o['SEG5 spinning ring / sword-local']
 body=[c for c in o['TITAN_ROOT'].children_recursive if c.type=='MESH' and c.name!='TITAN.helmet' and not c.hide_render];blades=[c for c in grip.children_recursive if c.type=='MESH' and c.name.startswith('Line')]
 arm=o['林德薇恩_mesh'];head=next(b for b in T.pose.bones if b.name.startswith('head_'));rows=[]
 def pt(b):return b.id_data.matrix_world@b.head
 def handface(j):
  return all(any(arm.vertex_groups[w.group].name.startswith(('右中指','右人指','右薬指','右小指','右親指','右手首','右手捩')) and w.weight>.15 for w in arm.data.vertices[k].groups) for k in h[1][j])
 for tick in sorted(set(range(5210,5370,step))|{5369}):
  if tick==5369:
   import sys
   sys.path.insert(0,'/data/r10render/look3/look6-4k60/overrides/shot-repair-v1/config')
   from cut_guard import apply as guard
   s.frame_set(2684);guard(s,2684)
  s.frame_set(tick//2,subframe=.5*(tick%2))
  g=tree([o['武器_mesh']]);b=tree(blades);a=tree(body);h=tree([arm]);rim=tree([c for c in fx.children if c.type=='MESH'])
  counts=[len(u[2].overlap(v[2])) for u,v in [(g,a),(b,a),(b,h),(g,b),(a,h),(rim,a),(rim,b),(rim,h)]]
  outside=sum(1 for i,j in g[2].overlap(h[2]) if not handface(j))
  ring_edge=[fx.matrix_world@V((0,.56*math.cos(j*math.tau/192),.56*math.sin(j*math.tau/192))) for j in range(192)]
  gap=min(b[2].find_nearest(u)[3] for u in ring_edge)-.033
  norm=(fx.matrix_world.to_3x3()@V((1,0,0))).normalized();blade=(p.matrix_world.to_3x3()@V((1,0,0))).normalized()
  co=[pr(s,s.camera,pt(b)) for b in [L.pose.bones['頭'],head]];w=pt(L.pose.bones['右手首']);hub=(fx.matrix_world.translation-p.matrix_world.translation).cross(blade).length
  row={'tick':tick,'hits':counts,'weapon_nonhand':outside,'gap_m':round(gap,5),'plane_axis_deg':round(math.degrees(math.asin(min(1.,abs(norm.dot(blade))))),6),'hub_offset_m':round(hub,6),'head_uv':[[round(v.x,4),round(1-v.y,4)] for v in co],'wrist_grip_m':round((w-p.matrix_world.translation).length,5),'head_world':[[round(v,3) for v in pt(b)] for b in [L.pose.bones['頭'],head]],'ring_world':list(fx.matrix_world.translation)}
  rows.append(row)
  if tick%24==2:print('LOOK10 audit',tick,counts,outside,gap,flush=True)
 (folder/f'audit{step}.json').write_text(json.dumps(rows));print('LOOK10 audit finish',len(rows))
