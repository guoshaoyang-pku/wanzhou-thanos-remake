"""S25: Lindverne lowers her sword while the Titan reads. Blender 4.5."""
import math

import bpy
from mathutils import Matrix, Quaternion, Vector

START, END = 852, 954
TRACK = 'S25 Lindverne reads'
Z = Vector((0, 0, 1))

# Frame, horizontal position, body yaw, forward lean, right foot lift,
# sword direction (world). Poses follow source f852, 870, 900, 930, 954.
POSES = (
    (852, .234, 54, 23, .14, (-.63, .57, .53)),
    (861, .236, 79, 42, .19, (-.68, .54, .50)),
    (873, .241, 77, 40, .21, (-.68, .54, .50)),
    (883, .248, 55, 24, .19, (-.25, -.86, .41)),
    (894, .257, 37, 10, .15, (.17, -.93, .30)),
    (903, .266, 26, 8, .13, (.28, -.96, .04)),
    (913, .269, 18, 2, .06, (-.62, -.75, -.23)),
    (923, .263, 15, -1, .00, (-.88, .36, -.30)),
    (938, .262, 17, 0, .00, (-.88, .36, -.30)),
    (954, .261, 16, 0, .00, (-.88, .36, -.30)),
)


def update():
    bpy.context.view_layer.update()


def key(owner, prop, frame):
    owner.keyframe_insert(data_path=prop, frame=frame, group='Read the paper')


def overlay(obj):
    """Keep the original complete action underneath a shot-limited NLA layer."""
    ad = obj.animation_data_create()
    old = ad.action
    if old:
        oldslot = ad.action_slot
        track = ad.nla_tracks.new()
        track.name = 'Original ' + obj.name
        first, _ = old.frame_range
        strip = track.strips.new(track.name, math.floor(first), old)
        if oldslot:
            strip.action_slot = oldslot
        strip.extrapolation = ad.action_extrapolation
        strip.blend_type = ad.action_blend_type
        strip.influence = ad.action_influence
    action = bpy.data.actions.new(TRACK + ' ' + obj.name)
    ad.action = action
    return action


def finish(obj, action):
    ad = obj.animation_data
    slot = ad.action_slot
    ad.action = None
    track = ad.nla_tracks.new()
    track.name = TRACK
    strip = track.strips.new(TRACK, START, action)
    if slot:
        strip.action_slot = slot
    strip.extrapolation = 'NOTHING'
    strip.use_auto_blend = False
    # A single-key action must span the shot as well.
    strip.action_frame_start = START
    strip.action_frame_end = END
    strip.frame_start = START
    strip.frame_end = END


def model_rotation(pb, xyz, f):
    rest = pb.bone.matrix_local.to_quaternion()
    x, y, z = map(math.radians, xyz)
    q = Quaternion(Z, z) @ Quaternion((0, 1, 0), y) @ Quaternion((1, 0, 0), x)
    pb.rotation_quaternion = rest.inverted() @ q @ rest
    key(pb, 'rotation_quaternion', f)


def arm_pose(rig, side, wrist, pole, frame):
    """Fit the FK elbow to the animated grip; use the forearm tail, not the constrained wrist."""
    up, fore = [rig.pose.bones[side + n] for n in ('腕', 'ひじ')]
    shoulder = rig.matrix_world @ up.head
    axis = wrist - shoulder
    d = axis.length
    axis.normalize()
    scale = rig.matrix_world.to_scale().x
    u, l = scale * up.bone.length, scale * fore.bone.length
    d = max(abs(u-l) + .002, min(u+l-.002, d))
    side_vec = pole - axis * pole.dot(axis)
    side_vec.normalize()
    longitudinal = (u*u - l*l + d*d) / (2*d)
    elbow = shoulder + axis * longitudinal + side_vec * math.sqrt(max(0, u*u-longitudinal*longitudinal))
    end = shoulder + d*axis
    for bone, dest in ((up, elbow), (fore, end)):
        target = rig.matrix_world.inverted() @ dest - bone.head
        swing = (bone.tail - bone.head).rotation_difference(target)
        m = (swing.to_matrix() @ bone.matrix.to_3x3()).to_4x4()
        m.translation = bone.head
        bone.matrix = m
        key(bone, 'rotation_quaternion', frame)
        update()
    return end


