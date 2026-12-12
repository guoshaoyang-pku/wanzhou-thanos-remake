import json, sys
ov = json.load(open(sys.argv[1]))
S = ov['shots']
for i, m in {5: 1.1, 6: 1.3}.items():
    S[str(i)]['grade']['cool_rgb'] = [round(x * m, 3) for x in S[str(i)]['grade']['cool_rgb']]
for i, c in {8: 1.25, 9: 1.25, 11: 1.45}.items(): S[str(i)]['grade']['contrast'] = c
S['18']['npr']['lref_mul'] = 1.2; S['18']['light']['titan_key_strength'] = 3.5; S['18']['grade']['bloom'] = 0.2
ov['lights'][0]['energy'] = 200
DIRS = json.loads(open('/tmp/s3/dirs.txt').read().split('DIRS ', 1)[1])
for i in (11, 15, 16): DIRS[str(i)] = [0.0, 0.3, 0.954]
SCR = {0:(0.7,1.5),1:(0.30,0.22),2:(0.45,0.0),3:(0.35,0.12),4:(0.5,1.6),5:(0.08,0.86),6:(0.25,0.65),7:(0.0,0.6),10:(0.55,0.95),12:(0.12,0.75),13:(0.35,0.3)}
for i, (x, y) in SCR.items(): S[str(i)]['light']['sun_screen'] = [x, min(y, 1.3)]
POW = {0:2,1:12,2:8,3:12,4:2,5:10,6:10,7:8,8:3,9:3,10:3,11:2,12:8,13:4}
GLOW = {1:0.8,2:0.8,3:0.8}
starts = [1384,1433,1451,1454,1457,1466,1519,1526,1545,1569,1572,1584,1596,1617,1647,1779,1837,1841,1844]
def expr(vals):
    e = f"{vals[0]:.4f}"
    for i in range(1, 19):
        dv = round(vals[i] - vals[i-1], 4)
        if dv: e += f"{dv:+.4f}*(frame>={starts[i]})"
    return e
WD = """bpy.data.worlds['ENVC backlit storm sky seg3'].node_tree.animation_data.drivers.find('nodes["%s"].outputs[0].default_value').mute"""
WN = "bpy.data.worlds['ENVC backlit storm sky seg3'].node_tree.nodes['%s'].outputs[0].default_value"
ov['set'] = [x for x in ov['set'] if 'worlds' not in x['path']]
def add(k, vals):
    ov['set'].append({"path": WD % k, "value": True})
    ov['set'].append({"path": WN % k, "value": vals[0], "shots": {str(i): vals[i] for i in range(19)}})
for k, ax in (('sky dir X', 0), ('sky dir Y', 1), ('sky dir Z', 2)): add(k, [DIRS[str(i)][ax] for i in range(19)])
add('sun power', [float(POW.get(i, 1.5)) for i in range(19)])
add('sky glow width', [GLOW.get(i, 1.0) for i in range(19)])
json.dump(ov, open(sys.argv[2], 'w'), indent=1, ensure_ascii=False)
print(ov['set'][-3]['path'])
