"""Preserve the authored Look4 screen-space blur radii when rendering another raster."""
import os

import bpy


def match_framing(scene, width):
    factor = width / 1920
    for name in ('EPIC_sunwarm_blur', 'EPIC_vig_blur'):
        node = scene.node_tree.nodes.get(name) if scene.node_tree else None
        if node is None:
            continue
        size = node.inputs['Size']
        if size.is_linked or getattr(node, 'use_relative', False):
            continue
        original = node.get('look4_size_at_1080p', list(size.default_value))
        node['look4_size_at_1080p'] = list(original)
        size.default_value = tuple(radius * factor for radius in original)
        print('FILM_BLUR', name, list(original), list(size.default_value))


if __name__ == '__main__':
    scene = bpy.context.scene
    scene.eevee.shadow_pool_size = '1024'
    match_framing(scene, int(os.environ.get('WANZHOU_OUTPUT_WIDTH', '3840')))
