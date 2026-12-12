"""S25. A printed sheet held at its right margin, lit by the existing set."""
from pathlib import Path
import bpy


def printed_stock(material, print_image, opacity):
    tree = material.node_tree
    surface = tree.nodes['Principled BSDF']
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = print_image
    tex.extension = 'EXTEND'
    tex.location = (-820, 280)
    grain = tree.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 133.0
    grain.inputs['Detail'].default_value = 2.0
    grain.location = (-820, -60)
    blend = tree.nodes.new('ShaderNodeMixRGB')
    blend.inputs[0].default_value = opacity
    blend.inputs[1].default_value = (0.92, 0.855, 0.695, 1)
    blend.location = (-515, 315)
    tree.links.new(tex.outputs['Color'], blend.inputs[2])
    fiber = tree.nodes.new('ShaderNodeMixRGB')
    fiber.blend_type = 'MULTIPLY'
    fiber.location = (-290, 305)
    fiber.inputs[0].default_value = 0.11
    tree.links.new(blend.outputs[0], fiber.inputs[1])
    tree.links.new(grain.outputs['Fac'], fiber.inputs[2])
    tree.links.new(fiber.outputs[0], surface.inputs['Base Color'])
    surface.inputs['Roughness'].default_value = 0.83
    surface.inputs['Specular IOR Level'].default_value = 0.24


def apply(scene):
    sheet = scene.objects['R2 paper']
    mesh = sheet.data
    if mesh.get('r10_printed'):
        return
    assert len(mesh.vertices) == 99 and len(mesh.materials) == 1
    uv_map = mesh.uv_layers.new(name='Script')
    for loop in mesh.loops:
        x, y, _ = mesh.vertices[loop.vertex_index].co
        # In this grip local Y runs down the sheet. The printed face looks
        # at the actor, so the camera sees the reversed ink through the back.
        uv_map.data[loop.index].uv = (0.5 - x/0.50, 0.5 - y/0.36)
    plate = bpy.data.images.load(str(Path(__file__).with_name('dialogue.png')))
    plate.pack()
    front = mesh.materials[0].copy()
    back = front.copy()
    mesh.materials[0] = front
    mesh.materials.append(back)
    printed_stock(front, plate, 0.96)
    printed_stock(back, plate, 0.35)
    solid = sheet.modifiers['thickness']
    solid.thickness = 0.00036
    solid.material_offset = 1
    for face in mesh.polygons:
        face.use_smooth = True
    # Leave three entire columns around the finger contact rigid. Only
    # the unsupported edge flexes when the wrist lifts and settles.
    sheet.shape_key_add(name='Basis')
    motion = sheet.shape_key_add(name='Margin lag')
    motion.slider_min = -1
    for v in motion.data:
        x, y, _ = v.co
        free = max(0.0, (0.15-x)/0.4)
        v.co.z += 0.048*free**2 * (1.0 + 0.32*y/0.18)
        v.co.y += 0.006*free**3
    for f, amount in [(852, 0.06), (863, 0.09), (869, -0.72), (876, 0.96),
                      (881, -0.37), (886, 0.22), (891, 0.02), (900, 0.11),
                      (912, 0.16), (923, 0.03), (936, 0.13), (942, -0.89),
                      (948, 0.7), (952, -0.18), (954, 0.08)]:
        motion.value = amount
        motion.keyframe_insert('value', frame=f)
    mesh['r10_printed'] = True
    print('PAPER_PRINT', sheet.name, solid.material_offset, solid.thickness, plate.size[:], flush=True)
