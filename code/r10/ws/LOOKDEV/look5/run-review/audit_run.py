import bpy,json,math,sys,os
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene
over={o.override_library.reference.name:o for o in s.objects if o.override_library}
rig=over['TITAN_RIG']
weapon=over['TITAN_SWORD_GRIP']
names=json.loads((Path(__file__).parent/'link_names.json').read_text())
def bone(n):
    return next(b for b in rig.pose.bones if b.name==n or b.name.startswith(n+'_'))
def tree(parts):
    vs=[]; ts=[]
    for o in parts:
        obj=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=obj.data;mesh.calc_loop_triangles()
        off=len(vs)
        vs.extend(obj.matrix_world@v.co for v in mesh.vertices)
        ts.extend(tuple(i+off for i in tri.vertices) for tri in mesh.loop_triangles)
    return vs,BVHTree.FromPolygons(vs,ts,all_triangles=True)
rows=[]
for frame in range(332,405):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    sv,st=tree([over[k] for k in ('Line001_Sable_0','Line003_Sable_0')])
    _,bt=tree([over[k] for k in names['body_meshes'] if k!='Icosphere'])
    row={'frame':frame,'blade_body_hits':len(st.overlap(bt)),'blade_low':min(v.z for v in sv),'gripped':weapon.constraints[0].target==rig}
    for side in 'lr':
        upper,lower,wrist,knuckle=[bone(k+'_'+side) for k in ('upperarm','lowerarm','hand','middle_01')]
        row[side+'_elbow']=math.degrees((upper.head-lower.head).angle(wrist.head-lower.head))
        row[side+'_wrist']=math.degrees((wrist.head-lower.head).angle(knuckle.head-wrist.head))
        row[side+'_hand_y']=(wrist.head-upper.head).y
        row[side+'_foot_y']=(bone('foot_'+side).head-bone('pelvis').head).y
        row[side+'_elbow_wing_cm']=abs(lower.head.x-upper.head.x)*rig.matrix_world.to_scale().x*100
    rows.append(row)
print('RUN_AUDIT',json.dumps(rows),flush=True)
