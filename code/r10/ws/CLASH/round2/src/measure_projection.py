import bpy,math,json
from pathlib import Path
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
W=Path.cwd();s=bpy.context.scene;O=bpy.data.objects
T=json.loads((W/'reference/targets6.json').read_text());G=json.loads((W/'witness/geometry.json').read_text())
root=O['SB_ELDREDA'];hero=O['艾尔妲_mesh'];weapon=O['武器_mesh'];prop=O['SB_ELDREDA_PROP'];ally=O['德蕾琪娜_mesh']
boss=[o for o in O if o.name.startswith('PLACEHOLDER ') and o.type=='MESH' and 'sword' not in o.name and 'handle' not in o.name]
def uv(p):
 q=world_to_camera_view(s,s.camera,p);return [q.x,1-q.y,q.z]
def verts(o,step):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in list(e.data.vertices)[::step]]
def bbox(points):
 a=[uv(p) for p in points];a=[p for p in a if p[2]>.05]
 if not a:return None
 # Same robust quantile as fit; actual Blender projection, not the fit arithmetic.
 def q(vals,p):
  a=sorted(vals);v=p*(len(a)-1);i=int(v);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(v-i)
 lo=[q([p[k] for p in a],.005) for k in (0,1)];hi=[q([p[k] for p in a],.995) for k in (0,1)]
 v0=[max(0,min(1,x)) for x in lo];v1=[max(0,min(1,x)) for x in hi]
 return {'bbox':v0+v1,'h':max(0,v1[1]-v0[1]),'u':(v1[0]+v0[0])/2,'v':(v1[1]+v0[1])/2,'raw_bbox':lo+hi}
rows=[]
for r in T:
 f=r['f'];s.frame_set(f);bpy.context.view_layer.update()
 cam=s.camera;forward=cam.matrix_world.to_quaternion()@V((0,0,-1));toward=(cam.location-root.location).normalized()
 p=verts(hero,23);q=verts(weapon,1);tip=q[G['tip_index']];tail=q[2267];u=uv(tip);v=uv(tail)
 angle=math.degrees(math.atan2((v[1]-u[1])*540,(u[0]-v[0])*960))
 row={'f':f,'camera':cam.name,'hero':bbox(p),'boss':bbox([p for ob in boss for p in verts(ob,12)]),'ally':None if ally.hide_render else bbox(verts(ally,23)),
 'blade_angle_deg':angle,'tip_uv':u,'tail_uv':v,'blade_world_axis':list((prop.matrix_world.to_3x3()@V((0,0,-1))).normalized()),'camera_pos':list(cam.location),'camera_height':cam.location.z,'camera_forward':list(forward),'facing_camera_dot':(root.matrix_world.to_quaternion()@V((0,-1,0))).dot(toward),'lens_mm':cam.data.lens,
 'left_grip_influence':G['rows'][f-487]['left_grip_influence'],'hero_height_world_m':max(x.z for x in p)-min(x.z for x in p)}
 bp=[p for ob in boss for p in verts(ob,12)];row['boss_height_world_m']=max(x.z for x in bp)-min(x.z for x in bp)
 rows.append(row)
for i,r in enumerate(rows):
 if i and r['camera']==rows[i-1]['camera']:
  delta=V(r['camera_pos'])-V(rows[i-1]['camera_pos']);r['camera_motion_world']=list(delta);r['camera_forward_motion_m']=delta.dot(V(r['camera_forward']))
 else:r['camera_motion_world']=None;r['camera_forward_motion_m']=None
(W/'witness/projected_readback6.json').write_text(json.dumps(rows,indent=2))
for r in rows:
 if r['f'] in [487,505,541,559,563,577,587,588,595,607,625,665,685,729]:print('PROJECT',r['f'],r['hero'],r['boss'],r['blade_angle_deg'],r['camera_height'],r['facing_camera_dot'])

