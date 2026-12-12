"""epic_light.py — scene-level "epic" light for any segment .blend (Blender 4.5 EEVEE Next).

Changes ONLY focus/aperture, lights, world volume and adds helper objects (all prefixed EPIC_);
camera transforms, lens, and all animation stay untouched.

  1. Shallow depth of field: per camera used at `frames`, an empty EPIC_focus_<cam> is bone-parented
     to the head of the hero closest to camera (in frame) at her eye centroid; camera DOF uses it as
     focus object, aperture f/`fstop` (default 1.8). If the f-stop is keyframed the curve is muted
     (reported). Real camera DOF, not a post blur.
  2. Air light: low-density world Volume Scatter (forward anisotropy) with a finite volumetric
     range, so the key sun produces visible shafts through gaps; EEVEE volumetric settings raised.
  3. Strong backlight: a warm sun EPIC_backsun is placed so the sun sits at screen point `sun_screen`
     (default: auto — upper frame edge on the side where the existing key sun is; behind the heroes,
     shining towards camera) + an emissive, camera-following sun disk EPIC_sundisk at that point
     (feeds bloom / ghosts / sun-beams in epic_grade.py). If npr_heroines' NPR_CTRL exists, its rim
     direction is set to the backsun and its rim strength boosted -> a bright ring on silhouettes.

CLI:  Blender -b IN.blend --python epic_light.py -- [--frames 1052] [--fstop 1.8] [--focus-depth 0.10] [--fog 0.006]
        [--fog-aniso 0.65] [--vol-end 60] [--sun-screen 0.85,0.92] [--sun-strength 6] [--disk 60]
        [--rim-boost 1.6] [--no-dof] [--no-fog] [--no-backsun] [--save OUT.blend]
Python: import epic_light; epic_light.apply(scene, frames=[1052], fstop=1.8)
Order used in LOOKDEV: npr_heroines.apply -> epic_light.apply -> epic_grade.apply.
"""
import bpy, sys, json, math

DEFAULTS = dict(frames=None, dof=True, fstop=4.0, focus_depth=0.30, fog=True, fog_mode='box', fog_density=0.0015, fog_aniso=0.65,
                fog_color=(0.84, 0.89, 0.97), vol_end=30.0, vol_tile='4', backsun=True, sun_screen=None,
                sun_strength=5.0, sun_color=(1.0, 0.80, 0.56), sun_angle_deg=1.5, disk=False, disk_strength=40.0,
                disk_size_deg=2.2, rim_boost=1.6, key_scale=1.0,
                closeup_frac=0.06, hero_face_min=0.005, fast_deg=1.5, fast_pan=0.04, closeup=dict(fog_density=0.001),
                titan=dict(sun_strength=2.5),
                # Thanos frontal warm key (sun, light-linked to Thanos only): direction from his face towards the camera,
                # rotated titan_key_side deg sideways and titan_key_up deg up; strength in W/m^2
                titan_key=True, titan_key_strength=3.0, titan_key_color=(1.0, 0.84, 0.66), titan_key_side=35.0, titan_key_up=25.0,
                # coloured (blue/purple) FX lights: scale their volume contribution so they do not tint the whole fog
                fx_light_volume=0.15, focus=None, fstop_max=22.0)
HEAD_BONES = ('頭', '头', 'head', 'Head', 'J_Bip_C_Head')


def _heroines(scene):
    try:
        import npr_heroines
        return [o for o in scene.objects if npr_heroines.is_character_mesh(o)]
    except Exception:
        return [o for o in scene.objects if o.type == 'MESH' and not o.library and
                any(m and '颜' in m.name for m in o.data.materials) and any(m and '发' in m.name for m in o.data.materials)]


def _eye_centroid(o):
    import numpy as np
    from mathutils import Vector
    idx = {i for i, m in enumerate(o.data.materials) if m and ('目' in m.name or '眼' in m.name or '瞳' in m.name)
           and '光' not in m.name and '影' not in m.name and not m.name.startswith('NPR_')}
    if not idx: return None
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    vs = set()
    for p in me.polygons:
        if mi[p.index] in idx: vs.update(p.vertices)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ev.to_mesh_clear()
    if not vs: return None
    c = co[sorted(vs)].mean(0)
    return o.matrix_world @ Vector(c.tolist())


