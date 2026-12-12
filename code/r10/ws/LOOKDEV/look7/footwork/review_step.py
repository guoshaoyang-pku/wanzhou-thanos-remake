"""Create paired camera samples with lower-body projections for the contact audit."""
from pathlib import Path
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

d=Path(__file__).resolve().parent
sys.path[:0]=[str(d),'/data/r10render/look3/look6-4k60/config']
from scale_compositor import match_framing
from wanzhou_sun import apply as set_light
from wanzhou_brace_step import apply as set_feet
scene=bpy.context.scene
mode=sys.argv[-1]
set_light(scene)
if mode=='after': set_feet(scene, d/'footwork_keys.json')
width=1440
match_framing(scene,width)
scene.render.resolution_x=width;scene.render.resolution_y=810;scene.render.resolution_percentage=100
scene.eevee.shadow_pool_size='1024';scene.eevee.taa_render_samples=32;scene.eevee.shadow_ray_count=max(4,scene.eevee.shadow_ray_count)
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_depth='8'
rig=scene.objects['TITAN_RIG'];body=scene.objects['TITAN.body']
indices={}
for side in 'lr':
    bones={g.index for g in body.vertex_groups if g.name.startswith(('foot_'+side+'_','ball_'+side+'_'))}
    indices[side]=[v.index for v in body.data.vertices if sum(g.weight for g in v.groups if g.group in bones)>.55]
folder=d/mode;folder.mkdir(exist_ok=True)
metrics=[]
for tick in range(2812,2868):
    scene.frame_set(tick//2,subframe=(tick%2)*.5)
    e=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    sides={}
    for side in 'lr':
        points=[e.matrix_world@e.data.vertices[i].co for i in indices[side]]
        ankle=next(b for b in rig.pose.bones if b.name.startswith('foot_'+side+'_'))
        ankle_pos=rig.matrix_world@ankle.head
        sides[side]={'min':min(v.z for v in points),'ankle':list(ankle_pos),
                     'center':list(sum(points,Vector())/len(points))}
    p=world_to_camera_view(scene,scene.camera,sum((Vector(v['ankle']) for v in sides.values()),Vector())/2)
    hand=next(b for b in rig.pose.bones if b.name.startswith('hand_r_'))
    sides.update(frame=tick/2.,screen=[float(p.x),float(1-p.y)],hand=list(rig.matrix_world@hand.head),camera=scene.camera.name)
    metrics.append(sides)
    if tick in [2820,2829,2836,2846,2858,2864]:
        scene.render.filepath=str(folder/f'{tick}.png')
        bpy.ops.render.render(write_still=True)
(folder/'tracked.json').write_text(json.dumps(metrics,indent=1))
print('BOOT_REVIEW',mode,len(metrics))
