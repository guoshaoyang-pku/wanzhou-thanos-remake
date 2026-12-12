import json, sys
ov = json.load(open(sys.argv[1]))
mul = {1:0.85, 2:0.9, 3:1.0, 6:1.5, 7:1.1, 8:1.4, 9:1.35, 11:0.95, 14:1.1, 15:0.7, 16:0.6, 17:0.85, 18:0.55}
tint = {8:(1.0,1.0,0.97), 9:(1.0,1.0,0.97)}
S = ov['shots']
for i, m in mul.items():
    c = S[str(i)]['grade']['cool_rgb']
    if i in tint:
        g = sum(c) / 3 * m; S[str(i)]['grade']['cool_rgb'] = [round(g * t, 3) for t in tint[i]]
    else: S[str(i)]['grade']['cool_rgb'] = [round(x * m, 3) for x in c]
for i in (1, 2, 3, 11, 13): S[str(i)]['grade']['contrast'] = 1.3
for i in (1, 2, 3): S[str(i)]['light']['sun_strength'] = 3.0
S['18'].setdefault('npr', {})['lref_mul'] = 1.4; S['18']['light']['titan_key_strength'] = 5.0
D = "bpy.data.materials['%s'].node_tree.nodes['%s'].inputs[%d].default_value"
ov['set'][0]['shots'] = {"1": 0.0015, "2": 0.0015, "3": 0.0015}
ov['set'] += [{"path": "bpy.data.lights['ENVC low warm backlight sun'].volume_factor", "value": 0.25},
              {"path": "bpy.data.lights['ENVC rear warm rim'].volume_factor", "value": 0.3}]
json.dump(ov, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