def setup_dof(scene, P, frames, rep):
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Matrix
    heroes = _heroines(scene)
    done = {}
    for f in frames:
        scene.frame_set(f); cam = scene.camera
        if cam is None or cam.name in done: continue
        best = None
        for o in heroes:
            if o.hide_render: continue
            e = _eye_centroid(o)
            if e is None: continue
            p = world_to_camera_view(scene, cam, e)
            if p.z <= 0 or not (-0.1 < p.x < 1.1 and -0.1 < p.y < 1.1): continue
            if best is None or p.z < best[0]: best = (p.z, o, e)
        if best is None: continue
        dist, o, e = best
        arm = o.find_armature()
        bone = next((b for b in HEAD_BONES if arm and b in arm.pose.bones), None)
        nm = 'EPIC_focus_' + cam.name
        fe = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, None)
        if fe.name not in scene.collection.objects: scene.collection.objects.link(fe)
        fe.parent = None
        if bone: fe.parent = arm; fe.parent_type = 'BONE'; fe.parent_bone = bone
        bpy.context.view_layer.update(); fe.matrix_world = Matrix.Translation(e)
        # f-stop: as open as `fstop`, but never so open that the subject's own depth (focus_depth, e.g. a face)
        # falls outside the depth of field:  DOF ~= 2 N c d^2 / f^2  ->  N >= depth f^2 / (2 c d^2), c = sensor/1500
        f_m = cam.data.lens / 1000.0; c = cam.data.sensor_width / 1000.0 / 1500.0
        n_need = P['focus_depth'] * f_m * f_m / (2 * c * dist * dist)
        fst = round(max(P['fstop'], n_need), 2)
        d = cam.data.dof; d.use_dof = True; d.focus_object = fe; d.aperture_fstop = fst
        muted = []
        ad = cam.data.animation_data
        if ad and ad.action:
            try: fcs = [fc for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
            except Exception: fcs = list(ad.action.fcurves)
            for fc in fcs:
                if fc.data_path in ('dof.aperture_fstop', 'dof.focus_distance', 'dof.focus_object'):
                    fc.mute = True; muted.append(fc.data_path)
        done[cam.name] = dict(target=o.name, bone=bone, dist=round(dist, 3), fstop=fst, muted_fcurves=muted)
    scene.eevee.bokeh_max_size = max(scene.eevee.bokeh_max_size, 160)
    rep['dof'] = done


def setup_fog(scene, P, rep):
    if P['fog_mode'] == 'box':
        return setup_fog_box(scene, P, rep)
    w = scene.world
    if w is None:
        w = bpy.data.worlds.new('EPIC_world'); scene.world = w
    w.use_nodes = True; nt = w.node_tree; N = nt.nodes; L = nt.links
    out = next((n for n in N if n.type == 'OUTPUT_WORLD' and n.is_active_output), None) or N.new('ShaderNodeOutputWorld')
    # remove a previous EPIC fog, restoring whatever was plugged before
    prev = None
    for n in [n for n in N if n.name == 'EPIC_fog_add']:
        if n.inputs[1].is_linked: prev = n.inputs[1].links[0].from_socket
    for n in [n for n in N if n.name.startswith('EPIC_fog')]: N.remove(n)
    if prev is None and out.inputs['Volume'].is_linked: prev = out.inputs['Volume'].links[0].from_socket
    sc = N.new('ShaderNodeVolumeScatter'); sc.name = 'EPIC_fog_scatter'; sc.location = (out.location.x - 400, out.location.y - 300)
    sc.inputs['Color'].default_value = (*P['fog_color'], 1); sc.inputs['Density'].default_value = P['fog_density']
    sc.inputs['Anisotropy'].default_value = P['fog_aniso']
    add = N.new('ShaderNodeAddShader'); add.name = 'EPIC_fog_add'; add.location = (out.location.x - 200, out.location.y - 300)
    L.new(sc.outputs[0], add.inputs[0])
    if prev is not None: L.new(prev, add.inputs[1])
    L.new(add.outputs[0], out.inputs['Volume'])
    e = scene.eevee
    e.volumetric_start = 0.1; e.volumetric_end = P['vol_end']
    e.volumetric_tile_size = P['vol_tile']; e.volumetric_samples = max(e.volumetric_samples, 64)
    try: e.volumetric_shadow_samples = max(e.volumetric_shadow_samples, 32)
    except Exception: pass
    try: e.use_volumetric_shadows = True
    except Exception: pass
    rep['fog'] = dict(density=P['fog_density'], aniso=P['fog_aniso'], vol_end=P['vol_end'], kept_previous_volume=prev is not None)


def setup_fog_box(scene, P, rep):
    """Local fog: a camera-following cube of half-size vol_end with Volume Scatter. (EEVEE Next treats a world
    volume as infinite, which swallows the sky background; a bounded box keeps the sky and still gives shafts.)"""
    w = scene.world
    if w and w.use_nodes:   # undo a previous world-mode fog
        N = w.node_tree.nodes; out = next((n for n in N if n.type == 'OUTPUT_WORLD' and n.is_active_output), None)
        prev = None
        for n in [n for n in N if n.name == 'EPIC_fog_add']:
            if n.inputs[1].is_linked: prev = n.inputs[1].links[0].from_socket
        for n in [n for n in N if n.name.startswith('EPIC_fog')]: N.remove(n)
        if prev is not None and out is not None: w.node_tree.links.new(prev, out.inputs['Volume'])
    box = bpy.data.objects.get('EPIC_fog_box')
    if box is None:
        me = bpy.data.meshes.new('EPIC_fog_box')
        v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        me.from_pydata(v, [], f); box = bpy.data.objects.new('EPIC_fog_box', me); scene.collection.objects.link(box)
    m = bpy.data.materials.get('EPIC_fog') or bpy.data.materials.new('EPIC_fog')
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); sc = nt.nodes.new('ShaderNodeVolumeScatter')
    sc.inputs['Color'].default_value = (*P['fog_color'], 1); sc.inputs['Density'].default_value = P['fog_density']
    sc.inputs['Anisotropy'].default_value = P['fog_aniso']
    nt.links.new(sc.outputs[0], o_.inputs['Volume'])
    if not box.data.materials: box.data.materials.append(m)
    box.scale = (P['vol_end'],) * 3; box.location = (0, 0, 0)
    for c in list(box.constraints): box.constraints.remove(c)
    cl = box.constraints.new('COPY_LOCATION'); cl.target = scene.camera; cl.use_offset = True
    box.visible_shadow = False
    e = scene.eevee
    e.volumetric_start = 0.1; e.volumetric_end = P['vol_end'] * 1.8
    e.volumetric_tile_size = P['vol_tile']; e.volumetric_samples = max(e.volumetric_samples, 64)
    try: e.volumetric_shadow_samples = max(e.volumetric_shadow_samples, 32)
    except Exception: pass
    rep['fog'] = dict(mode='box', density=P['fog_density'], aniso=P['fog_aniso'], half_size=P['vol_end'])


