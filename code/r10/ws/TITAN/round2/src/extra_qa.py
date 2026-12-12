import bpy,math,json,pathlib
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parents[1]
results={}
def points(o):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 pts=[ev.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear();return pts
def hand_qa(a,side):
 ob=bpy.data.objects['TITAN.body' if side=='r' else 'TITAN.left_bare_forearm']
 names={g.index:g.name for g in ob.vertex_groups}
 groups=('hand','thumb','index','middle','ring','pinky')
 picked=[]
 for v in ob.data.vertices:
  if sum(g.weight for g in v.groups if any(names[g.group].startswith(k+'_') for k in groups) and ('_'+side+'_') in names[g.group])>.60:picked.append(v.index)
 p=points(ob)
 coords=[p[i] for i in picked]
 fingers={}
 for k in groups[1:]:
  fingers[k]=sum(1 for v in ob.data.vertices if sum(g.weight for g in v.groups if names[g.group].startswith(k+'_') and ('_'+side+'_') in names[g.group])>.60)
 assert len(picked)>100 and all(n>0 for n in fingers.values())
 own=sum(g.weight for v in ob.data.vertices for g in v.groups if ('_'+side+'_') in names[g.group])
 other=sum(g.weight for v in ob.data.vertices if v.index in set(picked) for g in v.groups if ('_'+('l' if side=='r' else 'r')+'_') in names[g.group])
 skin=[m.name for m in ob.data.materials if m and 'violet skin' in m.name]
 assert skin and any(m.type=='ARMATURE' and m.object==a for m in ob.modifiers)
 out={'mesh':ob.name,'mesh_vertices':len(ob.data.vertices),'weighted_hand_vertices':len(picked),'finger_vertices':fingers,'opposite_side_weight_on_hand_vertices':other,'material':skin,'armature':a.name}
 if side=='l':
  out['unweighted_vertices']=sum(sum(g.weight for g in v.groups)<.001 for v in ob.data.vertices)
  out['right_weight_whole_mesh']=sum(g.weight for v in ob.data.vertices for g in v.groups if '_r_' in names[g.group])
  assert out['unweighted_vertices']==0 and out['right_weight_whole_mesh']<1e-5
 lo=Vector([min(p[i] for p in coords) for i in range(3)]);hi=Vector([max(p[i] for p in coords) for i in range(3)])
 return out,(lo+hi)/2
def render_cam(sc,name,target,offset,lens=65):
 cam=bpy.data.objects.new('QA_'+name,bpy.data.cameras.new('QA_'+name));sc.collection.objects.link(cam)
 cam.location=target+offset;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens;sc.camera=cam
 sc.render.filepath=str(W/'renders'/f'{name}.png');bpy.ops.render.render(write_still=True)
for label in ('T','f0','f60','blink','f248','f1000','main'):
 path=W/('TITAN_rigged.blend' if label=='main' else f'pose_{label}.blend')
 bpy.ops.wm.open_mainfile(filepath=str(path))
 a=bpy.data.objects['TITAN_RIG'];root=bpy.data.objects['TITAN_ROOT'];s=bpy.data.objects['TITAN_SWORD_GRIP'];sc=bpy.context.scene
 bpy.context.view_layer.update()
 def b(n):return next(x for x in a.pose.bones if x.name.startswith(n+'_'))
 def pos(n):return a.matrix_world@b(n).head
 shoulder=[p for k in ('L','R') for p in points(bpy.data.objects['TITAN.shell.'+k])]
 leg={side:{'hip':list(pos('thigh_'+side)),'knee':list(pos('calf_'+side)),'ankle':list(pos('foot_'+side))} for side in 'lr'}
 for side in leg:
  x=leg[side];v=Vector(x['hip'])-Vector(x['knee']);w=Vector(x['ankle'])-Vector(x['knee'])
  x['knee_flex_deg']=180-math.degrees(v.angle(w))
 allv=[v for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('TITAN.') and not o.hide_render for v in points(o)]
 forbidden_obj=[o.name for o in bpy.data.objects if 'gauntlet' in o.name.lower() or 'gems' in o.name.lower()]
 forbidden_mesh=[m.name for m in bpy.data.meshes if 'gauntlet' in m.name.lower() or 'gems' in m.name.lower()]
 forbidden_mat=[m.name for m in bpy.data.materials if m.name.startswith('Material.003')]
 forbidden_tex=[i.name for i in bpy.data.images if i.name.startswith('Material.003_')]
 assert not forbidden_obj and not forbidden_mesh and not forbidden_mat and not forbidden_tex,(label,forbidden_obj,forbidden_mesh,forbidden_mat,forbidden_tex)
 hands={};centers={}
 for side in 'rl':hands[side],centers[side]=hand_qa(a,side)
 results[label]={'bones':len(a.data.bones),'root_z':root.location.z,'min_visible_asset_z':min(v.z for v in allv),'knee':leg,'sword_axis':list((s.matrix_world.to_3x3()@Vector((0,1,0))).normalized()),'shoulder_visible_world_width':max(v.x for v in shoulder)-min(v.x for v in shoulder),'helmet_hidden':bpy.data.objects['TITAN.helmet'].hide_render,'gauntlet_objects':forbidden_obj,'gauntlet_meshes':forbidden_mesh,'gauntlet_materials':forbidden_mat,'gauntlet_textures':forbidden_tex,'hands':hands,'packed_images':sum(bool(i.packed_file) for i in bpy.data.images),'unpacked_file_images':[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]}
 print('REOPEN_OK',label,'gauntlet=0','hands',hands,flush=True)
 if label in ('T','f0'):
  # A clean hand pose pair and actual opening pose pair, with no reference texture.
  for side in 'rl':
   sign=-1 if side=='r' else 1
   render_cam(sc,f'{label}_bare_hand_{side.upper()}',centers[side],Vector((sign*.34,-1.5,.26)),64)
 if label=='f1000':
  target=s.matrix_world.translation
  for name,off in [('both_grip_front',Vector((0,-1.55,.45))),('both_grip_reverse',Vector((.3,1.6,.35)))]:
   render_cam(sc,'f1000_'+name,target,off,62)
(W/'qa'/'reopen.json').write_text(json.dumps(results,indent=2))
print('ALL_7_BLEND_FILES_NO_GAUNTLET',flush=True)
