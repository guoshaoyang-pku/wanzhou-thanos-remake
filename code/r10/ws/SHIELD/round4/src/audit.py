"""Saved-scene readback of external mesh collisions and 9 physical anchor distances."""
import bpy,json,math,hashlib,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
r=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
hr=bpy.data.objects['德蕾琪娜_arm'];hero=bpy.data.objects['德蕾琪娜_mesh'];shield=bpy.data.objects['武器_mesh'];S=bpy.data.objects['SB_DRACAENE_PROP']
body=[o for o in root.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
allweapon=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render]
blade=[o for o in allweapon if 'Sable' in o.name or 'Cobertor' in o.name]
grip=[o for o in allweapon if o not in blade]
assert body and blade and grip
cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]
hits=[1020,1095,1130,1165,1166,1204,1232,1260,1262]
trial='--samples' in sys.argv
old=json.loads((O/('trial_receipt.json' if trial else 'retarget_receipt.json')).read_text())['frames']
def combined(objs,dg):
 vs=[];tris=[]
 for o in objs:
  e=o.evaluated_get(dg);m=e.to_mesh();off=len(vs);vs.extend([e.matrix_world@v.co for v in m.vertices]);m.calc_loop_triangles()
  tris.extend([tuple(off+x for x in t.vertices) for t in m.loop_triangles]);e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,tris,all_triangles=True,epsilon=0),vs
def dist(t,p):
 d=t.find_nearest(p)[3];return float(d) if d is not None else None
def num(a,b):return len(a.overlap(b))
def bp(arm,n):return arm.matrix_world@next(p for p in arm.pose.bones if p.name.startswith(n+'_')).head
def uv(p):v=world_to_camera_view(s,s.camera,p);return [v.x,1-v.y,v.z]
tpl=json.loads((O/'grip-template.json').read_text());factor=2.3*1.40165/3.6
offsets={k:Vector(v['sword_local_position'])*factor for k,v in tpl['hands'].items()}
solve=json.loads((O/'SHIELD-r4-pose_solve_final.json').read_text())['frames']
from mathutils import Quaternion
out={}
for f in (list(map(int,old)) if trial else range(990,1384)):
 s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 hb,hv=combined([hero],dg);sb,sv=combined([shield],dg);tb,tv=combined(body,dg);wb,wv=combined(allweapon,dg);bb,bv=combined(blade,dg);gb,gv=combined(grip,dg)
 exp='B%02d'%next(i for i in range(15) if cuts[i]<=f<cuts[i+1])
 anchor=Vector(old[str(f)]['old_anchor'])
 contact=old[str(f)]['held']
 # Actual original anchor -> both native sword and native shield; no empty-only readback.
 dc=dist(wb,anchor);ds=dist(sb,anchor)
 face=S.rotation_quaternion@Vector((0,-1,0));sc=S.matrix_world@Vector((0,0,-.6287))
 camdir=(s.camera.location-sc).normalized()
 hero_head=hr.matrix_world@hr.pose.bones['頭'].head
 dct={'camera':s.camera.name,'expected_camera':exp,'hero_shield':num(hb,sb),'hero_sword':num(hb,wb),'shield_sword':num(sb,wb),
      'titan_shield':num(tb,sb),'titan_hero':num(tb,hb),'titan_blade':num(tb,bb),'titan_grip':num(tb,gb),
      'hero_min_z':min(v.z for v in hv),'titan_min_z':min(v.z for v in tv),'sword_min_z':min(v.z for v in wv),'shield_min_z':min(v.z for v in sv),
      'contact':contact,'anchor_sword_distance_m':dc,'anchor_shield_distance_m':ds,'sword_center_error_m':(sw.matrix_world.translation-Vector(old[str(f)]['desired_sword_center'])).length,
      'shield_front_camera_dot':face.dot(camdir),'hero_head_uv':uv(hero_head),'titan_head_uv':uv(bp(r,'head')),
      'body_parts':{}}
 if dct['titan_shield'] or dct['titan_hero'] or dct['titan_blade']:
  for o in body:
   t,_=combined([o],dg);a,b,c=num(t,sb),num(t,hb),num(t,bb)
   if a or b or c:dct['body_parts'][o.name]=[a,b,c]
 side='rl' if r['TwoHandGrip']>.5 else 'r'
 p=solve.get(str(f),{}).get('params',{})
 dct['actual_wrist_grip_error_m']={k:(bp(r,'hand_'+k)-(sw.matrix_world.translation+sw.matrix_world.to_quaternion()@(Quaternion((0,1,0),math.radians(p.get(k,[0,0,0])[0]))@offsets[k]+Vector((0,p.get(k,[0,0,0])[1],0))))).length for k in side}
 dct['two_hand_property']=float(r['TwoHandGrip'])
 if 1089<=f<1101:
  p1=Vector(uv(sw.matrix_world@Vector((0,-2.004,0)))[:2]);p2=Vector(uv(sw.matrix_world@Vector((0,2.004,0)))[:2])
  dct['blade_screen_angle_deg']=math.degrees(math.atan2((p2.y-p1.y)*9/16,p2.x-p1.x))
 out[f]=dct
 if f%60==0:print('AUDIT',f,flush=True)
keys=['hero_shield','hero_sword','shield_sword','titan_shield','titan_hero','titan_blade','titan_grip']
summary={'frames':len(out),'camera_mismatch':sum(x['camera']!=x['expected_camera'] for x in out.values()),
 'collision_frames':{k:sum(x[k]>0 for x in out.values()) for k in keys},'minimum_z_m':{k:min(x[k] for x in out.values()) for k in ['hero_min_z','shield_min_z','titan_min_z','sword_min_z']},
 'nine_anchor_distances_m':{f:[out[f]['anchor_sword_distance_m'],out[f]['anchor_shield_distance_m']] for f in hits if f in out},
 'max_contact_anchor_sword_distance_m':max(x['anchor_sword_distance_m'] for x in out.values() if x['contact']),
 'max_wrist_grip_error_m':max(v for x in out.values() for v in x['actual_wrist_grip_error_m'].values()),'max_sword_center_error_m':max(x['sword_center_error_m'] for x in out.values()),
 'closeup_blade_collision_frames':{k:sum(x['camera']==k and x['titan_blade']>0 for x in out.values()) for k in ['B09','B11','B14']},'link':{'rig_override':r.override_library.reference.name,'rig_data_library':r.data.library.filepath,'root_override':root.override_library.reference.name,'sword_override':sw.override_library.reference.name,'sword_constraint_target_is_override':sw.constraints[0].target==r,'linked_asset_meshes':len([o for o in body+allweapon if o.data.library]),'qa_cam_lights':[o.name for o in s.objects if o.type in ['CAMERA','LIGHT'] and o.override_library]}}
(O/('geometry-trial.json' if trial else 'geometry.json')).write_text(json.dumps({'summary':summary,'frames':out},indent=1));print(json.dumps(summary,indent=1),flush=True)
