import bpy,json,math,statistics
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects;G=json.loads((W/'witness/geometry.json').read_text());a=O['艾尔妲_arm'];m=O['艾尔妲_mesh'];prop=O['SB_ELDREDA_PROP'];weapon=O['武器_mesh'];r=[]
def g(o,fil=None):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.data;me.calc_loop_triangles();ps=[e.matrix_world@v.co for v in me.vertices];ts=[tuple(t.vertices) for t in me.loop_triangles if fil is None or fil(t,me)]
 return ps,ts,BVHTree.FromPolygons(ps,ts,all_triangles=True)
ids=G['foot_ids'];locs=G['weapon_socket_local'];lc=next(c for c in a.pose.bones['左手首'].constraints if c.name=='R10 two handed grip L')
for f in range(487,730):
 s.frame_set(f);bpy.context.view_layer.update();em=m.evaluated_get(bpy.context.evaluated_depsgraph_get());x={'f':f,'feet':{},'palm':{},'chain':{},'left_grip_influence':lc.influence,'blade_forward_dot':(prop.matrix_world.to_3x3()@Vector((0,0,-1))).normalized().x}
 for side,hn,en in [('L','左手首','左ひじ'),('R','右手首','右ひじ')]:
  pp=[em.matrix_world@em.data.vertices[i].co for i in ids[side]];c=sum(pp,Vector())/len(pp);x['feet'][side]={'z':min(q.z for q in pp),'xy':list(c.xy),'stance':G['rows'][f-487]['feet'][side]['stance']}
  pb=a.pose.bones[hn];palm=a.matrix_world@(pb.head+.35*(pb.tail-pb.head));x['palm'][side]=(palm-prop.matrix_world@Vector(locs[side])).length;x['chain'][side]=(a.matrix_world@pb.head-a.matrix_world@a.pose.bones[en].tail).length
 if f<588:
  wp,wt,w= g(weapon,lambda t,me:me.polygons[t.polygon_index].material_index==0)
  hp,ht,h=g(m)
  pair=w.overlap(h);sockets=[prop.matrix_world@Vector(locs[k]) for k in 'LR']
  # count intersections outside intended gripping neighborhood (10cm around either palm).
  outside=[(i,j) for i,j in pair if min((((wp[wt[i][0]]+wp[wt[i][1]]+wp[wt[i][2]])/3)-sp).length for sp in sockets)>.10]
  x['weapon_own_body_pairs_outside_grips']=len(outside)
  # isolate blade zone (native actual -Z distal third); not shaft/hand.
  blade=[(i,j) for i,j in outside if all((prop.matrix_world.inverted()@wp[k]).z<.98 for k in wt[i])]
  x['blade_own_body_pairs']=len(blade)
 r.append(x)
summary={}
for side in 'LR':
 rs=[q for q in r if q['feet'][side]['stance']];summary[side]={'n':len(rs),'negative':sum(x['feet'][side]['z']<0 for x in rs),'min_gap':min(x['feet'][side]['z'] for x in rs),'max_gap':max(x['feet'][side]['z'] for x in rs),'max_slide':max(math.dist(x['feet'][side]['xy'],y['feet'][side]['xy']) for x,y in zip(rs,rs[1:]) if y['f']==x['f']+1),'max_grip_active':max(x['palm'][side] for x in r if side=='R' or x['left_grip_influence']>=.999),'max_chain':max(x['chain'][side] for x in r)}
summary['blade_combat_dot']=min(x['blade_forward_dot'] for x in r if x['f']>=588)
summary['self_blade_intersections_AB']=[(x['f'],x['blade_own_body_pairs']) for x in r if x.get('blade_own_body_pairs',0)]
summary['self_shaft_outside_grips_AB']=[(x['f'],x['weapon_own_body_pairs_outside_grips']) for x in r if x.get('weapon_own_body_pairs_outside_grips',0)]
print(json.dumps({k:v if not isinstance(v,list) else v[:20] for k,v in summary.items()},indent=2),flush=True)
(W/'witness/native_geometry.json').write_text(json.dumps({'summary':summary,'rows':r},indent=2))
