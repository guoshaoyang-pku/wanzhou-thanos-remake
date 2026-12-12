"""Apply the archived shot's compositor and OCIO output transform to linear RGBA."""
import argparse
import json
import os
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, '/data/r10render/look3/look6-4k60/config')
from scale_compositor import match_framing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_template')
    parser.add_argument('out', type=Path)
    parser.add_argument('first', type=int)
    parser.add_argument('last', type=int)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    scene = bpy.context.scene
    width, height = 3840, 2160
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.use_sequencer = False
    scene.render.use_compositing = True
    scene.render.compositor_device = os.environ.get('WANZHOU_FINISH_DEVICE', 'GPU')
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.image_settings.compression = 15
    match_framing(scene, width)
    tree = scene.node_tree
    img_node = tree.nodes.new('CompositorNodeImage')
    z_node = tree.nodes.new('CompositorNodeImage')
    # Leaving a Render Layers node in the tree would rerender geometry.
    for old in [n for n in tree.nodes if n.type == 'R_LAYERS']:
        for output in old.outputs:
            for link in list(output.links):
                if output.name not in ('Image','Depth'):
                    raise RuntimeError(f'Cannot substitute missing pass {output.name}')
                replacement = img_node if output.name == 'Image' else z_node
                tree.links.new(replacement.outputs['Image'], link.to_socket)
        tree.nodes.remove(old)
    args.out.mkdir(parents=True, exist_ok=True)
    print('FINISH_VIEW', scene.view_settings.view_transform, scene.view_settings.look,
          scene.view_settings.exposure, scene.view_settings.gamma, flush=True)
    for frame in range(args.first, args.last + 1):
        source = Path(args.input_template.format(frame=frame))
        pixels = np.memmap(source, dtype='<f4', mode='r').reshape(height, width, 4)
        image = bpy.data.images.new(f'Linear frame {frame}', width, height,
                                    alpha=True, float_buffer=True)
        image.colorspace_settings.name = 'Linear Rec.709'
        image.alpha_mode = 'PREMUL'
        image.pixels.foreach_set(np.ascontiguousarray(pixels[::-1]).ravel())
        image.update()
        img_node.image = image
        # Reconstruct the original metric camera depth from the baked DLSS guide.
        # All measured jitter offsets are strictly within half a pixel, so nearest
        # resampling to the centered grid selects the same original depth pixel.
        source_dir=Path('/data/r10render/look9/dlss/BEARD/capture/in_sequence') / str(frame)
        meta=json.loads((source_dir / 'info.json').read_text())
        assert max(map(abs,meta['sample_offset_top_left'])) < .5
        near=meta['projection']['near']
        far=meta['projection']['far']
        depth=np.memmap(source_dir/'depth.f32',dtype='<f4',mode='r',shape=(height,width))
        metres=near*far / (far-depth.astype(np.float64)*(far-near))
        metres[depth >= 1.0]=1e10
        z_img=bpy.data.images.new(f'Camera Depth {frame}',width,height,alpha=True,float_buffer=True)
        z_img.colorspace_settings.name='Non-Color'
        rgba=np.ones((height,width,4),np.float32)
        rgba[:,:,:3]=metres[::-1,:,None]
        z_img.pixels.foreach_set(rgba.ravel())
        z_img.update()
        z_node.image=z_img
        scene.frame_set(frame)
        path = args.out / f'{frame:04d}.png'
        scene.render.filepath = str(path.resolve())
        bpy.ops.render.render(write_still=True)
        if not path.exists():
            raise RuntimeError(f'Failed to write {path}')
        print('COMPOSITED', frame, path, flush=True)
        img_node.image = None
        bpy.data.images.remove(image)
        z_node.image=None
        bpy.data.images.remove(z_img)
        del pixels


if __name__ == '__main__':
    main()
