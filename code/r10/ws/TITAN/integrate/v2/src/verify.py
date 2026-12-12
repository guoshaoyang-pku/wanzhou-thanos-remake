import bpy,pathlib,math,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=pathlib.Path(__file__).resolve().parents[1]
def flat(m):return [float(v) for r in m for v in r]
def md(x,y):return max(abs(a-b) for a,b in zip(x,y))
def snapshot(s):
 a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];c=s.camera
 return {'cam':flat(c.matrix_world)+[c.data.lens,c.data.shift_x,c.data.shift_y,c.data.sensor_width,c.data.sensor_height,c.data.clip_start,c.data.clip_end],
 'pose':{b.name:flat(b.matrix_basis) for b in a.pose.bones},'root':flat(root.matrix_world),
 'face':[float(a[n]) for n in ('JawOpen','Smirk','Blink','FaceBrow','TwoHandGrip')],
 'lights':{o.name:flat(o.matrix_world)+[float(o.data.energy),*o.data.color] for o in s.objects if o.type=='LIGHT'}}
def meshpts(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@p.co for p in m.vertices];f=[tuple(p.vertices) for p in m.polygons];e.to_mesh_clear();return v,f
def tree(o):
 v,f=meshpts(o);return BVHTree.FromPolygons(v,f),v
def uv(s,c,p):
 v=world_to_camera_view(s,c,p);return [float(v.x),float(1-v.y)]
res={}
for shot,N in [('A1',106),('A4',103)]:
 bpy.ops.wm.open_mainfile(filepath=str(W.parent/f'{shot}_titan.blend'));sc=bpy.context.scene
 old=[]
 for f in range(1,N+1):
  sc.frame_set(f);bpy.context.view_layer.update();old.append(snapshot(sc))
 bpy.ops.wm.open_mainfile(filepath=str(W/f'{shot}_titan.blend'));sc=bpy.context.scene;c=sc.camera
 a=bpy.data.objects['TITAN_RIG'];sword=bpy.data.objects['TITAN_SWORD_GRIP'];body=bpy.data.objects['TITAN.body']
 assert (sc.frame_start,sc.frame_end,sc.render.resolution_x,sc.render.resolution_y,sc.render.fps,sc.eevee.taa_render_samples)==(1,N,960,540,30,12)
 assert sword.constraints[0].target==a and not any('gauntlet' in o.name.lower() or 'gems' in o.name.lower() or o.name.startswith(('titan/','hero/')) for o in sc.objects)
 assert bpy.data.objects['TITAN.helmet'].hide_render
 names={g.index:g.name for g in body.vertex_groups}
 ids=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if '_r_' in names[g.group] and (names[g.group].startswith('hand_') or 'metacarpal_' in names[g.group]))>.60]
 handle=next(o for o in sword.children_recursive if o.name.startswith('Cylinder001'))
 allowed={p.name for p in a.pose.bones if p.name.startswith(('upperarm_r_','lowerarm_r_','hand_r_'))}|{'CTRL_Armor.R'}
 fr=[]
 for f in range(1,N+1):
  sc.frame_set(f);bpy.context.view_layer.update();ss=snapshot(sc);prev=old[f-1]
  cd=md(ss['cam'],prev['cam']);fd=md(ss['face'],prev['face']);ld=max(md(ss['lights'][k],prev['lights'][k]) for k in ss['lights'])
  pd=max(md(x,prev['pose'][n]) for n,x in ss['pose'].items() if shot=='A1' or f<=35 or n not in allowed)
  rd=md(ss['root'],prev['root']) if shot=='A1' or f<=35 else 0
  g=sword.matrix_world.translation;t=sword.matrix_world@Vector((0,2.004,0));gu=uv(sc,c,g);tu=uv(sc,c,t)
  angle=math.degrees(math.atan2((gu[1]-tu[1])*540,(tu[0]-gu[0])*960))
  q={'scene_frame':f,'4k_frame':f-1+(229 if shot=='A4' else 0),'camera_diff':cd,'face_diff':fd,'light_diff':ld,'unchanged_pose_diff':pd,'unchanged_root_diff':rd,'grip_uv':gu,'tip_uv':tu,'tip_angle':angle}
  if shot=='A4' and f>=35 or f in (1,20,50,N):
   cap,sp=tree(bpy.data.objects['TITAN.shell.R']);face,fp=tree(bpy.data.objects['TITAN.face']);ov=0;fv=0;gap=1e9
   for ob in sword.children_recursive:
    if ob.name.startswith(('Line001','Line003','Box004','Box036')):
     bt,bp=tree(ob);ov+=len(bt.overlap(cap));fv+=len(bt.overlap(face));gap=min(gap,min(cap.find_nearest(v)[3] for v in bp))
   gt,_=tree(handle);bv,_=meshpts(body)
   q.update({'blade_face_pairs':fv,'blade_cap_pairs':ov,'blade_cap_min_m':gap,'palm_min_m':min(gt.find_nearest(bv[i])[3] for i in ids)})
   cap2,sp2=tree(bpy.data.objects['TITAN.shell.L']);h=[uv(sc,c,p) for p in fp];s=[uv(sc,c,p) for p in sp+sp2]
   q['head_bbox']=[min(v[0] for v in h),min(v[1] for v in h),max(v[0] for v in h),max(v[1] for v in h)]
   q['shoulder_width']=max(v[0] for v in s)-min(v[0] for v in s)
  fr.append(q)
 assert max(x['camera_diff'] for x in fr)<1e-7 and max(x['light_diff'] for x in fr)<1e-7 and max(x['face_diff'] for x in fr)<1e-7
 assert max(x['unchanged_pose_diff'] for x in fr)<1e-5 and max(x['unchanged_root_diff'] for x in fr)<1e-5
 pp=np.array([x['grip_uv'] for x in fr])*np.array([960,540]);v=np.linalg.norm(np.diff(pp,axis=0),axis=1)
 r={'frames':fr,'max_grip_step_px':float(max(v)),'p95_grip_step_px':float(np.quantile(v,.95)),'largest_grip_steps':[(int(i+2),round(float(v[i]),2)) for i in np.argsort(v)[-5:][::-1]]}
 res[shot]=r
 print('REOPEN',shot,'max_camera/light/face/pose/root',*[max(x[k] for x in fr) for k in ('camera_diff','light_diff','face_diff','unchanged_pose_diff','unchanged_root_diff')],'grip steps',r['largest_grip_steps'],'p95',r['p95_grip_step_px'],flush=True)
 if shot=='A4':
  z=fr[34:];print('A4_LIFT','angle',min(x['tip_angle'] for x in z),max(x['tip_angle'] for x in z),'face/cap',sum(x['blade_face_pairs'] for x in z),sum(x['blade_cap_pairs'] for x in z),'max_palm',max(x['palm_min_m'] for x in z),'f278',fr[49],'f331',fr[102],flush=True)
(W/'qa/reopen.json').write_text(json.dumps(res,indent=2))
