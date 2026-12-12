import json, sys
ov = json.load(open(sys.argv[1])); S = ov['shots']
for i, m in {13: 1.15, 6: 1.15, 18: 0.85}.items(): S[str(i)]['grade']['cool_rgb'] = [round(x * m, 3) for x in S[str(i)]['grade']['cool_rgb']]
for i in (8, 9, 11): S[str(i)]['grade']['lo_tint'] = [0.75, 0.78, 0.85]
S['18']['light'].update(titan_key_strength=20.0, titan_key_color=[0.92, 0.88, 1.0])
for L in ov['lights']:
    if L['name'] == 'titan_front': L.update(energy=600, color=[0.9, 0.88, 1.0])
json.dump(ov, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
