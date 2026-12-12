"""Soften the additive Fresnel rim on Wanzhou materials prepared by wanzhou_highlights."""

# Values are fractions of the original per-shot key light, modulated by surface
# orientation. Dark fabrics receive less pale light than silver hair.
RIM_GAIN = {'hair': 0.22, 'face': 0.16, 'skin': 0.15, 'mouth': 0.12, 'cloth': 0.16}
LIGHT_TINT = {'hair': 0.15, 'face': 0.10, 'skin': 0.10, 'mouth': 0.08, 'cloth': 0.07}


def _feather(node, low, high):
    node.interpolation_type = 'SMOOTHSTEP'
    node.inputs['From Min'].default_value = low
    node.inputs['From Max'].default_value = high
    node.inputs['To Min'].default_value = 0.0
    node.inputs['To Max'].default_value = 1.0


def apply(scene, tag):
    """Revise only the material-local rim. Keep the shot's animated key and rim strength."""
    materials = {slot.material for obj in scene.objects if obj.type == 'MESH'
                 for slot in obj.material_slots if slot.material}
    changed = []
    for material in materials:
        if not material.use_nodes or not material.node_tree:
            continue
        tree = material.node_tree
        nodes = tree.nodes
        kind = material.get('npr_class')
        # wanzhou_highlights isolates shared materials and marks only the three
        # Wanzhou forms. Other characters, weapons and the outlined hull lack this pair.
        if kind not in RIM_GAIN or 'Wanzhou shot lighting' not in nodes or 'NPR_rim_col' not in nodes:
            continue

        # The old mask turned fully on at 0.68 and the key-side gate had a 0.35
        # floor. Even back-facing cloth could draw a continuous pale contour.
        _feather(nodes['NPR_rim_mask'], 0.73, 0.96)
        _feather(nodes['NPR_key_side'], 0.02, 0.66)
        nodes['NPR_rim_tint'].inputs[0].default_value = LIGHT_TINT[kind]
        gain = nodes.get('Wanzhou rim falloff')
        if gain is None:
            rim_input = nodes['NPR_rim_col'].inputs['Scale']
            source = rim_input.links[0].from_socket
            gain = nodes.new('ShaderNodeMath')
            gain.name = gain.label = 'Wanzhou rim falloff'
            gain.operation = 'MULTIPLY'
            gain.location = (-240, -850)
            tree.links.new(source, gain.inputs[0])
            tree.links.new(gain.outputs[0], rim_input)
        gain.inputs[1].default_value = RIM_GAIN[kind]
        changed.append(material.name)
    return {'tag': tag, 'materials': sorted(changed)}