def _screen_dir(scene, cam, sx, sy):
    """world direction from the camera through normalized screen point (sx, sy) (0..1, origin bottom-left)."""
    from mathutils import Vector
    fr = cam.data.view_frame(scene=scene)  # tr, br, bl, tl in camera space
    tr, br, bl, tl = fr
    p = bl + (br - bl) * sx + (tl - bl) * sy
    return (cam.matrix_world.to_3x3() @ p).normalized()


def setup_backsun(scene, P, frames, rep):
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    f0 = frames[0]; scene.frame_set(f0); cam = scene.camera
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render and not o.name.startswith('EPIC_')]
    if P['key_scale'] != 1.0:
        for o in suns: o.data.energy *= P['key_scale']
    sxy = P['sun_screen']
    if sxy is None:
        sxy = (0.85, 0.92)
        if suns:
            k = max(suns, key=lambda o: o.data.energy)
            to_light = (k.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()
            p = world_to_camera_view(scene, cam, cam.matrix_world.translation + to_light * 1000)
            if p.z > 0 and -0.3 < p.x < 1.3 and -0.3 < p.y < 1.6:
                sxy = (min(max(p.x, 0.05), 0.95), min(max(p.y, 0.70), 0.97))   # existing sun already in front: keep its side
            else:
                sxy = (0.85 if p.x >= 0.5 else 0.15, 0.92)
    d = _screen_dir(scene, cam, *sxy)          # camera -> sun direction
    sun = bpy.data.objects.get('EPIC_backsun')
    if sun is None:
        ld = bpy.data.lights.new('EPIC_backsun', 'SUN'); sun = bpy.data.objects.new('EPIC_backsun', ld)
        scene.collection.objects.link(sun)
    sun.data.energy = P['sun_strength']; sun.data.color = P['sun_color']
    sun.data.angle = math.radians(P['sun_angle_deg']); sun.data.use_shadow = True
    try: sun.data.volume_factor = 1.0
    except Exception: pass
    # a SUN emits along its local -Z; we want light travelling from the sun towards the camera: -Z = -d
    sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    rep['backsun'] = dict(screen=[round(v, 3) for v in sxy], dir_to_sun=[round(v, 3) for v in d], strength=P['sun_strength'])
    if P['disk']:
        D = 0.9 * P['vol_end']
        disk = bpy.data.objects.get('EPIC_sundisk')
        if disk is None:
            me = bpy.data.meshes.new('EPIC_sundisk')
            me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
            me.uv_layers.new(); disk = bpy.data.objects.new('EPIC_sundisk', me); scene.collection.objects.link(disk)
        m = bpy.data.materials.get('EPIC_sundisk') or bpy.data.materials.new('EPIC_sundisk')
        m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        o_ = nt.nodes.new('ShaderNodeOutputMaterial'); tc = nt.nodes.new('ShaderNodeTexCoord')
        ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], ln.inputs[0])
        core = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(ln.outputs['Value'], core.inputs[0])
        core.inputs[1].default_value = 0.25; core.inputs[2].default_value = 1.0; core.inputs[3].default_value = 1.0; core.inputs[4].default_value = 0.0
        pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 3.0; nt.links.new(core.outputs[0], pw.inputs[0])
        em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.86, 0.66, 1)
        sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.inputs[1].default_value = P['disk_strength']
        nt.links.new(pw.outputs[0], sm.inputs[0]); nt.links.new(sm.outputs[0], em.inputs['Strength'])
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(pw.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], o_.inputs[0])
        m.surface_render_method = 'BLENDED'
        if not disk.data.materials: disk.data.materials.append(m)
        r = D * math.tan(math.radians(P['disk_size_deg']))
        disk.scale = (r, r, r)
        disk.location = d * D
        disk.rotation_euler = (-d).to_track_quat('Z', 'Y').to_euler()   # face the camera
        for c in list(disk.constraints): disk.constraints.remove(c)
        cl = disk.constraints.new('COPY_LOCATION'); cl.target = cam; cl.use_offset = True
        disk.visible_shadow = False; disk.visible_diffuse = False; disk.visible_glossy = False
        disk.visible_volume_scatter = False; disk.visible_transmission = False
        rep['sundisk'] = dict(distance=round(D, 1), radius=round(r, 2))
    # tell the NPR shader where the backlight is, boost rim
    g = bpy.data.node_groups.get('NPR_CTRL')
    if g is not None:
        for i, v in enumerate(d): g.nodes['KeyDir'].inputs[i].default_value = v
        g.nodes['Rim'].outputs[0].default_value = g.get('npr_rim', g.nodes['Rim'].outputs[0].default_value) * P['rim_boost']
        rep['npr_rim'] = dict(keydir=[round(v, 3) for v in d], rim=g.nodes['Rim'].outputs[0].default_value)


