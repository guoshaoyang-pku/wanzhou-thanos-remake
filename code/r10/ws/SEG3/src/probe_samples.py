import bpy,math,json
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene;r=bpy.data.objects['TITAN_RIG'];T=bpy.data.objects['TITAN_ROOT']
D=json.load(open('sample_build_receipt.json'));L,lr,lm,LP,lpm=[bpy.data.objects[n] for n in D['roles']['L']];E,er,em,EP,epm=[bpy.data.objects[n] for n in D['roles']['E']]
magic=bpy.data.objects['SEG3 giant star spear'];sm=bpy.data.objects['武器_mesh'];tf=bpy.data.objects['TITAN.face']
def uv(p):
 q=world_to_camera_view(s,s.camera,p);return [round(q.x,3),round(1-q.y,3),round(q.z,3)]
def vv(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());return [e.matrix_world@v.co for v in e.data.vertices]
def info(o):
 p=vv(o);b=[(min(x[i] for x in p),max(x[i] for x in p)) for i in range(3)]
 q=[uv(x) for x in p if uv(x)[2]>.025];box=[(min(v[i] for v in q),max(v[i] for v in q)) for i in range(2)] if q else []
 return {'box':b,'uv':box,'center':list(sum(p,V())/len(p)),'hide':o.hide_render}
for f in [1384,1428,1437,1464,1536,1698,1878]:
 s.frame_set(f);bpy.context.view_layer.update()
 print('FRAME',f,'cam',s.camera.name,'loc',list(s.camera.location),'lens',s.camera.data.lens)
 if f==1384:
  print('shield',info(sm),'D',info(bpy.data.objects['德蕾琪娜_mesh']))
 if f==1428:
  print('L',list(L.location),'q',list(L.rotation_quaternion),'head',list(lr.matrix_world@lr.pose.bones['頭'].head),'uv',uv(lr.matrix_world@lr.pose.bones['頭'].head))
 if f==1536:print('E',list(E.location),'q',list(E.rotation_quaternion),'head',list(er.matrix_world@er.pose.bones['頭'].head),'uv',uv(er.matrix_world@er.pose.bones['頭'].head))
 if f==1698:print('magic',info(magic),'matrix',str(magic.matrix_world),'point',list(magic.matrix_world@V((0,0,-.18))))
 if f==1878:
  print('FACE',info(tf))
  for b in r.pose.bones:
   if any(x in b.name.lower() for x in ['head','eye','jaw','neck']):
    print('BONE',b.name,list(r.matrix_world@b.head),uv(r.matrix_world@b.head))
