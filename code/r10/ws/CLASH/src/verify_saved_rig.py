import bpy,json,math,statistics
from pathlib import Path
from mathutils import Vector
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects;d=json.loads((W/'witness/geometry.json').read_text());a=O['艾尔妲_arm'];m=O['艾尔妲_mesh'];prop=O['SB_ELDREDA_PROP'];p=O['武器_mesh'];arms=['左手首','右手首'];r=[]
for f in range(487,730):
 s.frame_set(f);bpy.context.view_layer.update();em=m.evaluated_get(bpy.context.evaluated_depsgraph_get());x={'f':f,'feet':{},'palm':{},'chain':{}}
 for side,hn in zip('LR',arms):
  pts=[em.matrix_world@em.data.vertices[i].co for i in d['foot_ids'][side]]
  c=sum(pts,Vector())/len(pts)
  x['feet'][side]={'z':min(q.z for q in pts),'xy':list(c.xy),'stance':d['rows'][f-487]['feet'][side]['stance']}
  pb=a.pose.bones[hn];palm=a.matrix_world@(pb.head+.35*(pb.tail-pb.head));x['palm'][side]=(palm-prop.matrix_world@Vector(d['weapon_socket_local'][side])).length
  elbow=a.pose.bones['左ひじ' if side=='L' else '右ひじ'];x['chain'][side]=(a.matrix_world@pb.head-a.matrix_world@elbow.tail).length
 r.append(x)
summary={}
for side in 'LR':
 rs=[q for q in r if q['feet'][side]['stance']];summary[side]={'n':len(rs),'min_gap':min(x['feet'][side]['z'] for x in rs),'max_gap':max(x['feet'][side]['z'] for x in rs),'max_slide':max(math.dist(x['feet'][side]['xy'],y['feet'][side]['xy']) for x,y in zip(rs,rs[1:]) if y['f']==x['f']+1),'max_grip':max(x['palm'][side] for x in r),'max_chain':max(x['chain'][side] for x in r)}
print(json.dumps(summary,indent=2));(W/'witness/saved_rig.json').write_text(json.dumps({'summary':summary,'rows':r},indent=2))
