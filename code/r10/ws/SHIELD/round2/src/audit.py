import bpy,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=bpy.data.objects['德蕾琪娜_arm'];hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh'];S=bpy.data.objects['SB_DRACAENE_PROP'];sword=bpy.data.objects['TITAN_REPLACE_blade'];other=bpy.data.objects['TITAN_REPLACE_opposite_blade']
proxy=[o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.type=='MESH' and o.parent is None and o!=sword]
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
def bvh(obj,dg):
 e=obj.evaluated_get(dg);m=e.to_mesh();vs=[e.matrix_world@v.co for v in m.vertices];m.calc_loop_triangles();tris=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,tris,all_triangles=True,epsilon=0),vs
def num(a,b):return len(a.overlap(b))
def wp(name):return r.matrix_world@r.pose.bones[name].head
out={};hits=[1020,1095,1130,1165,1166,1204,1232,1260,1262]
for f in range(990,1384):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 hb,hv=bvh(hero,dg);sb,sv=bvh(shield,dg);bb,bv=bvh(sword,dg);ob,ov=bvh(other,dg)
 t_s=t_h=t_b=0;parts=[]
 for t in proxy:
  tb,tv=bvh(t,dg);a=num(tb,sb);b=num(tb,hb);c=num(tb,bb)+num(tb,ob)
  t_s+=a;t_h+=b;t_b+=c
  if a or b or c:parts.append([t.name,a,b,c])
 _,_,_,dist=sb.find_nearest(sword.matrix_world.translation)
 held=1013<=f<=1263
 wrists={};bends={};palms={}
 for side in ['左','右']:
  a,b,c=[wp(side+n) for n in ['腕','ひじ','手首']]
  bends[side]=math.degrees((b-a).angle(c-b))
  if held:
   e=bpy.data.objects['R2_GRIP_TARGET_'+side];bar=bpy.data.objects['R2_HANDLE_CENTER_'+side]
   wrists[side]=(c-e.matrix_world.translation).length
   palm=(c+wp(side+'中指１'))*.5
   palms[side]=(palm-bar.matrix_world.translation).length
 exp='B%02d'%next(i for i in range(15) if cuts[i]<=f<cuts[i+1])
 out[f]={'expected_camera':exp,'camera':s.camera.name,'wrist_errors_m':wrists,'palm_to_handle_center_m':palms,'elbow_bends_deg':bends,
 'hero_shield_pairs':num(hb,sb),'hero_blade_pairs':num(hb,bb)+num(hb,ob),'shield_blade_pairs':num(sb,bb)+num(sb,ob),'titan_shield_pairs':t_s,'titan_hero_pairs':t_h,'titan_blade_pairs':t_b,'proxy_pairs':parts,'tip_to_shield_m':dist,
 'hero_min_z':min(v.z for v in hv),'shield_min_z':min(v.z for v in sv)}
 if f%60==0:print('AUDIT',f,flush=True)
counts={k:sum(v[k]>0 for v in out.values()) for k in ['hero_shield_pairs','hero_blade_pairs','shield_blade_pairs','titan_shield_pairs','titan_hero_pairs','titan_blade_pairs']}
summary={'frames':len(out),'camera_mismatch':sum(x['camera']!=x['expected_camera'] for x in out.values()),'collision_frames':counts,
 'min_elbow_deg':min(v for x in out.values() for v in x['elbow_bends_deg'].values()),'max_wrist_error_m':max(v for x in out.values() for v in x['wrist_errors_m'].values()),
 'max_palm_to_handle_center_m':max(v for x in out.values() for v in x['palm_to_handle_center_m'].values()),
 'hero_min_z':min(x['hero_min_z'] for x in out.values()),'shield_min_z':min(x['shield_min_z'] for x in out.values()),
 'contact_distances_m':{f:out[f]['tip_to_shield_m'] for f in hits}}
(O/'geometry.json').write_text(json.dumps({'summary':summary,'frames':out},indent=1));print(json.dumps(summary,indent=1))
