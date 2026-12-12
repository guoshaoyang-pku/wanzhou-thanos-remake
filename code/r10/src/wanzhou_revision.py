"""Apply the camera, cast and silhouette revisions to a graded R10 scene."""

import wanzhou_camera
import wanzhou_edges
import wanzhou_readpaper


def apply(scene, tag):
    # S25 needs its final cast before the materials and camera are evaluated.
    return {
        'cast': wanzhou_readpaper.apply(scene, tag),
        'edges': wanzhou_edges.apply(scene, tag),
        'camera': wanzhou_camera.apply(scene, tag),
    }
