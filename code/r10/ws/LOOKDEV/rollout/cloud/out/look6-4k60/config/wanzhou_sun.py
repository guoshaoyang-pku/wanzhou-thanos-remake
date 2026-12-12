"""Adjust the solar contribution in the frozen R10 scenes before rendering."""


# These are the named photographic lights. Effect lights have their own cues.
SPECULAR = {
    "EPIC_backsun": 0.48,
    "EPIC_titan_key": 0.70,
    "ENVC low warm backlight sun": 0.55,
    "ENVC rear warm rim": 0.55,
    "LOOK2 low sun rim": 0.65,
    "LOOK2 close warm hair edge": 0.70,
}


def _sun_glow(scene):
    """Put the screen-space solar glow behind the actors and near terrain."""
    tree = scene.node_tree
    glow = tree.nodes.get("EPIC_sunglow") if tree else None
    if glow is None:
        return
    factor = glow.inputs[0]
    warmth = factor.links[0].from_socket
    layers = next(node for node in tree.nodes if node.type == "R_LAYERS"
                  and (node.scene is None or node.scene == scene))
    scene.view_layers[layers.layer].use_pass_z = True
    layers.update()

    distance = tree.nodes.new("CompositorNodeMapRange")
    distance.name = distance.label = "Solar glow beyond foreground"
    distance.location = (glow.location.x - 430, glow.location.y - 450)
    distance.use_clamp = True
    distance.inputs["From Min"].default_value = 14.0
    distance.inputs["From Max"].default_value = 70.0
    distance.inputs["To Min"].default_value = 0.0
    distance.inputs["To Max"].default_value = 0.20
    tree.links.new(layers.outputs["Depth"], distance.inputs[0])

    gain = tree.nodes.new("CompositorNodeMath")
    gain.name = gain.label = "Distant solar glow"
    gain.operation = "MULTIPLY"
    gain.location = (glow.location.x - 200, glow.location.y - 240)
    tree.links.new(warmth, gain.inputs[0])
    tree.links.new(distance.outputs[0], gain.inputs[1])
    tree.links.new(gain.outputs[0], factor)


def _sky_disc(world):
    """Compress just the camera-visible sky shader's solar core and halo."""
    if not world or not world.use_nodes:
        return
    tree = world.node_tree
    power = next((node for node in tree.nodes if node.label == "sun power"), None)
    if not power:
        return
    source = power.outputs[0]
    destinations = [link.to_socket for link in source.links]
    if not destinations:
        return
    gain = tree.nodes.new("ShaderNodeMath")
    gain.name = gain.label = "Solar disc radiance"
    gain.operation = "MULTIPLY"
    gain.location = (power.location.x + 160, power.location.y - 120)
    gain.inputs[1].default_value = 0.65
    tree.links.new(source, gain.inputs[0])
    for socket in destinations:
        tree.links.new(gain.outputs[0], socket)


def _brushed_metals(scene):
    """Spread the blade and plate reflections while retaining the roughness maps."""
    materials = {slot.material for obj in scene.objects if obj.type == "MESH"
                 for slot in obj.material_slots if slot.material}
    for mat in materials:
        name = mat.name.split(".")[0]
        amount = {"Sable R2": 0.47, "TITAN brushed bronze": 0.22}.get(name)
        if amount is None or not mat.use_nodes:
            continue
        tree = mat.node_tree
        for surface in [node for node in tree.nodes if node.type == "BSDF_PRINCIPLED"]:
            roughness = surface.inputs["Roughness"]
            finish = tree.nodes.new("ShaderNodeMath")
            finish.name = finish.label = "Brushed reflection spread"
            finish.operation = "MULTIPLY_ADD"
            finish.location = (surface.location.x - 200, surface.location.y - 260)
            if roughness.is_linked:
                tree.links.new(roughness.links[0].from_socket, finish.inputs[0])
            else:
                finish.inputs[0].default_value = roughness.default_value
            finish.inputs[1].default_value = 1.0 - amount
            finish.inputs[2].default_value = amount
            tree.links.new(finish.outputs[0], roughness)


def apply(scene):
    if scene.get("wanzhou_solar_lighting") == 1:
        return
    _sun_glow(scene)
    _sky_disc(scene.world)
    _brushed_metals(scene)
    for name, amount in SPECULAR.items():
        light = scene.objects.get(name)
        if light is not None and light.type == "LIGHT":
            light.data.specular_factor *= amount
    scene["wanzhou_solar_lighting"] = 1
