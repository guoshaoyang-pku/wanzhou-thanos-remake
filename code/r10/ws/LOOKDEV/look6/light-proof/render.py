"""Render matched lighting diagnostics using a frozen set of approved production scenes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['before','after'])
    parser.add_argument('remote_root',type=Path)
    parser.add_argument('scene_dir',type=Path)
    parser.add_argument('shots',nargs='*')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    sys.path.insert(0,str(args.remote_root/'code'))
    from scale_compositor import match_framing
    if args.mode=='after':
        from wanzhou_sun import apply
    out=args.remote_root/args.mode
    out.mkdir(exist_ok=True,parents=True)
    for shot in args.shots or ['SEG5:2513','SEG6:3003','SEG4:2073','SEG2:930','A3:38']:
        tag,fr=shot.split(':');f=int(fr)
        src=args.scene_dir/(tag+'-look4.blend')
        bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        s.frame_set(f)
        if args.mode=='after': apply(s)
        s.frame_set(f)
        s.render.resolution_x=960;s.render.resolution_y=540;s.render.resolution_percentage=100
        s.eevee.taa_render_samples=64
        s.eevee.shadow_pool_size='1024'
        s.eevee.shadow_ray_count=max(s.eevee.shadow_ray_count,4)
        windows=json.loads(s.get('look5_shadow_windows','[]'))
        s.eevee.shadow_resolution_scale=next((v for a,b,v in reversed(windows) if a<=f<=b),s.get('look5_shadow_native_default',s.eevee.shadow_resolution_scale))
        match_framing(s,960)
        s.render.use_sequencer=False
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
        s.render.image_settings.color_depth='16';s.render.image_settings.compression=15
        path=out/f'{tag}-f{f:04}.png';tmp=path.with_suffix('.partial.png')
        s.render.filepath=str(tmp)
        print('LIGHT_FRAME_BEGIN',tag,f,args.mode,s.eevee.shadow_resolution_scale,flush=True)
        bpy.ops.render.render(write_still=True)
        assert tmp.is_file() and tmp.stat().st_size>10000
        tmp.replace(path)
        receipt={'tag':tag,'frame':f,'mode':args.mode,'raster':[960,540],'spp':64,'shadow_pool_mib':1024,
                 'shadow_scale':s.eevee.shadow_resolution_scale,'scene_sha256':sha(src),'png_sha256':sha(path)}
        if args.mode=='after':receipt['patch_sha256']=sha(args.remote_root/'code/wanzhou_sun.py')
        path.with_suffix('.json').write_text(json.dumps(receipt,indent=1)+'\n')
        print('LIGHT_FRAME_COMPLETE',tag,f,flush=True)

if __name__=='__main__':main()
