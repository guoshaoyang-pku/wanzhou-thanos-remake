"""Recover the dropped prop only for the overhead view. No wrist constraints are changed."""
import bpy
from mathutils import Matrix, Quaternion, Vector
from math import radians

def apply(scene):
    if scene.get("look8_ground_shield"):
        return
    ob = scene.objects['武器_mesh']
    shelf = bpy.data.collections['SEG3 stored ground shield']
    assert ob.name in shelf.objects and ob.parent.name == '武器_arm'
    shelf.hide_render = shelf.hide_viewport = False
    scene.frame_set(1815)
    bpy.context.view_layer.update()
    root = ob.parent.parent
    assert root.name == 'SB_DRACAENE_PROP' and not root.constraints
    root.animation_data_clear()
    root.rotation_mode = 'QUATERNION'
    root.rotation_quaternion = Quaternion((0,0,1),radians(18)) @ Quaternion((1,0,0),radians(90))
    root.location = (0,0,0)
    bpy.context.view_layer.update()
    mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v = [mesh.matrix_world @ p.co for p in mesh.data.vertices]
    lo = Vector([min(p[i] for p in v) for i in range(3)])
    hi = Vector([max(p[i] for p in v) for i in range(3)])
    assert hi.z-lo.z < .42, (lo, hi)
    root.location = Vector((-.31, .228, .003)) - Vector(((hi.x+lo.x)/2, (hi.y+lo.y)/2, lo.z))
    bpy.context.view_layer.update()
    scene['look8_ground_shield'] = True
    print('DATA SHIELD',lo[:],hi[:],root.location[:],flush=True)
