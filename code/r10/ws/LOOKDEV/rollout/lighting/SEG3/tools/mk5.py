import json, sys
ov = json.load(open(sys.argv[1])); S = ov['shots']
mul = {4: 1.6, 13: 1.15, 1: 1.15, 3: 1.15, 6: 1.25, 8: 0.9, 9: 0.9, 11: 0.9, 15: 0.85}
for i, m in mul.items(): S[str(i)]['grade']['cool_rgb'] = [round(x * m, 3) for x in S[str(i)]['grade']['cool_rgb']]
for i, c in {1: 1.15, 3: 1.15, 8: 1.4, 9: 1.4, 11: 1.6}.items(): S[str(i)]['grade']['contrast'] = c
S['4']['light']['sun_screen'] = [0.15, 0.55]
S['18']['light']['titan_key_strength'] = 9.0
ov['lights'].append({"name": "titan_front", "type": "AREA", "shots": [16, 17, 18], "anchor": "titan", "offset": [0.5, 0.4, 2.5],
                     "color": [1.0, 0.92, 0.85], "energy": 250, "size": 1.5, "only": "titan"})
for it in ov['set']:
    if "low moving dust belt'].node_tree.nodes['Math.013']" in it['path']: it['shots'] = {"15": 0.002, "16": 0.002, "17": 0.002}
    if "nodes['sun power']" in it['path']: it['shots']['4'] = 4.0; it['shots']['13'] = 2.5
json.dump(ov, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
