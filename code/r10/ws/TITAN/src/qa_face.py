import bpy,pathlib,json,math
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parent.parent
bpy.ops.wm.open_mainfile(filepath=str(W/'TITAN_rigged.blend'))
a=bpy.data.objects['TITAN_RIG'];o=bpy.data.objects['TITAN.face']
def b(n):return next(x for x in a.pose.bones if x.name.startswith(n+'_'))
def vertices():
 bpy.context.view_layer.update()
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();v=[e.matrix_world@x.co for x in m.vertices];e.to_mesh_clear();return v
def props(j=0,bl=0,sm=0):
 a['JawOpen']=j;a['Blink']=bl;a['Smirk']=sm;a.update_tag();bpy.context.view_layer.update()
def centroid(prefix,v):
 g=next(g.index for g in o.vertex_groups if g.name.startswith(prefix+'_'))
 w=[(x.index,gg.weight) for x in o.data.vertices for gg in x.groups if gg.group==g and gg.weight>.05]
 return sum((v[i]*q for i,q in w),Vector())/sum(q for i,q in w)
def anchor():
 v=vertices();out={}
 for x,y,k in [('C_lip_upper_mid','C_lip_lower_mid','lip_anchor_gap'),('L_eye_lid_upper_mid','L_eye_lid_lower_mid','left_lid_anchor_gap'),('R_eye_lid_upper_mid','R_eye_lid_lower_mid','right_lid_anchor_gap')]:
  u,l=centroid(x,v),centroid(y,v);out[k]=float((u-l).length)
 return v,out
props();v,base=anchor()
result={'base':base}
for label,setting in [('jaw',(0.62,0,0)),('blink',(0,1,0)),('smirk',(0,0,.75))]:
 props(*setting);w,q=anchor();q['max_vertex_move_m']=max((x-y).length for x,y in zip(v,w));q['vertices_moved_gt_1mm']=sum((x-y).length>.001 for x,y in zip(v,w));result[label]=q
result['source_armature_bones']=len(a.data.bones)
result['packed_images']=[i.name for i in bpy.data.images if i.packed_file]
result['unpacked_file_images']=[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
result['helmet_hidden']=bpy.data.objects['TITAN.helmet'].hide_render
print(json.dumps(result));(W/'face.json').write_text(json.dumps(result,indent=2))
