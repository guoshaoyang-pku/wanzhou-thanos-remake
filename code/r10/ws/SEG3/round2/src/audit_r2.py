"""Round-2 copy of round-1 src/audit.py (reads ../build_receipt.json, writes round2/geometry.json); adds body-vs-shield pairs."""
"""Independent saved-scene verification of absolute frames, evaluated mesh pairs and grips.
No write to input .blend. Grasp/shaft intersections reported separately from blade/body."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
SEG=O.parent;D=json.loads((SEG/'build_receipt.json').read_text());old=D['frames'];cuts=D['cuts']
tr=bpy.data.objects['TITAN_RIG'];T=bpy.data.objects['TITAN_ROOT'];sw=bpy.data.objects['TITAN_SWORD_GRIP']
Tbody=[o for o in T.children_recursive if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render]
Tweapon=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render]
Tblade=[o for o in Tweapon if 'Sable' in o.name or 'Cobertor' in o.name]
dr=bpy.data.objects['德蕾琪娜_arm'];dm=bpy.data.objects['德蕾琪娜_mesh'];ds=bpy.data.objects['武器_mesh']
L,lr,lm,LP,lpm=[bpy.data.objects[n] for n in D['roles']['L']]
E,er,em,EP,epm=[bpy.data.objects[n] for n in D['roles']['E']]
magic=bpy.data.objects['SEG3 giant star spear']
def up():bpy.context.view_layer.update()
def tree(objs,mat=None,select=None):
 if not isinstance(objs,(tuple,list)):objs=[objs]
 vs=[];ts=[];dg=bpy.context.evaluated_depsgraph_get()
 for o in objs:
  e=o.evaluated_get(dg);m=e.data;m.calc_loop_triangles();off=len(vs)
  vs.extend(e.matrix_world@p.co for p in m.vertices)
  ts.extend(tuple(off+i for i in t.vertices) for t in m.loop_triangles if (mat is None or m.polygons[t.polygon_index].material_index==mat) and (select is None or select(o,m,t)))
 return BVHTree.FromPolygons(vs,ts,all_triangles=True),vs,ts
def num(a,b):return len(a.overlap(b))
def wp(r,p):return r.matrix_world@p.head
def hb(r,n):return r.pose.bones[n]
def tb(n):return next(p for p in tr.pose.bones if p.name==n or p.name.startswith(n+'_'))
def uv(p):
 v=world_to_camera_view(s,s.camera,p);return [v.x,1-v.y,v.z]
def arms(r,names):
 out={}
 for side in names:
  if r==tr:a,b,c=[wp(r,tb(n+'_'+side)) for n in ['upperarm','lowerarm','hand']]
  else:a,b,c=[wp(r,hb(r,side+n)) for n in ['腕','ひじ','手首']]
  out[side]={'bend_deg':math.degrees((b-a).angle(c-b)),'upper_z':abs((b-a).normalized().z)}
 return out
def wrists(role,r):
 ans={}
 for side in ['左','右']:
  pb=hb(r,side+'手首');c=next(x for x in pb.constraints if x.name.startswith('SEG3 native wrist'))
  if c.influence>.5:ans[side]=(wp(r,pb)-c.target.matrix_world.translation).length
 return ans
# Hero solid blade selection, excluding intentional hand/grip interval.
# Lindverne native axis -X, handle x around 0..+.16; all blade triangles outside x<-0.20.
# Eldreda solid prop mat0, blade group Ctr_Wp_Blade_01 and native Z<0.98.
def Lblade(o,m,t):return all(m.vertices[i].co.x<-.20 for i in t.vertices)
def Eblade(o,m,t):return m.polygons[t.polygon_index].material_index==0 and all(m.vertices[i].co.z<.98 for i in t.vertices)
F={};s.frame_set(1383);up()
seam={'root':list(T.location),'root_q':list(T.rotation_quaternion),'sword_center':list(sw.matrix_world.translation),'sword_q':list(sw.matrix_world.to_quaternion()),'hero_root':list(bpy.data.objects['SB_DRACAENE'].location),'shield_root':list(bpy.data.objects['SB_DRACAENE_PROP'].location)}
frames=list(range(1384,1883))
if '--samples' in sys.argv:frames=[1384,1393,1407,1428,1437,1451,1464,1478,1482,1536,1558,1574,1586,1610,1647,1698,1752,1851,1878]
for f in frames:
 s.frame_set(f);up()
 H={};B={};VV={}
 for name,objs,mat,fn in [('T',Tbody,None,None),('D',[dm],None,None),('L',[lm],None,None),('E',[em],None,None),('Tw',Tweapon,None,None),('Tb',Tblade,None,None),('Dw',[ds],None,None),('Lw',[lpm],None,None),('Lb',[lpm],None,Lblade),('Ew',[epm],0,None),('Eb',[epm],None,Eblade)]:
  t,v,tri=tree(objs,mat,fn);H[name]=t;VV[name]=v
 # Cross actor bodies and cross weapon/body; native grip region intentionally touches own hand, not classified as blade.
 pair={}
 for a,b in [('T','Tb'),('L','Lb'),('E','Eb'),('T','Tw'),('L','Lw'),('E','Ew'),('T','L'),('T','E'),('L','E'),('T','D'),('L','D'),('E','D'),('Tw','L'),('Tw','E'),('Tw','D'),('Lw','T'),('Lw','D'),('Lw','E'),('Ew','T'),('Ew','L'),('Ew','D'),('Tw','Dw'),('Lw','Dw'),('Ew','Dw'),('Tw','Lw'),('Tw','Ew'),('Lw','Ew'),('D','Dw'),('L','Dw'),('T','Dw'),('E','Dw')]:pair[a+'_'+b]=num(H[a],H[b])
 tip=LP.matrix_world@V(D['L_tip_local']);point=H['Tb'].find_nearest(tip)
 # Gap actual native tip and evaluated Titan blade. Intended contacts listed in build receipt.
 gap=float(point[3]) if point[3] is not None else None
 C={'camera':s.camera.name,'expected_camera':'SEG3 C%d'%next(i for i in range(6) if cuts[i]<=f<cuts[i+1]),'pairs':pair,'min_z':{k:min(v.z for v in VV[k]) for k in ['T','D','L','E','Tw','Dw','Lw','Ew']},'arm_angles':{'T':arms(tr,'rl'),'L':arms(lr,['左','右']),'E':arms(er,['左','右']),'D':arms(dr,['左','右'])},'wrist_socket_m':{'L':wrists('L',lr),'E':wrists('E',er)},'root':{'T':list(T.location),'L':list(L.location),'E':list(E.location)},'heads_uv':{'T':uv(wp(tr,tb('head'))),'L':uv(wp(lr,lr.pose.bones['頭'])),'E':uv(wp(er,er.pose.bones['頭']))},'contact_gap_m':gap if f in D['contacts'] else None,'contact_tip_world':list(tip) if f in D['contacts'] else None,'foot_IK':{n:{side:list(wp(r,r.pose.bones[side+'足ＩＫ'])) for side in ['左','右']} for n,r in [('L',lr),('E',er)]},'T_sword_center':list(sw.matrix_world.translation),'T_sword_q':list(sw.matrix_world.to_quaternion()),'twohand':float(tr['TwoHandGrip'])}
 F[f]=C
 if f%60==0 or f in D['contacts']:print('AUDIT',f,'contact',C['contact_gap_m'],flush=True)
counts={k:sum(v['pairs'][k]>0 for v in F.values()) for k in next(iter(F.values()))['pairs']}
summary={'frames':len(F),'camera_mismatch':sum(x['camera']!=x['expected_camera'] for x in F.values()),'collision_frames':counts,'per_shot_titan_blade':{f'C{i}':sum(x['pairs']['T_Tb']>0 for f,x in F.items() if a<=f<b) for i,(a,b) in enumerate(zip(cuts,cuts[1:]))},'contact_distances_m':{f:F[f]['contact_gap_m'] for f in D['contacts'] if f in F},'minimum_z_m':{k:min(x['min_z'][k] for x in F.values()) for k in next(iter(F.values()))['min_z']},'max_wrist_socket_m':max((v for x in F.values() for role in x['wrist_socket_m'].values() for v in role.values()),default=0),'min_arm_bend_deg':{k:min(v['bend_deg'] for x in F.values() for v in x['arm_angles'][k].values()) for k in ['T','D','L','E']},'seam_readback':seam,'seam_expected':D['seam'],'linked_asset_meshes':len([o for o in Tbody+Tweapon if o.data.library]),'rig_link':tr.data.library.filepath,'sword_child_of':sw.constraints[0].target==tr,'qa_cameras_lights':[o.name for o in s.objects if o.override_library and o.type in ['LIGHT','CAMERA']]}
(O/('geometry-samples.json' if '--samples' in sys.argv else 'geometry.json')).write_text(json.dumps({'summary':summary,'frames':F},indent=1));print(json.dumps(summary,indent=1),flush=True)