def apply(scene=None, **kw):
    scene = scene or bpy.context.scene
    P = dict(DEFAULTS); P.update({k: v for k, v in kw.items() if v is not None})
    frames = P['frames'] or [scene.frame_current]
    rep = {}
    if P['dof']: setup_dof(scene, P, frames, rep)
    if P['fog']: setup_fog(scene, P, rep)
    if P['backsun']: setup_backsun(scene, P, frames, rep)
    scene.frame_set(frames[0])
    print('EPIC_LIGHT ' + json.dumps(rep, ensure_ascii=False))
    return rep


# ============================================================================ shot-aware rollout
TITAN_EYES = ('R_eye', 'L_eye')


def _titan_eye_empty(scene):
    """Bone-parented empty between Thanos' eye bones (rig with R_eye*/L_eye* and a head bone)."""
    from mathutils import Matrix, Vector
    for arm in scene.objects:
        if arm.type != 'ARMATURE': continue
        pb = arm.pose.bones
        eyes = [b for b in pb if b.name.startswith(TITAN_EYES) and 'lid' not in b.name]
        head = next((b for b in pb if b.name.lower().startswith('head')), None)
        if len(eyes) < 2 or head is None: continue
        c = sum(((arm.matrix_world @ b.head) for b in eyes[:2]), Vector()) / 2
        e = bpy.data.objects.get('EPIC_eye_TITAN') or bpy.data.objects.new('EPIC_eye_TITAN', None)
        if e.name not in scene.collection.objects: scene.collection.objects.link(e)
        e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = head.name
        bpy.context.view_layer.update(); e.matrix_world = Matrix.Translation(c); e.hide_render = True
        return e
    return None


def _hero_eye_empty(scene, o):
    from mathutils import Matrix
    c = _eye_centroid(o)
    if c is None: return None
    arm = o.find_armature()
    bone = next((b for b in HEAD_BONES if arm and b in arm.pose.bones), None)
    nm = 'EPIC_eye_' + o.name
    e = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, None)
    if e.name not in scene.collection.objects: scene.collection.objects.link(e)
    e.parent = None
    if bone: e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    bpy.context.view_layer.update(); e.matrix_world = Matrix.Translation(c); e.hide_render = True
    return e


BODY_BONES = ('上半身', 'センター', 'spine', 'Spine', 'Hips', 'hips')


def _hero_body_empty(scene, o):
    """empty at the hero's upper-body bone (fallback focus when the eyes are not visible)."""
    from mathutils import Matrix
    arm = o.find_armature()
    bone = next((b for b in BODY_BONES if arm and b in arm.pose.bones), None)
    if bone is None: return None
    nm = 'EPIC_body_' + o.name
    e = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, None)
    if e.name not in scene.collection.objects: scene.collection.objects.link(e)
    pb = arm.pose.bones[bone]
    pos = arm.matrix_world @ pb.tail
    e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone
    bpy.context.view_layer.update(); e.matrix_world = Matrix.Translation(pos); e.hide_render = True
    return e


def _titan_key_light(scene, P, titan):
    tk = bpy.data.objects.get('EPIC_titan_key')
    if tk is None:
        tk = bpy.data.objects.new('EPIC_titan_key', bpy.data.lights.new('EPIC_titan_key', 'SUN')); scene.collection.objects.link(tk)
    tk.animation_data_clear(); tk.data.animation_data_clear()
    tk.data.color = P['titan_key_color']; tk.data.angle = math.radians(8.0); tk.data.use_shadow = True
    try: tk.data.volume_factor = 0.0
    except Exception: pass
    col = bpy.data.collections.get('EPIC_titan_recv') or bpy.data.collections.new('EPIC_titan_recv')
    arm = titan.parent
    for o in list(col.objects): col.objects.unlink(o)
    for o in scene.objects:
        if o.type == 'MESH' and (o.find_armature() == arm or (o.parent == arm)):
            col.objects.link(o)
    tk.light_linking.receiver_collection = col      # EEVEE Next honours light linking
    return tk


def _tame_fx_lights(scene, k):
    """blue/purple non-EPIC lights: volume_factor *= k (FX colour stays on surfaces, not across the whole fog)"""
    out = []
    for o in scene.objects:
        if o.type != 'LIGHT' or o.name.startswith('EPIC_'): continue
        r, g, b = o.data.color
        if b > 1.15 * max(r, g) or (b > 0.9 * g and r > 1.1 * g and b > 0.5):   # blue or purple/magenta
            if not o.data.get('epic_vol_orig'): o.data['epic_vol_orig'] = o.data.volume_factor
            o.data.volume_factor = o.data['epic_vol_orig'] * k; out.append(o.name)
    return out


