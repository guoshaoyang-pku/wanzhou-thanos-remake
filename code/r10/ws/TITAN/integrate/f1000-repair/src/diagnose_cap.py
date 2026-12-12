import bpy,pathlib,json
from mathutils import Vector
W=pathlib.Path(__file__).resolve().parents[1]
for case in ['baseline','f1000_candidate']:
 bpy.ops.wm.open_mainfile(filepath=str(W/(case+'.blend')))
 a=bpy.data.objects['TITAN_RIG'];sc=bpy.context.scene
 b=next(b for b in a.pose.bones if b.name.startswith('spine_04_'))
 center=a.matrix_world@b.head
 for mode in (['normal'] if case=='baseline' else ['normal','no_caps','no_shells']):
  for o in bpy.data.objects:
   if o.name.startswith('TITAN.shell.'):
    o.hide_render=mode=='no_shells' or (mode=='no_caps' and o.name.endswith(('.L','.R')))
  cam=bpy.data.objects.new('QA_DIAG',bpy.data.cameras.new('QA_DIAG'));sc.collection.objects.link(cam);cam.location=center+Vector((1,-3.8,.38));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=53;sc.camera=cam
  sc.render.filepath=str(W/'renders'/f'{case}_{mode}.png');bpy.ops.render.render(write_still=True)
 print('QA',case,[(o.name,len(o.data.vertices),[(m.name,m.type) for m in o.modifiers]) for o in bpy.data.objects if o.name.startswith(('TITAN.shell.','TITAN.cuff.'))])
