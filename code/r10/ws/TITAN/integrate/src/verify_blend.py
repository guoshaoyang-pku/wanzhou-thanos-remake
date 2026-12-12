import bpy,pathlib,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
W=pathlib.Path(__file__).resolve().parents[1]
def cam_state(sc):
 c=sc.camera;d=c.data
 return [float(v) for row in c.matrix_world for v in row]+[d.lens,d.shift_x,d.shift_y,d.sensor_width,d.sensor_height,d.clip_start,d.clip_end]
def ptsmesh(ob):
 ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
 v=[ev.matrix_world@x.co for x in m.vertices];faces=[tuple(p.vertices) for p in m.polygons];ev.to_mesh_clear();return v,faces
def tree(ob):
 v,f=ptsmesh(ob);return BVHTree.FromPolygons(v,f),v
def fit(sc):
 c=sc.camera;fp=ptsmesh(bpy.data.objects['TITAN.face'])[0]
 sp=[p for k in 'LR' for p in ptsmesh(bpy.data.objects['TITAN.shell.'+k])[0]]
 f=[world_to_camera_view(sc,c,x) for x in fp];s=[world_to_camera_view(sc,c,x) for x in sp]
 return [(min(v.x for v in f)+max(v.x for v in f))/2,1-(min(v.y for v in f)+max(v.y for v in f))/2,max(v.x for v in s)-min(v.x for v in s)]
results={}
for shot,N in [('A1',106),('A4',103)]:
 bpy.ops.wm.open_mainfile(filepath=str(W/'input'/f'{shot}_r10v3.blend'));sc=bpy.context.scene
 before=[]
 for f in range(1,N+1):sc.frame_set(f);before.append(cam_state(sc))
 bpy.ops.wm.open_mainfile(filepath=str(W/f'{shot}_titan.blend'));sc=bpy.context.scene
 a=bpy.data.objects['TITAN_RIG'];sword=bpy.data.objects['TITAN_SWORD_GRIP'];root=bpy.data.objects['TITAN_ROOT']
 assert (sc.frame_start,sc.frame_end)==(1,N) and sc.render.fps==30
 assert (sc.render.resolution_x,sc.render.resolution_y,sc.eevee.taa_render_samples)==(960,540,12)
 assert not [o.name for o in sc.objects if o.name.startswith(('titan/','hero/')) or 'gauntlet' in o.name.lower() or 'gems' in o.name.lower()]
 assert bpy.data.objects['TITAN.helmet'].hide_render and sword.constraints[0].target==a
 assert len([o for o in sc.objects if o.type=='CAMERA'])==1
 frames=[];jaw=[]
 body=bpy.data.objects['TITAN.body']
 handids=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if ('_r_' in body.vertex_groups[g.group].name) and body.vertex_groups[g.group].name.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_')))>.60]
 palmids=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if ('_r_' in body.vertex_groups[g.group].name) and (body.vertex_groups[g.group].name.startswith('hand_') or 'metacarpal_' in body.vertex_groups[g.group].name))>.60]
 # preserve face render and all native scene lighting. All frames: camera, jaw, hand distance, shaft direction; sample exact collisions.
 for f in range(1,N+1):
  sc.frame_set(f);bpy.context.view_layer.update()
  diff=max(abs(x-y) for x,y in zip(cam_state(sc),before[f-1]));jaw.append(float(a['JawOpen']))
  fr={'f':f,'camera_diff':diff,'jaw':float(a['JawOpen']),'blink':float(a['Blink']),'smirk':float(a['Smirk']),'axis':list((sword.matrix_world.to_3x3()@Vector((0,1,0))).normalized()),'root_scale':root.scale.x}
  if f in (1,10,20,31,49,50,71,80,N) or f%12==1:
   h=fit(sc);fr['head_u_v_shoulder']=h
   grip=next(o for o in sword.children_recursive if o.name.startswith('Cylinder001'))
   gt,gv=tree(grip);bv,_=ptsmesh(body)
   fr['palm_min_m']=min(gt.find_nearest(bv[i])[3] for i in palmids)
   fr['hand_min_m']=min(gt.find_nearest(bv[i])[3] for i in handids)
   ft,fv=tree(bpy.data.objects['TITAN.face']);st,sv=tree(bpy.data.objects['TITAN.shell.R'])
   blades=[o for o in sword.children_recursive if o.name.startswith(('Line001','Line003','Box004','Box036'))]
   ov=0;sd=1e9;fd=1e9
   for ob in blades:
    bt,bp=tree(ob);ov+=len(bt.overlap(ft));sd=min(sd,min(st.find_nearest(v)[3] for v in bp));fd=min(fd,min(ft.find_nearest(v)[3] for v in bp))
   fr.update({'blade_face_triangle_pairs':ov,'blade_to_shoulder_vertex_min_m':sd,'blade_to_face_vertex_min_m':fd})
  frames.append(fr)
 assert max(x['camera_diff'] for x in frames)<1e-6
 print('CHECK',shot,'frames',N,'camera maxdiff',max(x['camera_diff'] for x in frames),'jaw range',min(jaw),max(jaw),'sample palm max',max(x.get('palm_min_m',0) for x in frames),'face collisions',sum(x.get('blade_face_triangle_pairs',0) for x in frames),flush=True)
 for x in frames:
  if x['f'] in (1,20,50,71,N):print('SAMPLE',shot,x,flush=True)
 results[shot]={'frame_count':N,'frames':frames,'camera_maxdiff':max(x['camera_diff'] for x in frames),'palm_sample_max_m':max(x.get('palm_min_m',0) for x in frames),'face_overlap_pairs_samples':sum(x.get('blade_face_triangle_pairs',0) for x in frames),'jaw_range':[min(jaw),max(jaw)]}
(W/'qa/reopen_integrate.json').write_text(json.dumps(results,indent=2))
