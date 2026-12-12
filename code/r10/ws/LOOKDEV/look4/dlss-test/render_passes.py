"""Export native EEVEE motion/depth/radiance, with measured subpixel camera offsets."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def halton(index, base):
    value, step = 0.0, 1.0
    while index:
        index, digit = divmod(index, base)
        step /= base
        value += digit * step
    return value


def project(scene, cam, point, width, height):
    q = world_to_camera_view(scene, cam, point)
    return np.array([width*q.x,height*(1-q.y)])


def set_camera_jitter(scene, cam, size, sample):
    width,height=size
    data=cam.data
    saved=(data.shift_x,data.shift_y)
    point=cam.matrix_world @ Vector((0,0,-2))
    base=project(scene,cam,point,width,height)
    derivatives=[]
    for name in ('shift_x','shift_y'):
        value=getattr(data,name)
        setattr(data,name,value+.01)
        derivatives.append((project(scene,cam,point,width,height)-base)/.01)
        setattr(data,name,value)
    shift=np.linalg.solve(np.column_stack(derivatives),-np.asarray(sample))
    # A3 animates the horizontal lens shift. A plain assignment is discarded
    # when EEVEE evaluates the current/previous camera for its velocity pass.
    modifiers=[]
    ad=data.animation_data
    for name,amount in zip(('shift_x','shift_y'),shift):
        curves=[] if not ad or not ad.action else [fc for layer in ad.action.layers for strip in layer.strips
            for bag in [strip.channelbag(ad.action_slot)] if bag for fc in bag.fcurves if fc.data_path==name]
        if curves:
            assert len(curves)==1
            mod=curves[0].modifiers.new('GENERATOR');mod.poly_order=1
            mod.use_additive=True;mod.coefficients=(float(amount),0.0)
            modifiers.append((curves[0],mod))
        else:
            setattr(data,name,getattr(data,name)+float(amount))
    scene.frame_set(scene.frame_current)
    bpy.context.view_layer.update()
    actual=base-project(scene,cam,point,width,height)
    assert max(abs(actual-sample))<.003,(actual,sample)
    return (saved,modifiers), actual


def native_passes(scene, frame, out, size, spp, sample):
    scene.frame_set(frame)
    camera=scene.camera
    graph=bpy.context.evaluated_depsgraph_get()
    camera=camera.evaluated_get(graph).original
    camera_parameters=dict(near=camera.data.clip_start,far=camera.data.clip_end,name=camera.name)
    saved,jitter=set_camera_jitter(scene,camera,size,sample)
    eval_camera=camera.evaluated_get(graph)
    camera_parameters.update(world=list(map(list,eval_camera.matrix_world)), projection=list(map(list,eval_camera.calc_matrix_camera(graph,x=size[0],y=size[1],scale_x=scene.render.pixel_aspect_x,scale_y=scene.render.pixel_aspect_y))))
    scene.eevee.taa_render_samples=spp
    scene.render.filepath=str(out)
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        original,mods=saved
        for curve,mod in mods: curve.modifiers.remove(mod)
        camera.data.shift_x,camera.data.shift_y=original
        scene.frame_set(frame)
    return dict(scene=scene.name,frame=frame,dimensions=size,taa_samples=spp,
                shadow_pool_mib=int(scene.eevee.shadow_pool_size),
                shadow_ray_count=scene.eevee.shadow_ray_count,
                shadow_step_count=scene.eevee.shadow_step_count,
                shadow_resolution_scale=scene.eevee.shadow_resolution_scale,
                sample_offset_top_left=jitter.tolist(),projection=camera_parameters)


def read_exr(path):
    inp=oiio.ImageInput.open(str(path))
    if inp is None: raise RuntimeError(oiio.geterror())
    spec=inp.spec()
    names=list(spec.channelnames)
    pixels=inp.read_image(format=oiio.FLOAT)
    inp.close()
    return pixels,names


def channels(pixels, names, suffixes):
    idx=[next(i for i,n in enumerate(names) if n.endswith('.'+s)) for s in suffixes]
    return pixels[:,:,idx]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path)
    parser.add_argument('start',type=int)
    parser.add_argument('end',type=int)
    parser.add_argument('--width',type=int,default=1280)
    parser.add_argument('--height',type=int,default=720)
    parser.add_argument('--reference',action='store_true')
    parser.add_argument('--samples',type=int,help='Override native EEVEE samples for a controlled comparison')
    parser.add_argument('--no-jitter',action='store_true')
    parser.add_argument('--first',type=int,default=35)
    parser.add_argument('--keep-exr',action='store_true')
    parser.add_argument('--vector-channels',default='XY')
    parser.add_argument('--vector-x-sign',type=float,default=1)
    parser.add_argument('--vector-y-sign',type=float,default=-1)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    scene=bpy.context.scene; render=scene.render
    render.resolution_x=args.width;render.resolution_y=args.height;render.resolution_percentage=100
    scene.eevee.shadow_pool_size='1024'
    scene.eevee.shadow_ray_count=max(scene.eevee.shadow_ray_count,4)
    render.use_compositing=False;render.use_sequencer=False
    if hasattr(render,'use_motion_blur'):render.use_motion_blur=False
    vl=bpy.context.view_layer;vl.use_pass_vector=not args.reference;vl.use_pass_z=not args.reference
    render.image_settings.file_format='OPEN_EXR_MULTILAYER';render.image_settings.color_depth='32'
    render.image_settings.exr_codec='ZIP'
    for frame in range(args.start,args.end+1):
        dest=args.out/('reference' if args.reference else 'in_sequence')/f'{frame:04d}'
        dest.mkdir(exist_ok=True,parents=True)
        sample=(0.,0.) if args.reference or args.no_jitter else (halton(frame-args.first+1,2)-.5,halton(frame-args.first+1,3)-.5)
        exr=dest/'passes.exr'
        spp=args.samples if args.samples is not None else (64 if args.reference else 1)
        info=native_passes(scene,frame,exr,(args.width,args.height),spp,sample)
        pixels,names=read_exr(exr)
        info['channels']=names
        photo=channels(pixels,names,['Combined.'+s for s in 'RGBA'])
        assert np.isfinite(photo).all()
        photo.astype('<f4').tofile(dest/'color.f32')
        if not args.reference:
            depths=channels(pixels,names,['Depth.Z'])[:,:,0]
            near=info['projection']['near'];far=info['projection']['far']
            projected=(far-(near*far)/np.maximum(depths,near))/(far-near)
            np.clip(projected,0,1).astype('<f4').tofile(dest/'depth.f32')
            pairs=channels(pixels,names,['Vector.'+s for s in args.vector_channels])
            pairs[:,:,0]*=args.vector_x_sign; pairs[:,:,1]*=args.vector_y_sign
            assert np.isfinite(pairs).all()
            pairs.astype('<f4').tofile(dest/'motion.f32')
            info['vector_f32_median_xy']=np.median(pairs,axis=(0,1)).tolist()
            info['depth_z_percentiles']=np.percentile(depths,[1,25,50,75,99]).tolist()
            info['motion_magnitude_percentiles']=np.percentile(np.linalg.norm(pairs,axis=2),[25,50,75,95,99]).tolist()
        (dest/'info.json').write_text(json.dumps(info,indent=1)+'\n')
        if not args.keep_exr:exr.unlink()
        print('PASSES_OK',frame,names,flush=True)


if __name__=='__main__':
    main()
