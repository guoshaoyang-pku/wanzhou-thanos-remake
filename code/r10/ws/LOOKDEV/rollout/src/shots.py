"""Shot (camera cut) detection for a segment blend: per-frame active camera (markers honoured by frame_set),
camera world matrix and lens; a cut = camera object change, or a transform/lens jump far above the local motion.
Importable (detect_shots(scene)) or CLI: Blender -b X.blend --python shots.py  -> prints SHOTS json."""
import bpy, json, math


def detect_shots(scene, min_len=3):
    fs, fe = scene.frame_start, scene.frame_end
    rec = []
    for f in range(fs, fe + 1):
        scene.frame_set(f); c = scene.camera
        m = c.matrix_world.copy()
        rec.append((f, c.name, m.translation.copy(), m.to_quaternion(), c.data.lens))
    steps = [0.0]
    for i in range(1, len(rec)):
        steps.append((rec[i][2] - rec[i - 1][2]).length)
    cuts = [fs]
    for i in range(1, len(rec)):
        f, cn, t, q, lens = rec[i]
        _, cn0, t0, q0, lens0 = rec[i - 1]
        loc = sorted(steps[max(1, i - 6):i] + steps[i + 1:i + 7]) or [0]
        med = loc[len(loc) // 2]
        ang = math.degrees(q0.rotation_difference(q).angle)
        jump = (t - t0).length
        if cn != cn0 or (jump > max(0.25, 8 * med) ) or ang > 12 or abs(lens - lens0) > 0.15 * lens0:
            if f - cuts[-1] >= min_len: cuts.append(f)
    shots = []
    for i, a in enumerate(cuts):
        b = (cuts[i + 1] - 1) if i + 1 < len(cuts) else fe
        shots.append(dict(start=a, end=b, camera=rec[a - fs][1]))
    return shots


if __name__ == '__main__':
    s = bpy.context.scene
    sh = detect_shots(s)
    print('SHOTS ' + json.dumps(dict(file=bpy.data.filepath, range=[s.frame_start, s.frame_end], n=len(sh), shots=sh,
          markers=[(m.frame, m.camera.name if m.camera else None) for m in s.timeline_markers],
          titan_bones=[b.name for o in s.objects if o.type == 'ARMATURE' and 'TITAN' in o.name for b in o.pose.bones if 'head' in b.name.lower() or 'eye' in b.name.lower()][:10]), ensure_ascii=False))
