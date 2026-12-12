import bpy,sys
from pathlib import Path
s=bpy.context.scene;w=Path(sys.argv[sys.argv.index('--')+1]);s.frame_set(994)
env=[o for o in s.objects if o.name.startswith('ENV14 ')]
before={o:o.hide_render for o in env}
for label,sel in [('no_dome',('ENV14 storm dome',)),('no_volumes',('ENV14 far aerial dust','ENV14 ground dust belt','ENV14 smoke','ENV14 soft fire')),('no_ridges',('ENV14 low ruined ridge','ENV14 middle dust ridge','ENV14 distant blue grey range')),('no_sun',('ENV14 shield low warm solar key','ENV14 shield rear warm silhouette')),('no_ground_extension',('ENV14 outer ground continuation',))]:
 for o in env:o.hide_render=before[o] or o.name.startswith(sel)
 s.render.filepath=str(w/'logs'/f'old994_{label}.png');bpy.ops.render.render(write_still=True)
