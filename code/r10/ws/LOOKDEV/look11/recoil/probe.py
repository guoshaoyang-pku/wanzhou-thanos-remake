"""Find the visible strike and the projected room around Titan in the frozen SEG4 camera."""
import bpy,json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

scene=bpy.context.scene;rig=scene.objects['TITAN_RIG'];root=scene.objects['TITAN_ROOT']
out=Path(sys.argv[-1])
if '--new' in sys.argv:
 sys.path.insert(0,str(Path(__file__).parent))
 import recoil
 recoil.apply(scene)
def bone(n):return next(p for p in rig.pose.bones if p.name==n or p.name.startswith(n+'_'))
def pt(n):return rig.matrix_world@bone(n).head
sword=scene.objects['武器_mesh.002']
def mesh(obj):
 obj=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());v=np.empty(len(obj.data.vertices)*3,dtype=np.float32);obj.data.vertices.foreach_get('co',v)
 w=np.asarray(obj.matrix_world);return v.reshape(-1,3)@w[:3,:3].T+w[:3,3]
def xyz(x):return [round(float(v),4) for v in x]
rows=[]
names=['pelvis','spine_02','spine_04','spine_05','neck_01','head','clavicle_l','clavicle_r','upperarm_r','hand_r','foot_l','foot_r','CTRL_Foot_IK.L','CTRL_Foot_IK.R','CTRL_Knee_Pole.L','CTRL_Knee_Pole.R']
for tick in range(4318,4463):
 scene.frame_set(tick//2,subframe=(tick%2)/2);d={}
 for name in names:
  wp=pt(name);d[name]=[xyz(wp),xyz(world_to_camera_view(scene,scene.camera,wp))]
 m=mesh(sword)
 compact=m[::max(1,len(m)//700)]
 dist={}
 for name in ('pelvis','spine_04','spine_05','head','clavicle_l','clavicle_r','upperarm_r','hand_r'):
  b=np.array(pt(name));delta=np.linalg.norm(compact-b,axis=1);j=delta.argmin();dist[name]=[float(delta[j]),xyz(compact[j])]
 rows.append(dict(t=tick,body=d,blade=dist,cam=[scene.camera.name,scene.camera.data.lens,scene.camera.data.shift_x,scene.camera.data.shift_y],
                  root=xyz(root.location),weapon=[float(np.min(m[:,2])),float(np.max(m[:,2]))]))
out.write_text(json.dumps(rows))
print('PROBE_OK',len(rows),[(x.name,len(x.data.vertices)) for x in root.children_recursive if x.type=='MESH' and x.name.startswith('TITAN.')],flush=True)
