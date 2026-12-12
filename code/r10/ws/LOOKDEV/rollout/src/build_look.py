# Blender -b IN.blend --disable-autoexec --python build_look.py -- TAG OUT.blend [--only-frames f1,f2,...]
# Per shot (camera cut): npr_heroines -> epic_light.apply_shots -> epic_grade(shots) -> per-frame sun keys; saves OUT.blend
# and OUT.json (shot table). Global defaults: LOOK below. Per-segment / per-shot overrides and extra lights:
# rollout/overrides/<TAG>.json (see rollout/OVERRIDES.md). --only-frames builds only the shots containing those
# frames (fast preview; shot numbers stay those of the full segment).
import bpy, sys, os, json, time, copy
a = sys.argv[sys.argv.index('--') + 1:]
TAG, OUT = a[0], a[1]
ONLY = [int(x) for x in a[a.index('--only-frames') + 1].split(',')] if '--only-frames' in a else None
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(here, '../../../../src')))
sys.path.insert(0, here)
import npr_heroines, epic_light, epic_grade, wanzhou_highlights, wanzhou_revision, shots as shotmod

COOL_SEGS = {'A1': 1.7, 'A2': 1.7, 'SEG2': 1.7, 'SEG4': 1.7}   # stormy blue-grey, strongest on these four
LOOK = dict(   # conservative global defaults (look2, 2026-12-10 evening)
    npr=dict(hair_lit=1.0, hair_white=0.55),
    light=dict(fog_density=0.0015, fstop=4.0, focus_depth=0.30, disk=False, sun_strength=5.0,
               closeup_frac=0.06, hero_face_min=0.005, closeup=dict(fog_density=0.001), titan=dict(sun_strength=2.5),
               titan_key=True, titan_key_strength=3.0, fx_light_volume=0.15),
    grade=dict(streak=0.3, ghosts=0.5, bloom=0.5, beams=0.6, contrast=1.15, strength=1.0, cool=1.0, sunglow=1.5,
               hi_tint=(1.04, 1.0, 0.95), lo_tint=(0.90, 0.95, 1.06)),
    grade_closeup=dict(strength=0.7, contrast=1.22),
    grade_titan=dict(strength=0.8, bloom=0.4),
)


def merge(dst, src):
    for k, v in (src or {}).items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict): merge(dst[k], v)
        else: dst[k] = v
    return dst


