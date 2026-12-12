"""Check the evaluated hand, projected headroom and the outgoing half-frame in Blender."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
BASE = Path('/data/r10render/look3/look6-4k60')
sys.path[:0] = [str(HERE), str(BASE/'config'), str(BASE/'overrides/shot-repair-v1/config')]
import gesture
import wanzhou_sun
import cut_guard


def check(scene):
    arm = scene.objects['德蕾琪娜_arm']
    obj = scene.objects['德蕾琪娜_mesh']
    hair = {i for i, m in enumerate(obj.data.materials) if m and m.get('npr_class') == 'hair'}
    faces = [p.vertices[:] for p in obj.data.polygons if p.material_index in hair]
    hair_ids = {i for face in faces for i in face}
    hand = {g.index for g in obj.vertex_groups if g.name.startswith('右')
            and ('指' in g.name or '手首' in g.name)}
    vertices = [v.index for v in obj.data.vertices
                if any(g.weight > .25 and g.group in hand for g in v.groups)]
    assert len(faces) == 15144 and len(vertices) == 962
    for tick in range(5960, 6060):
        scene.frame_set(tick//2, subframe=.5*(tick % 2))
        assert scene.camera.name == 'S1 2980 Dracaene CU'
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        points = [obj.matrix_world @ v.co for v in mesh.vertices]
        tree = BVHTree.FromPolygons(points, faces)
        gaps, overlaps = [], []
        for i in vertices:
            p = points[i]
            if p.x > 0 or p.z < 1.19:
                continue
            gaps.append(1000 * tree.find_nearest(p)[3])
            # X overlap with the outer layer of loose hair, measured along a ray.
            # This is not a signed distance to a closed skull mesh.
            hit = tree.ray_cast(Vector((-.3, p.y, p.z)), Vector((1, 0, 0)))[0]
            if hit is not None:
                overlaps.append(1000 * (p.x - hit.x))
        top = max(world_to_camera_view(scene, scene.camera, points[i]).y
                  for i in hair_ids if points[i].z > 1.36)
        wrist = arm.matrix_world @ arm.pose.bones['右手首'].head
        assert min(gaps) < .5 and max(overlaps) < 5.0 and top < .98, tick
        yield dict(tick=tick, wrist_mm=[round(c*1000, 2) for c in wrist],
                   closest_hair_mm=round(min(gaps), 2),
                   outer_hair_x_overlap_mm=round(max(overlaps), 2),
                   top_y=round(top, 4))


if __name__ == '__main__':
    scene = bpy.context.scene
    source = Path(bpy.data.filepath)
    with source.open('rb') as f:
        scene_sha = hashlib.file_digest(f, 'sha256').hexdigest()
    assert scene_sha == json.loads((BASE/'config/recipe.json').read_text())['scenes']['SEG6']['sha256']
    wanzhou_sun.apply(scene)
    gesture.apply(scene)
    cut_guard.apply(scene, 3029)
    records = list(check(scene))
    assert records[-1]['wrist_mm'] == records[-2]['wrist_mm']
    result = dict(source=scene_sha, patch=hashlib.sha256((HERE/'gesture.py').read_bytes()).hexdigest(),
                  samples=records)
    (HERE/'validation.json').write_text(json.dumps(result, indent=1)+'\n')
    print('VALIDATED', len(records), result['patch'], flush=True)
