"""Relight the three Wanzhou forms in an authored R10 NPR scene.

build_look calls apply() after calibration and grading. For an existing packed
look2 scene, set WANZHOU_SHOT_TABLE to its *_look.json and use Blender's
--python wanzhou_highlights.py before the usual render script.
"""

import json
import math
import os

import bpy


FORMS = ('艾尔妲', '林德薇恩', '德蕾琪娜', 'ELDREDA', 'LINDVERNE', 'DRACAENE')
GROUP = 'Wanzhou shot lighting'


def rolloff(value, knee, width):
    # Compress high scene irradiance smoothly; dim shots keep their linear scale.
    return value if value <= knee else knee - width * math.expm1(-(value - knee) / width)


def shot_lighting(report):
    group = bpy.data.node_groups.get(GROUP)
    if group is None:
        group = bpy.data.node_groups.new(GROUP, 'ShaderNodeTree')
        out = group.nodes.new('NodeGroupOutput')
        out.location = (220, 0)
        for i, name in enumerate(('Reference', 'Output light', 'Skin light')):
            group.interface.new_socket(name, in_out='OUTPUT', socket_type='NodeSocketFloat')
            node = group.nodes.new('ShaderNodeValue')
            node.name = node.label = name
            node.location = (0, -100 * i)
            group.links.new(node.outputs[0], out.inputs[name])
    group.animation_data_clear()
    amounts = {int(k): v for k, v in report['lref_mul'].items()}
    for key, reference in sorted(report['lref'].items(), key=lambda x: int(x[0])):
        frame = int(key)
        multiplier = amounts.get(frame, 1.0)
        light = rolloff(reference * multiplier, 0.76, 0.79)
        # Keep warm skin readable where a director dimmed a white costume.
        # Its broad diffuse response rolls off later than silver hair and trim.
        skin = 1.10 * rolloff(reference * multiplier ** 0.20, 1.35, 1.10)
        for name, value in [('Reference', reference), ('Output light', light), ('Skin light', skin)]:
            socket = group.nodes[name].outputs[0]
            socket.default_value = value
            socket.keyframe_insert('default_value', frame=frame)
    ad = group.animation_data
    for layer in ad.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(ad.action_slot)
            for curve in bag.fcurves:
                for point in curve.keyframe_points:
                    point.interpolation = 'CONSTANT'
    return group


def grade_material(material, group):
    tree = material.node_tree
    nodes = tree.nodes
    outline = material.name.startswith('NPR_OL_')
    if outline:
        old_control = next((node for node in nodes if node.type == 'GROUP' and node.node_tree and node.node_tree.name == 'NPR_CTRL'), None)
        if old_control is None:
            return False
    elif 'NPR_lit_scale' not in nodes:
        return False
    control = nodes.get(GROUP)
    if control is None:
        control = nodes.new('ShaderNodeGroup')
        control.name = control.label = GROUP
        control.node_tree = group
        control.location = (-1200, 360)
    if outline:
        for link in list(old_control.outputs['Lref'].links):
            tree.links.new(control.outputs['Output light'], link.to_socket)
        return True

    kind = material.get('npr_class')
    level = 'Skin light' if kind in ('face', 'skin', 'mouth') else 'Output light'
    tree.links.new(control.outputs[level], nodes['NPR_lit_scale'].inputs[0])
    if 'NPR_lref_safe' in nodes:
        tree.links.new(control.outputs['Reference'], nodes['NPR_lref_safe'].inputs[0])
    if kind == 'hair' and 'NPR_hair_white' in nodes:
        # Reveal the authored strand texture. Retain a cool, silver lit side
        # and a softer grey-blue shadow, with a small directional glint.
        white = nodes['NPR_hair_white'].inputs[0]
        white.default_value = min(white.default_value, 0.16)
        nodes['NPR_spec_k'].inputs[1].default_value = 0.25
        nodes['NPR_spec_tint'].inputs[0].default_value = 0.45
        stops = [(0, (.36, .40, .51)), (.23, (.44, .49, .60)),
                 (.68, (.84, .85, .90)), (1.8, (1.0, .97, .93))]
    elif kind in ('face', 'mouth'):
        stops = [(0, (.84, .65, .57)), (.13, (.89, .75, .68)),
                 (.40, (.99, .95, .89)), (1.8, (1.0, .99, .94))]
    else:
        stops = None
    if stops:
        elements = nodes['NPR_cel_ramp'].color_ramp.elements
        # Positions are normalized irradiance x / (1+x), as in build_material.
        while len(elements) > 1:
            elements.remove(elements[-1])
        for i, (x, color) in enumerate(stops):
            element = elements.new(x / (1 + x)) if i else elements[0]
            element.color = (*color, 1.0)
    if kind in ('hair', 'face', 'skin', 'mouth') and 'NPR_rim_tint' in nodes:
        # Make rim lighting carry surface color instead of a broad pale stripe.
        nodes['NPR_rim_tint'].inputs[0].default_value = 0.32
        material_rim = nodes.get('Wanzhou rim falloff')
        if material_rim is None:
            rim = nodes['NPR_rim_col'].inputs['Scale']
            source = rim.links[0].from_socket
            material_rim = nodes.new('ShaderNodeMath')
            material_rim.name = 'Wanzhou rim falloff'
            material_rim.operation = 'MULTIPLY'
            material_rim.location = (-240, -850)
            tree.links.new(source, material_rim.inputs[0])
            tree.links.new(material_rim.outputs[0], rim)
        material_rim.inputs[1].default_value = 0.42
    return True


def apply(scene, report):
    names = [name for name in report['objects'] if any(form in name for form in FORMS)]
    if not names:
        return []
    targets = {scene.objects[name] for name in names}
    other_materials = {s.material for o in scene.objects if o.type == 'MESH' and o not in targets
                       for s in o.material_slots if s.material}
    group = shot_lighting(report)
    copies = {}
    touched = set()
    for obj in targets:
        for slot in obj.material_slots:
            material = slot.material
            if not material or not material.node_tree:
                continue
            if not (material.name.startswith('NPR_OL_') or 'NPR_lit_scale' in material.node_tree.nodes):
                continue
            if material in other_materials:
                if material not in copies:
                    copies[material] = material.copy()
                slot.link = 'OBJECT'
                slot.material = copies[material]
                material = slot.material
            if material not in touched and grade_material(material, group):
                touched.add(material)
    if not touched:
        raise RuntimeError(f'No authored Wanzhou NPR materials on {names}')
    scene.frame_set(scene.frame_current)
    return sorted(m.name for m in touched)


if __name__ == '__main__':
    with open(os.environ['WANZHOU_SHOT_TABLE'], encoding='utf-8') as source:
        table = json.load(source)
    changed = apply(bpy.context.scene, table['npr'])
    print(f"WANZHOU_OK {table['tag']} {len(changed)} materials")
