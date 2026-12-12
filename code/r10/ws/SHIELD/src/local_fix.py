import bpy,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parents[1];s=bpy.context.scene
S=bpy.data.objects['SB_DRACAENE_PROP'];shield=bpy.data.objects['武器_mesh'];sword=bpy.data.objects['TITAN_REPLACE_blade'];other=bpy.data.objects['TITAN_REPLACE_opposite_blade']
data=json.loads((O/'geometry.json').read_text())['frames']
def bvh(o):
 dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh()
 vs=[e.matrix_world@v.co for v in m.vertices];m.calc_loop_triangles();fs=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return BVHTree.FromPolygons(vs,fs,all_triangles=True,epsilon=0),vs
def parts():
 bb,_=bvh(sword);ob,_=bvh(other)
 q={}
 for o in s.objects:
  if not o.name.startswith('TITAN_REPLACE_') or o in [sword,other] or o.name in ('TITAN_REPLACE_hilt','TITAN_REPLACE_guard'):continue
  t,_=bvh(o);k=len(t.overlap(bb))+len(t.overlap(ob))
  if k:q[o.name]=k
 return q
def k(o,f):o.keyframe_insert('location',frame=f)
def seg(o,a,b):
 a,b=Vector(a),Vector(b);o.location=(a+b)/2;o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.scale.z=(b-a).length/2+o.scale.x*.45
for f in (1267,1268,1269):
 s.frame_set(f)
 S.location.z+=-data[str(f)]['shield_lowest_vertex_z']+.004
 k(S,f)
 s.frame_set(f);bpy.context.view_layer.update()
 print('SHIELD_LIFT',f,min(v.z for v in bvh(shield)[1]),flush=True)
f=1347;s.frame_set(f);bpy.context.view_layer.update();print('BEFORE',parts(),flush=True)
# Rotate grip and blade away from the torso by translating the whole hand contact,
# while both arm segments follow. Use smallest tested shift yielding no triangle crossings.
original={o.name:(o.location.copy(),o.rotation_quaternion.copy(),o.scale.copy()) for o in s.objects if o.name.startswith('TITAN_REPLACE_') and o.parent is None}
def change(amount):
 for n,(l,r,sc) in original.items():
  o=bpy.data.objects[n];o.location=l;o.rotation_quaternion=r;o.scale=sc
 delta=Vector((0,-amount,0))
 sword.location+=delta
 for side in ['L','R']:
  hand=bpy.data.objects['TITAN_REPLACE_hand'+side];hand.location+=delta
  upper=bpy.data.objects['TITAN_REPLACE_upper'+side];lower=bpy.data.objects['TITAN_REPLACE_lower'+side];sh=bpy.data.objects['TITAN_REPLACE_shoulder'+side].location
  # Reconstruct elbow from upper segment center, then bend subtly in the direction of displaced grip.
  elbow=2*upper.location-sh+delta*.45
  seg(upper,sh,elbow);seg(lower,elbow,hand.location+(elbow-hand.location).normalized()*.08)
 for o in [sword]+[bpy.data.objects['TITAN_REPLACE_'+p+side] for side in ['L','R'] for p in ['hand','upper','lower']]:
  for prop in ['location','rotation_quaternion','scale']:o.keyframe_insert(prop,frame=f)
 s.frame_set(f);bpy.context.view_layer.update()
for off in [.035,.06,.09,.12,.16,.22]:
 change(off);q=parts();print('TRY',off,q,flush=True)
 if not q:break
assert not q,q
s.render.filepath=str(O/'frames/f');bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(O/'SHIELD-blocking.blend'))
(O/'local_fix.json').write_text(json.dumps({'shield_lift_frames':[1267,1268,1269],'proxy_sword_fix_frame':f,'sword_shift_m':off,'remaining_proxy_blade_triangle_intersections':q},indent=2))
# Rerender only the four changed integer frames, after initial rendering is done.