def blade_rotation(direction):
    x = -Vector(direction).normalized()
    z = (Z - x * x.dot(Z)).normalized()
    return Matrix((x, z.cross(x), z)).transposed().to_quaternion()


def apply(scene, tag):
    if tag != 'SEG2':
        return
    o = scene.objects
    root = o['SB_LINDVERNE']
    if any(t.name == TRACK for t in root.animation_data.nla_tracks):
        return
    rig, body = o['林德薇恩_arm'], o['林德薇恩_mesh']
    small, blade = o['德蕾琪娜_mesh'], o['武器_mesh.001']
    grip, socket = o['SEG2 LIND sword right grip driver'], o['SEG2 LIND right wrist socket']
    original_frame = scene.frame_current
    scene.frame_set(START)
    socket_offset = grip.matrix_world.inverted() @ socket.matrix_world.translation
    cam = o['S25 exchange']
    scale = .88
    depth = 3.41
    objects = (root, rig, body, small, blade, grip)
    actions = {obj: overlay(obj) for obj in objects}
    bones = rig.pose.bones
    for obj in (body, small, blade):
        for f in (START, END):
            obj.hide_render = obj == small
            key(obj, 'hide_render', f)
    for f, screen_x, yaw, lean, lift, direction in POSES:
        scene.frame_set(f)
        q = Quaternion(Z, math.radians(yaw))
        root.location = (cam.location.x + (screen_x-.5)*depth*36/cam.data.lens,
                         cam.location.y+depth, -.005)
        root.rotation_quaternion = q
        root.scale = (scale,)*3
        for prop in ('location', 'rotation_quaternion', 'scale'):
            key(root, prop, f)
        # Unwind from the driving stance, keeping the supporting left foot flat.
        for name, angles in [('上半身', (lean*.50, 3, -4)), ('上半身2', (lean*.32, 2, -5)),
                             ('首', (-lean*.28, -2, -4)), ('頭', (-lean*.23, 2, -3))]:
            model_rotation(bones[name], angles, f)
        for side, delta in [('左', (.06, -.06, 0)), ('右', (-.09, .05+lift*.56, lift))]:
            foot = bones[side+'足ＩＫ']
            foot.location = foot.bone.matrix_local.to_quaternion().inverted() @ Vector(delta)
            key(foot, 'location', f)
            model_rotation(foot, (-lift*110, 0, 0), f)
        for side, sign in [('L', 1), ('R', -1)]:
            model_rotation(bones[f'Ctr_B{side}_Hair_01'],
                           (lean*.65, sign*4, sign*3*math.sin((f-852)*.11)), f)
        update()
        local_right = Vector((-.15, -.19, .89+lift*.79))
        wrist = rig.matrix_world @ local_right
        right = arm_pose(rig, '右', wrist, q @ Vector((-.6,.25,-.3)), f)
        gq = blade_rotation(direction)
        grip.location = right - gq @ (socket_offset * scale)
        grip.rotation_quaternion = gq
        grip.scale = (scale,)*3
        for prop in ('location', 'rotation_quaternion', 'scale'):
            key(grip, prop, f)
        # Her free hand draws in toward her hip as the blade settles.
        left = rig.matrix_world @ Vector((.22, -.07-lift*.38, .97+lift*.20))
        arm_pose(rig, '左', left, q @ Vector((.6,.15,-.20)), f)
        model_rotation(bones['左手首'], (7,-10,3), f)
        update()
    for obj, action in actions.items():
        finish(obj, action)
    scene.frame_set(original_frame)
    print('S25_LINDVERNE_OK', START, END)
