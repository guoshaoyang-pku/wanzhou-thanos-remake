import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1]
s=bpy.context.scene
hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh'];S=bpy.data.objects['SB_DRACAENE_PROP'];sword=bpy.data.objects['TITAN_REPLACE_blade'];other=bpy.data.objects['TITAN_REPLACE_opposite_blade']
proxy=[o for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.name.split('_')[-1] not in ['blade','opposite_blade','hilt','guard','handL','handR'] and o not in [sword,other] and o.name not in ['TITAN_REPLACE_opposite_blade']]
# Exclude palm-handle grasp, but test actual blade against all body parts incl hands.
proxy=[o for o in proxy if o.name not in ['TITAN_REPLACE_opposite_blade']]
hands=[bpy.data.objects['TITAN_REPLACE_handL'],bpy.data.objects['TITAN_REPLACE_handR']]
data=json.loads((O/'blocking_receipt.json').read_text())
front=Vector(data['front_support_local'])
cuts=data['cuts']
def bvh(obj,dg):
 e=obj.evaluated_get(dg);m=e.to_mesh()
 vv=[e.matrix_world@v.co for v in m.vertices]
 m.calc_loop_triangles();tri=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vv,tri,all_triangles=True,epsilon=0),vv
def count(a,b):return len(a.overlap(b))
out={}; errors=[]
keys=set([990,999,1013,1015,1020,1052,1089,1101,1116,1130,1154,1165,1166,1175,1185,1204,1222,1232,1236,1260,1262,1266,1275,1290,1313,1335,1336,1360,1383])
for f in range(990,1384):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 expected='B%02d'%next(i for i in range(15) if cuts[i]<=f<cuts[i+1])
 if s.camera.name!=expected:errors.append([f,s.camera.name,expected])
 hb,hv=bvh(hero,dg);sb,sv=bvh(shield,dg);bb,bv=bvh(sword,dg);ob,ov=bvh(other,dg)
 tip=sword.matrix_world.translation;sp=S.matrix_world@front
 h_s=count(hb,sb);h_b=count(hb,bb)+count(hb,ob);s_b=count(sb,bb)+count(sb,ob)
 t_s=0;t_b=0;t_h=0
 for t in proxy+hands:
  tb,tv=bvh(t,dg)
  t_s+=count(tb,sb);t_b+=count(tb,bb)+count(tb,ob);t_h+=count(tb,hb)
 # Blade tip to actual triangle surface. Support-plane signed penetration from all main blade vertices.
 surf,normal,idx,dist=sb.find_nearest(tip)
 n=S.matrix_world.to_quaternion()@Vector((0,-1,0))
 clearance=min((v-sp).dot(n) for v in bv)
 g={'camera':s.camera.name,'hero_shield_pairs':h_s,'hero_blade_pairs':h_b,'shield_blade_pairs':s_b,'titan_shield_pairs':t_s,'titan_blade_pairs':t_b,'titan_hero_pairs':t_h,'blade_tip_to_shield_surface_m':dist,'blade_support_plane_clearance_m':clearance,'hero_lowest_vertex_z':min(v.z for v in hv),'shield_lowest_vertex_z':min(v.z for v in sv)}
 out[f]=g
 if f%30==0:print('AUDIT',f,flush=True)
summary={'camera_marker_mismatch':errors,'frames':len(out),'collision_frames':{k:sum(x[k]>0 for x in out.values()) for k in ['hero_shield_pairs','hero_blade_pairs','shield_blade_pairs','titan_shield_pairs','titan_blade_pairs','titan_hero_pairs']},'contact_frames':{},'minimum_hero_z':min(x['hero_lowest_vertex_z'] for x in out.values()),'minimum_shield_z':min(x['shield_lowest_vertex_z'] for x in out.values())}
for f in [1020,1095,1130,1165,1166,1204,1232,1260,1262]:
 summary['contact_frames'][f]=out[f]
(O/'geometry.json').write_text(json.dumps({'summary':summary,'frames':out},indent=1))
print(json.dumps(summary,indent=1),flush=True)
