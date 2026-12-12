import bpy,sys
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as proj
def f(v):return ','.join('%0.3f'%x for x in v)
s=bpy.context.scene
s.frame_set(int(sys.argv[-1]))
print('INSPECT camera',s.camera.name,f(s.camera.matrix_world.translation),f(s.camera.rotation_euler),s.camera.data.lens,s.camera.data.clip_end)
for o in s.objects:
    if o.type=='MESH' and not o.hide_render:
        co=sum((o.matrix_world@V(i) for i in o.bound_box),V())/8
        v=proj(s,s.camera,co)
        if not (v.z>0 and .47<v.x<.76 and .17<v.y<.63 or any(k in o.name.lower() for k in ('titan','thanos','灭霸'))):continue
        if any(k in o.name.lower() for k in ('rubble','rock','embers','mountain','spark','debris','smoke','cliff','fire','flame','particle')):continue
        print('M',o.name,'p',o.parent and o.parent.name,len(o.data.vertices),f(co),f(o.dimensions),f(v),[c.name for c in o.users_collection])
    elif o.type in ('ARMATURE','EMPTY','LIGHT') and (o.type!='EMPTY' or o.children):
        print('O',o.type,o.name,o.parent and o.parent.name,f(o.matrix_world.translation),f(o.matrix_world.to_euler()),f(o.matrix_world.to_scale()),len(o.children_recursive),o.hide_render)
print('INSPECT Done')