def extra_lights(scene, shots, specs, eyes_lookup):
    """override lights: [{name, type, shots:[idx]|'all', anchor:'camera'|'titan'|'hero:<mesh>'|'world',
    offset:[x,y,z] (camera axes: right, up, towards camera; metres; for 'world' = absolute position),
    color, energy, size, spot_deg, only:[mesh names]|'titan'|'heroes'}]  -> keyed energy per shot (0 elsewhere)."""
    from mathutils import Vector
    made = []
    for i, L in enumerate(specs):
        nm = 'EPIC_xl_' + L.get('name', str(i))
        o = bpy.data.objects.get(nm)
        if o is None:
            o = bpy.data.objects.new(nm, bpy.data.lights.new(nm, L.get('type', 'AREA'))); scene.collection.objects.link(o)
        o.animation_data_clear(); o.data.animation_data_clear(); o.constraints.clear() if hasattr(o.constraints, 'clear') else None
        for c in list(o.constraints): o.constraints.remove(c)
        d = o.data; d.color = L.get('color', (1, 1, 1))
        if d.type == 'AREA': d.size = L.get('size', 0.5)
        if d.type == 'SPOT': d.spot_size = math.radians(L.get('spot_deg', 45))
        try: d.volume_factor = L.get('volume', 0.0)
        except Exception: pass
        idx = range(len(shots)) if L.get('shots', 'all') == 'all' else L['shots']
        anchor = L.get('anchor', 'camera')
        tgt = None
        if anchor == 'titan': tgt = bpy.data.objects.get('EPIC_eye_TITAN')
        elif anchor.startswith('hero:'): tgt = eyes_lookup.get(anchor[5:])
        first = True
        for j, sh in enumerate(shots):
            on = sh.get('idx', j) in idx
            if on:
                scene.frame_set(sh['calib']); cam = scene.camera; R = cam.matrix_world.to_3x3()
                off = Vector(L.get('offset', (0.5, 0.5, 1.0)))
                if anchor == 'world': pos = off
                else:
                    base = tgt.matrix_world.translation if tgt is not None else cam.matrix_world.translation
                    pos = base + R @ off
                o.location = pos; o.keyframe_insert('location', frame=sh['start'])
                aim = (tgt.matrix_world.translation if tgt is not None else cam.matrix_world.translation + R @ Vector((0, 0, -5)))
                o.rotation_euler = (pos - aim).normalized().to_track_quat('Z', 'Y').to_euler(); o.keyframe_insert('rotation_euler', frame=sh['start'])
            d.energy = L.get('energy', 100.0) if on else 0.0; d.keyframe_insert('energy', frame=sh['start'])
        only = L.get('only')
        if only:
            col = bpy.data.collections.get(nm + '_recv') or bpy.data.collections.new(nm + '_recv')
            for ob in list(col.objects): col.objects.unlink(ob)
            if only == 'titan': src = list(bpy.data.collections['EPIC_titan_recv'].objects) if 'EPIC_titan_recv' in bpy.data.collections else []
            elif only == 'heroes': src = list(_heroines(scene))
            else: src = [bpy.data.objects[n] for n in only if n in bpy.data.objects]
            for ob in src: col.objects.link(ob)
            o.light_linking.receiver_collection = col
        for idb in (o, d): _constant(idb)
        made.append(nm)
    return made