ovp = os.path.join(here, '..', 'overrides', f'{TAG}.json')
OV = json.load(open(ovp)) if os.path.exists(ovp) else {}
LOOK = merge(copy.deepcopy(LOOK), OV.get('look'))
t0 = time.time()
s = bpy.context.scene
sh = shotmod.detect_shots(s)
starts = sorted({x['start'] for x in sh} | {m.frame for m in s.timeline_markers if m.camera and s.frame_start < m.frame <= s.frame_end})
shots = []
for i, st in enumerate(starts):
    en = (starts[i + 1] - 1) if i + 1 < len(starts) else s.frame_end
    shots.append(dict(idx=i, start=st, end=en, calib=st + (en - st) // 2))


def shot_ov(x):
    """overrides for shot x: keys '<idx>' or 'f<frame inside the shot>'"""
    o = {}
    for k, v in (OV.get('shots') or {}).items():
        if (k.isdigit() and int(k) == x['idx']) or (k.startswith('f') and x['start'] <= int(k[1:]) <= x['end']): merge(o, v)
    return o


for x in shots:
    x['ov'] = shot_ov(x); x['P'] = x['ov'].get('light', {})
if ONLY:
    shots = [x for x in shots if any(x['start'] <= f <= x['end'] for f in ONLY)]
rep = dict(tag=TAG, input=bpy.data.filepath, range=[s.frame_start, s.frame_end], overrides=ovp if OV else None,
           shots=[{k: v for k, v in x.items() if k != 'P'} for x in shots], only_frames=ONLY)
# ---- early set/scale (Lor): items with "early": true run before NPR/EPIC calibration ----
def _early_resolve(path):
    assert path.startswith('bpy.data.'), path
    oe, at = path.rsplit('.', 1); return eval(oe, {'bpy': bpy}), at
for _it in (OV.get('set') or []):
    if not _it.get('early'): continue
    _o, _a = _early_resolve(_it['path']); _per = _it.get('shots') or {}
    if not _per: setattr(_o, _a, _it['value']); continue
    for _x in shots:
        _v = next((v for k, v in _per.items() if k == str(_x['idx']) or (k.startswith('f') and _x['start'] <= int(k[1:]) <= _x['end'])), _it['value'])
        setattr(_o, _a, _v); _o.keyframe_insert(_a, frame=_x['start'])
    _ad = _o.id_data.animation_data
    if _ad and _ad.action:
        _dp = _o.path_from_id(_a) if _o is not _o.id_data else _a
        for _l in _ad.action.layers:
            for _st in _l.strips:
                _cb = _st.channelbag(_ad.action_slot)
                for _fc in (_cb.fcurves if _cb else []):
                    if _fc.data_path == _dp:
                        for _k in _fc.keyframe_points: _k.interpolation = 'CONSTANT'
for _it in (OV.get('scale') or []):
    if not _it.get('early'): continue
    _it['_defer_early'] = True   # handled by the late pass below but flagged; scale has no calibration dependency issue
r = npr_heroines.apply(s, calib_map={x['start']: x['calib'] for x in shots}, **LOOK['npr'])
lref = {k: v['lref'] for k, v in r['lref'].items()}
mul = {x['start']: x['ov'].get('npr', {}).get('lref_mul', 1.0) for x in shots}
if any(m != 1.0 for m in mul.values()):                    # per-shot character brightness: lref_mul>1 = brighter
    npr_heroines.set_lref({k: v / mul.get(k, 1.0) for k, v in lref.items()})
rep['npr'] = dict(objects=list(r['objects']), lref={str(k): round(v, 4) for k, v in lref.items()},
                  lref_mul={str(k): v for k, v in mul.items() if v != 1.0})
LL = dict(LOOK['light']); LL['extra_lights'] = OV.get('lights')
lr = epic_light.apply_shots(s, shots, **LL)
info = {x['start']: x for x in lr['shots']}
G = dict(LOOK['grade']); G['cool'] = COOL_SEGS.get(TAG, G['cool'])
gshots = []
for x in shots:
    P = dict(LOOK['grade_closeup'] if info[x['start']]['closeup'] else LOOK['grade_titan'] if info[x['start']].get('titan') else {})
    P.update(x['ov'].get('grade', {}))
    gshots.append(dict(start=x['start'], calib=x['calib'], P=P))
gr = epic_grade.apply(s, shots=gshots, **G)
# per-frame: beam source / warm patch / sun glow follow the projected back-sun (off when out of frame);
# fast shots: beams x0.3, no ghosts
pshot = {x['start']: dict(G, **x['P']) for x in gshots}
st_sorted = sorted(pshot)
pf = {}
# Lor 2026-12-11 (look2 flicker fix): the on/off `vis` flag toggled beams/warm patch with CONSTANT keys whenever a
# shaking camera moved the sun across the frame edge (SEG4 f1906-1920). Use a soft edge weight (1 inside the frame,
# 0 at 0.15 frame outside) smoothed over +-3 frames inside the shot.
_pfr = {int(f): d for f, d in lr.get('per_frame', {}).items()}
def _w(d):
    if not d['vis'] and not (-0.15 < d['xy'][0] < 1.15 and -0.15 < d['xy'][1] < 1.15): return 0.0
    x, y = d['xy']; o = max(0.0, -x, x - 1, -y, y - 1); return max(0.0, 1.0 - o / 0.15)
_wr = {f: _w(d) for f, d in _pfr.items()}
_wsm = {}
for f in _pfr:
    st = max(x for x in st_sorted if x <= f)
    nb = [_wr[g] for g in range(f - 3, f + 4) if g in _wr and max(x for x in st_sorted if x <= g) == st]
    _wsm[f] = sum(nb) / len(nb)
for f, d in _pfr.items():
    st = max(x for x in st_sorted if x <= f); P = dict(epic_grade.DEFAULTS); P.update(pshot[st]); k = P['strength']
    vis = _wsm[f]
    pf[f] = dict(xy=d['xy'], vis=vis > 0, beam=vis * 0.6 * k * P['beams'] * (0.3 if d['fast'] else 1.0),
                 ghost=0.0 if d['fast'] else 0.30 * k * P['ghosts'], warm=vis * 0.85 * k)
epic_grade.key_frames(s, s.node_tree, pf)

# ---- generic "set" overrides (Lor, 2026-12-10): scene-owned values the EPIC layer can't reach ----
# "set": [{"path": "bpy.data....<attr>", "value": V, "shots": {"<idx>|f<frame>": V2, ...}}]
def _resolve(path):
    assert path.startswith('bpy.data.'), path
    owner_expr, attr = path.rsplit('.', 1)
    return eval(owner_expr, {'bpy': bpy}), attr

def _const_keys(owner, attr):
    idb = owner.id_data
    ad = idb.animation_data
    if not ad or not ad.action: return
    dp = owner.path_from_id(attr) if owner is not idb else attr
    for l in ad.action.layers:
        for st in l.strips:
            cb = st.channelbag(ad.action_slot)
            if not cb: continue
            for fc in cb.fcurves:
                if fc.data_path == dp:
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

set_log = []
for it in (OV.get('set') or []):
    if it.get('early'): set_log.append(dict(path=it['path'], value=it['value'], early=True)); continue
    owner, attr = _resolve(it['path'])
    base = it['value']
    setattr(owner, attr, base)
    per = it.get('shots') or {}
    if per:
        allsh = shots
        def _val(x):
            for k, v in per.items():
                if k == str(x['idx']) or (k.startswith('f') and x['start'] <= int(k[1:]) <= x['end']): return v
            return base
        for x in allsh:
            setattr(owner, attr, _val(x)); owner.keyframe_insert(attr, frame=x['start'])
        _const_keys(owner, attr)
    set_log.append(dict(path=it['path'], value=base, shots=per))
rep['set'] = set_log

# ---- "grade_bypass": [[a,b], ...] frame ranges where the EPIC grade is neutral (Lor 2026-12-10) ----
# keeps upstream negative/white-flash/FX frames intact; values restored at b+1.
NEUTRAL = [('EPIC_cool', 2, (1, 1, 1, 1)), ('EPIC_cdl', 'Color Power', (1, 1, 1, 1)), ('EPIC_cdl', 'Color Slope', (1, 1, 1, 1)),
           ('EPIC_sat', 'Saturation', 1.0), ('EPIC_bloom_add', 0, 0.0), ('EPIC_streak_add', 0, 0.0), ('EPIC_ghost_add', 0, 0.0),
           ('EPIC_beam_add', 0, 0.0), ('EPIC_sunglow', 2, (0, 0, 0, 1)), ('EPIC_hi_fac', 1, 0.0), ('EPIC_lo_fac', 1, 0.0),
           ('EPIC_sunwarm_fac', 1, 0.0), ('EPIC_dispersion', 'Dispersion', 0.0), ('EPIC_vig_level', 3, 1.0)]
bp_log = []
cnt = s.node_tree
for a_, b_ in (OV.get('grade_bypass') or []):
    a_, b_ = int(a_), int(b_)
    for nm, inp, val in NEUTRAL:
        n = cnt.nodes.get(nm) if cnt else None
        if n is None: continue
        try: sock = n.inputs[inp]
        except Exception: continue
        if not hasattr(sock, 'default_value'): continue
        s.frame_set(b_ + 1); after = sock.default_value[:] if hasattr(sock.default_value, '__len__') else sock.default_value
        dp = sock.path_from_id('default_value'); ad = cnt.animation_data
        if ad and ad.action:   # drop existing keys inside the bypass range
            for l in ad.action.layers:
                for st in l.strips:
                    cb = st.channelbag(ad.action_slot)
                    if not cb: continue
                    for fc in cb.fcurves:
                        if fc.data_path == dp:
                            for k in [k for k in fc.keyframe_points if a_ <= round(k.co[0]) <= b_][::-1]: fc.keyframe_points.remove(k)
        v = val[:len(sock.default_value)] if hasattr(sock.default_value, '__len__') else val
        for f in (a_, b_):
            sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
        sock.default_value = after; sock.keyframe_insert('default_value', frame=b_ + 1)
        _const_keys(sock, 'default_value')
    bp_log.append([a_, b_])
rep['grade_bypass'] = bp_log

# ---- "gain_keys": in-shot linearly interpolated RGB gain on top of the shot grade (Lor 2026-12-10) ----
# "gain_keys": [[frame, [r,g,b]], ...]  frames are scene frames; keys inside one shot are interpolated linearly,
# the first/last gain is held to the shot start/end; other shots untouched.
gk_log = []
_cool = cnt.nodes.get('EPIC_cool') if cnt else None
if _cool is not None and OV.get('gain_keys'):
    sock = _cool.inputs[2]; dp = sock.path_from_id('default_value')
    by_shot = {}
    for f, g in OV['gain_keys']:
        x = next((x for x in shots if x['start'] <= int(f) <= x['end']), None)
        if x: by_shot.setdefault(x['start'], (x, []))[1].append((int(f), g))
    for st0, (x, ks) in by_shot.items():
        ks.sort()
        s.frame_set(x['start']); base = tuple(sock.default_value)
        pts = [(x['start'], ks[0][1])] + ks + [(x['end'], ks[-1][1])]
        for f, g in pts:
            sock.default_value = (base[0] * g[0], base[1] * g[1], base[2] * g[2], base[3]); sock.keyframe_insert('default_value', frame=f)
        ad = cnt.animation_data
        for l in ad.action.layers:
            for stp in l.strips:
                cb = stp.channelbag(ad.action_slot)
                for fc in (cb.fcurves if cb else []):
                    if fc.data_path == dp:
                        for k in fc.keyframe_points:
                            if x['start'] <= round(k.co[0]) <= x['end']: k.interpolation = 'LINEAR'
                            elif round(k.co[0]) > x['end']: pass
        # the key right after the shot end must start the next shot sharply: insert hold at end already done
        gk_log.append(dict(shot=x['idx'], keys=ks))
rep['gain_keys'] = gk_log

# ---- "black": per-shot black lift via EPIC_cdl Offset (Lor 2026-12-10) ----
# "black": {"<shot idx>|f<frame>": 0.02, ...}   constant per shot; unlisted shots keep 0
bl_log = []
_cdl = cnt.nodes.get('EPIC_cdl') if cnt else None
if _cdl is not None and OV.get('black'):
    oi = next(i for i, x in enumerate(_cdl.inputs) if x.name == 'Offset' and hasattr(x, 'default_value') and hasattr(x.default_value, '__len__'))
    sock = _cdl.inputs[oi]
    for x in shots:
        v = next((v for k, v in OV['black'].items() if k == str(x['idx']) or (k.startswith('f') and x['start'] <= int(k[1:]) <= x['end'])), 0.0)
        sock.default_value = (v, v, v, 1.0)[:len(sock.default_value)]; sock.keyframe_insert('default_value', frame=x['start'])
        bl_log.append([x['idx'], v])
    _const_keys(sock, 'default_value')
rep['black'] = bl_log

# ---- "scale": rescale an existing (possibly animated) scene value, incl. all its keyframes ----
# {"path": "bpy.data....<attr>", "mul": 0.25}            scalar or per-channel multiply
# {"path": "...", "lerp_to": [1,1,1,1], "t": 0.5}       pull value/keys toward a target by t
def _xf(v, it, i=None):
    if 'mul' in it:
        m = it['mul']; return v * (m[i] if isinstance(m, (list, tuple)) and i is not None else m)
    tgt = it['lerp_to']; tt = it.get('t', 0.5)
    g = tgt[i] if isinstance(tgt, (list, tuple)) and i is not None else tgt
    return v + (g - v) * tt

scale_log = []
for it in (OV.get('scale') or []):
    owner, attr = _resolve(it['path'])
    cur = getattr(owner, attr)
    if hasattr(cur, '__len__'):
        setattr(owner, attr, [_xf(cur[i], it, i) for i in range(len(cur))])
    else:
        setattr(owner, attr, _xf(cur, it))
    nkeys = 0
    idb = owner.id_data; ad = idb.animation_data
    if ad and ad.action:
        dp = owner.path_from_id(attr) if owner is not idb else attr
        for l in ad.action.layers:
            for st in l.strips:
                cb = st.channelbag(ad.action_slot)
                if not cb: continue
                for fc in cb.fcurves:
                    if fc.data_path != dp: continue
                    for k in fc.keyframe_points:
                        for pt in (k.co, k.handle_left, k.handle_right):
                            pt[1] = _xf(pt[1], it, fc.array_index if hasattr(cur, '__len__') else None)
                        nkeys += 1
                    fc.update()
    scale_log.append(dict(path=it['path'], keys=nkeys, **{k: v for k, v in it.items() if k != 'path'}))
rep['scale'] = scale_log
rep['light'] = lr['shots']; rep['cool'] = G['cool']; rep['grade'] = gr.get('keyed')
rep['fast_shots'] = [x['start'] for x in lr['shots'] if x.get('fast')]
rep['fx_lights_volume_scaled'] = lr.get('fx_lights_volume_scaled'); rep['extra_lights'] = lr.get('extra_lights')
rep['wanzhou_materials'] = wanzhou_highlights.apply(s, rep['npr'])
rep['wanzhou_revision'] = wanzhou_revision.apply(s, TAG)
s.frame_set(shots[0]['start'])
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True, compress=True)
rep['build_s'] = round(time.time() - t0, 1)
json.dump(rep, open(OUT[:-6] + '.json', 'w'), ensure_ascii=False, indent=1, default=str)
print('BUILD_OK', TAG, len(shots), 'shots', rep['build_s'], 's')
