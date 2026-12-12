import bpy,sys
from pathlib import Path
p=Path(__file__).parent
sys.path.insert(0,str(p))
sys.path.insert(0,'/data/r10render/look3/look6-4k60/config')
import wanzhou_sun
s=bpy.context.scene;wanzhou_sun.apply(s)
mode,fmt,raw=sys.argv[sys.argv.index('--')+1:]
if mode=='new':
    import recoil
    recoil.apply(s)
s.render.resolution_x,s.render.resolution_y=960,540;s.render.resolution_percentage=100
s.eevee.taa_render_samples=12
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=90
folder=p/f'{mode}-{fmt}';folder.mkdir(exist_ok=True)
for tick in map(int,raw.split(',')):
    s.frame_set(tick//2,subframe=(tick%2)/2)
    s.render.filepath=str(folder/f'f_{tick:05d}.jpg')
    bpy.ops.render.render(write_still=True)