def _face_fraction(scene, cam, o):
    """projected bbox area of the face material (颜/脸) of o, as fraction of the frame."""
    import numpy as np
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    idx = {i for i, m in enumerate(o.data.materials) if m and any(k in m.name for k in ('颜', '脸')) and not m.name.startswith('NPR_')}
    if not idx: return 0.0
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh()
    mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
    vs = set()
    for p in me.polygons:
        if mi[p.index] in idx: vs.update(p.vertices)
    co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    ev.to_mesh_clear()
    if not vs: return 0.0
    pts = co[sorted(vs)][::max(1, len(vs) // 400)]
    uv = [world_to_camera_view(scene, cam, o.matrix_world @ Vector(p.tolist())) for p in pts]
    uv = [q for q in uv if q.z > 0]
    if not uv: return 0.0
    xs = np.clip([q.x for q in uv], 0, 1); ys = np.clip([q.y for q in uv], 0, 1)
    return float((xs.max() - xs.min()) * (ys.max() - ys.min()))


def _fcurves(idb):
    ad = getattr(idb, 'animation_data', None)
    if not ad or not ad.action: return []
    try: return [(cb, fc) for l in ad.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
    except Exception: return [(ad.action, fc) for fc in ad.action.fcurves]


def _constant(idb, prefix=''):
    for _, fc in _fcurves(idb):
        if fc.data_path.startswith(prefix):
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def _backsun_dir(scene, P, cam):
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    suns = [o for o in scene.objects if o.type == 'LIGHT' and o.data.type == 'SUN' and not o.hide_render and not o.name.startswith('EPIC_')]
    sxy = P['sun_screen']
    if sxy is None:
        sxy = (0.85, 0.92)
        if suns:
            k = max(suns, key=lambda o: o.data.energy)
            to_light = (k.matrix_world.to_quaternion() @ Vector((0, 0, 1))).normalized()
            p = world_to_camera_view(scene, cam, cam.matrix_world.translation + to_light * 1000)
            if p.z > 0 and -0.3 < p.x < 1.3 and -0.3 < p.y < 1.6:
                sxy = (min(max(p.x, 0.05), 0.95), min(max(p.y, 0.70), 0.97))
            else:
                sxy = (0.85 if p.x >= 0.5 else 0.15, 0.92)
    return _screen_dir(scene, cam, *sxy), sxy


def apply_shots(scene, shots, **kw):
    """shots: [{'start','end','calib', 'P':{overrides}}]. Per-shot focus target (hero eyes, else Thanos eyes),
    close-up detection (face > closeup_frac of frame -> P_closeup overrides), per-shot backsun/disk/fog/rim keys.
    Returns per-shot report incl. 'closeup' so the caller can pass matching grade overrides."""
    from bpy_extras.object_utils import world_to_camera_view
    P0 = dict(DEFAULTS); P0.update({k: v for k, v in kw.items() if v is not None})
    heroes = list(_heroines(scene))   # visibility can be animated per shot: checked per sample frame below
    rep = dict(shots=[])
    # helpers created once
    eyes = {}
    titan = _titan_eye_empty(scene)
    for o in heroes:
        # place eye empty at the first calib frame where the hero is in frame
        for sh in shots:
            scene.frame_set(sh['calib'])
            if o.hide_render: continue
            c = _eye_centroid(o)
            if c is None: break
            p = world_to_camera_view(scene, scene.camera, c)
            if p.z > 0 and -0.05 < p.x < 1.05 and -0.05 < p.y < 1.05:
                eyes[o.name] = _hero_eye_empty(scene, o); break
        else:
            scene.frame_set(shots[0]['calib']); e = _hero_eye_empty(scene, o)
            if e: eyes[o.name] = e
    if P0['fog']: setup_fog_box(scene, P0, rep)
    if P0['backsun']: setup_backsun(scene, P0, [shots[0]['calib']], rep)
    if titan is not None: _titan_key_light(scene, P0, titan)
    rep['fx_lights_volume_scaled'] = _tame_fx_lights(scene, P0['fx_light_volume'])
    box = bpy.data.objects.get('EPIC_fog_box'); disk = bpy.data.objects.get('EPIC_sundisk'); sun = bpy.data.objects.get('EPIC_backsun')
    for ob in (box, disk):
        if ob is not None:
            for c in list(ob.constraints): ob.constraints.remove(c)
            ob.animation_data_clear()
    if sun is not None: sun.animation_data_clear()
    fogm = bpy.data.materials.get('EPIC_fog'); fog_sc = fogm.node_tree.nodes.get('Volume Scatter') if fogm else None
    if fogm and fogm.node_tree.animation_data: fogm.node_tree.animation_data_clear()
    g = bpy.data.node_groups.get('NPR_CTRL')
    focus_cons = {}   # cam name -> {target name: constraint}
    shot_dirs = []
    for sh in sorted(shots, key=lambda x: x['start']):
        P = dict(P0); P.update(sh.get('P') or {})
        scene.frame_set(sh['calib']); cam = scene.camera
        # ---- focus target
        # focus rule (round 3): a hero whose face is visible and > hero_face_min of the frame in any of 5 samples wins
        # (largest face); otherwise Thanos' eyes; otherwise the nearest hero's upper body.
        n_ = sh['end'] - sh['start']
        smp = sorted({sh['start'] + min(1, n_), sh['start'] + n_ // 4, sh['calib'], sh['start'] + 3 * n_ // 4, sh['end'] - min(1, n_)})
        best = {}
        for f in smp:
            scene.frame_set(f)
            for o in heroes:
                if o.name not in eyes or o.hide_render: continue
                fr = _face_fraction(scene, scene.camera, o)
                if fr > best.get(o.name, (0, None))[0]: best[o.name] = (fr, f)
        scene.frame_set(sh['calib']); cam = scene.camera
        vis = sorted(((fr, o) for o in heroes for fr in [best.get(o.name, (0, None))[0]] if fr > P0['hero_face_min']), key=lambda t: -t[0])
        cands = []
        for fr, o in vis:
            e = eyes[o.name]; f_at = best[o.name][1]; scene.frame_set(f_at)
            p = world_to_camera_view(scene, scene.camera, e.matrix_world.translation)
            cands.append((p.z if p.z > 0 else 1.0, o, e))
        scene.frame_set(sh['calib']); cam = scene.camera
        frac = vis[0][0] if vis else 0.0
        closeup = frac > P0['closeup_frac']
        if closeup: P.update(P0['closeup']); P.update(sh.get('P') or {})   # explicit shot overrides win
        body = None
        if not cands:
            for o in heroes:
                if o.hide_render: continue
                e = _hero_body_empty(scene, o)
                if e is None: continue
                p = world_to_camera_view(scene, cam, e.matrix_world.translation)
                if p.z > 0 and -0.1 < p.x < 1.1 and -0.1 < p.y < 1.1 and (body is None or p.z < body[0]): body = (p.z, o, e)
        tgt = None; titan_shot = False
        fo = P.get('focus')                    # override: 'hero:<mesh name>' | 'titan' | 'none'
        if fo == 'titan': cands = []
        elif fo and fo.startswith('hero:'):
            nm = fo[5:]; o = bpy.data.objects.get(nm)
            if o is not None:
                e = eyes.get(nm) or _hero_eye_empty(scene, o)
                if e is not None:
                    eyes[nm] = e; p = world_to_camera_view(scene, cam, e.matrix_world.translation); cands = [(p.z if p.z > 0 else 1.0, o, e)]
        if cands and fo != 'none': tgt = (cands[0][2], cands[0][0])
        if tgt is None and titan is not None and fo != 'none':
            p = world_to_camera_view(scene, cam, titan.matrix_world.translation)
            if p.z > 0 and -0.1 < p.x < 1.1 and -0.1 < p.y < 1.1: tgt = (titan, p.z); titan_shot = True
        if tgt is None and body is not None and fo != 'none': tgt = (body[2], body[0])
        # Thanos frontal warm key whenever his head is in frame
        tk = bpy.data.objects.get('EPIC_titan_key')
        if tk is not None and titan is not None:
            from mathutils import Matrix as _M
            th = titan.matrix_world.translation; p = world_to_camera_view(scene, cam, th)
            on = P['titan_key'] and p.z > 0 and -0.1 < p.x < 1.1 and -0.1 < p.y < 1.1
            to_cam = (cam.matrix_world.translation - th).normalized()
            up = cam.matrix_world.to_3x3().col[1].normalized()
            d = _M.Rotation(math.radians(P['titan_key_side']), 3, up) @ to_cam
            side = d.cross(up).normalized()
            d = (_M.Rotation(math.radians(-P['titan_key_up']), 3, side) @ d).normalized()   # direction towards the light
            tk.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); tk.keyframe_insert('rotation_euler', frame=sh['start'])
            tk.data.energy = P['titan_key_strength'] if on else 0.0; tk.data.keyframe_insert('energy', frame=sh['start'])
        if titan_shot: P.update(P0['titan']); P.update(sh.get('P') or {})          # Thanos-only shots: gentler backlight (gold armour blooms easily)
        info = dict(start=sh['start'], end=sh['end'], calib=sh['calib'], camera=cam.name, face_frac=round(frac, 3), closeup=closeup,
                    titan=titan_shot)
        if P['dof'] and tgt is not None:
            e, dist = tgt
            fe = bpy.data.objects.get('EPIC_focus_' + cam.name) or bpy.data.objects.new('EPIC_focus_' + cam.name, None)
            if fe.name not in scene.collection.objects: scene.collection.objects.link(fe)
            fe.parent = None; fe.hide_render = True
            cons = focus_cons.setdefault(cam.name, {})
            if not cons:
                for c in list(fe.constraints): fe.constraints.remove(c)
                fe.animation_data_clear()
            if e.name not in cons:
                c = fe.constraints.new('COPY_LOCATION'); c.name = 'EPIC_to_' + e.name; c.target = e; c.influence = 0.0
                cons[e.name] = c
                c.keyframe_insert('influence', frame=scene.frame_start - 1)   # off before its first shot
            for nm, c in cons.items():
                c.influence = 1.0 if nm == e.name else 0.0
                c.keyframe_insert('influence', frame=sh['start'])
            # f-stop: open, but keep the subject depth sharp
            f_m = cam.data.lens / 1000.0; coc = cam.data.sensor_width / 1000.0 / 1500.0
            if 'fstop' in (sh.get('P') or {}): fst = float(P['fstop'])          # explicit per-shot f-stop
            else: fst = round(min(P['fstop_max'], max(P['fstop'], P['focus_depth'] * f_m * f_m / (2 * coc * dist * dist))), 2)
            d = cam.data.dof; d.use_dof = True; d.focus_object = fe
            for cb, fc in _fcurves(cam.data):
                if fc.data_path == 'dof.focus_distance': fc.mute = True
            d.aperture_fstop = fst; d.keyframe_insert('aperture_fstop', frame=sh['start'])
            info.update(focus=e.name, dist=round(dist, 3), fstop=fst)
        # ---- backsun / rim / fog per shot
        if sun is not None:
            dvec, sxy = _backsun_dir(scene, P, cam)
            sun.rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler(); sun.keyframe_insert('rotation_euler', frame=sh['start'])
            sun.data.energy = P['sun_strength']; sun.data.keyframe_insert('energy', frame=sh['start'])
            shot_dirs.append((sh, dvec))
            info.update(sun_screen=[round(v, 3) for v in sxy])
            if g is not None:
                for i, v in enumerate(dvec):
                    g.nodes['KeyDir'].inputs[i].default_value = v
                    g.nodes['KeyDir'].inputs[i].keyframe_insert('default_value', frame=sh['start'])
                g.nodes['Rim'].outputs[0].default_value = g.get('npr_rim', 1.4) * P['rim_boost']
                g.nodes['Rim'].outputs[0].keyframe_insert('default_value', frame=sh['start'])
        if fog_sc is not None:
            fog_sc.inputs['Density'].default_value = P['fog_density']
            fog_sc.inputs['Density'].keyframe_insert('default_value', frame=sh['start'])
            info.update(fog=P['fog_density'])
        rep['shots'].append(info)
    # ---- bake per-frame positions that follow the active camera (fog box, sun disk)
    D = 0.9 * P0['vol_end']
    rep['per_frame'] = {}
    by_start = {x['start']: x for x in rep['shots']}
    for sh, dvec in (shot_dirs or [(s2, None) for s2 in shots]):
        # camera motion per frame: rotation angle + translation seen from the focus distance (deg/frame)
        # fast = camera rotation p90 > fast_deg deg/frame (moves an at-infinity sun across the frame), or the focused
        # subject slides > fast_pan of the frame width per frame (translation / focus distance / horizontal FOV)
        rots, pans, prev = [], [], None
        dist = by_start[sh['start']].get('dist') or 5.0
        for f in range(sh['start'], sh['end'] + 1):
            scene.frame_set(f); cam = scene.camera; m = cam.matrix_world.copy()
            if prev is not None:
                rots.append(math.degrees(prev.to_quaternion().rotation_difference(m.to_quaternion()).angle))
                fov = 2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens)
                pans.append((m.translation - prev.translation).length / max(dist, 0.3) / fov)
            prev = m
        p90 = lambda v: sorted(v)[int(0.9 * (len(v) - 1))] if v else 0.0
        rot90, pan90 = p90(rots), p90(pans)
        fast = rot90 > P0['fast_deg'] or pan90 > P0['fast_pan']
        info = by_start[sh['start']]; info.update(rot_p90=round(rot90, 3), pan_p90=round(pan90, 4), fast=fast)
        if disk is not None:
            disk.hide_render = fast; disk.keyframe_insert('hide_render', frame=sh['start'])
        for f in range(sh['start'], sh['end'] + 1):
            scene.frame_set(f); cam = scene.camera; cl = cam.matrix_world.translation.copy()
            if box is not None: box.location = cl; box.keyframe_insert('location', frame=f)
            if disk is not None and dvec is not None:
                disk.location = cl + dvec * D; disk.keyframe_insert('location', frame=f)
                if f == sh['start']:
                    disk.rotation_euler = (-dvec).to_track_quat('Z', 'Y').to_euler(); disk.keyframe_insert('rotation_euler', frame=f)
            if dvec is not None:
                q = world_to_camera_view(scene, cam, cl + dvec * 1000.0)
                vis = q.z > 0 and -0.05 < q.x < 1.05 and -0.05 < q.y < 1.05
                rep['per_frame'][f] = dict(xy=(round(q.x, 4), round(q.y, 4)), vis=bool(vis), fast=fast, titan=info.get('titan', False))
    tk = bpy.data.objects.get('EPIC_titan_key')
    for idb in [sun, sun.data if sun else None, fogm.node_tree if fogm else None, tk, tk.data if tk else None] + \
               [bpy.data.objects.get('EPIC_focus_' + c) for c in focus_cons]:
        if idb is not None: _constant(idb)
    if g is not None:   # only the channels we keyed
        _constant(g, 'nodes["KeyDir"]'); _constant(g, 'nodes["Rim"]')
    for c in focus_cons:   # camera data: ONLY our f-stop keys; lens/shift/clip animation must stay untouched
        _constant(scene.objects[c].data, 'dof.aperture_fstop')
    if disk is not None: _constant(disk, 'rotation'); _constant(disk, 'hide')
    scene.frame_set(shots[0]['calib'])
    if P0.get('extra_lights'):
        rep['extra_lights'] = extra_lights(scene, shots, P0['extra_lights'], {k: v for k, v in eyes.items()})
    scene.frame_set(shots[0]['calib'])
    print('EPIC_LIGHT_SHOTS ' + json.dumps(rep, ensure_ascii=False, default=str))
    return rep


def _cli():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--save'); ap.add_argument('--frames')
    for a, t in (('fstop', float), ('focus-depth', float), ('fog', float), ('fog-aniso', float), ('vol-end', float), ('sun-strength', float),
                 ('disk', float), ('rim-boost', float), ('key-scale', float)):
        ap.add_argument('--' + a, type=t)
    ap.add_argument('--sun-screen'); ap.add_argument('--no-dof', action='store_true'); ap.add_argument('--no-fog', action='store_true')
    ap.add_argument('--no-backsun', action='store_true')
    a = ap.parse_args(argv)
    kw = dict(fstop=a.fstop, focus_depth=a.focus_depth, fog_density=a.fog, fog_aniso=a.fog_aniso, vol_end=a.vol_end, sun_strength=a.sun_strength,
              disk_strength=a.disk, rim_boost=a.rim_boost, key_scale=a.key_scale,
              dof=not a.no_dof, fog=not a.no_fog, backsun=not a.no_backsun)
    if a.frames: kw['frames'] = [int(x) for x in a.frames.split(',')]
    if a.sun_screen: kw['sun_screen'] = tuple(float(x) for x in a.sun_screen.split(','))
    apply(bpy.context.scene, **kw)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, copy=True, relative_remap=True)


if __name__ == '__main__':
    _cli()
