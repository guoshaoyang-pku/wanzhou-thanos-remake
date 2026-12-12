import json, sys
# per-shot linear gain (before tint) and tint
v1 = {0:.95*.61**1.8,1:.95*.79**1.8,2:.95*.70**1.8,3:min(1.2,.95*.97**1.8),4:.95*.48**1.8,5:.95*.61**1.8,6:.95*.67**1.8,7:.95*.95**1.8,
      8:.95,9:.95*.8**1.8,10:.95*.58**1.8,11:1.2,12:.95*.83**1.8,13:.95*.54**1.8,14:.95,15:.95*.6**1.8,16:.95*.4**1.8,17:.95*.32**1.8,18:.95*.46**1.8}
meas = {0:(.328,.232),4:(.326,.266),5:(.358,.281),7:(.567,.428),10:(.378,.309),13:(.412,.361),14:(.689,.771),16:(.113,.058),18:(.174,.113)}
G = {}
for i, g in v1.items():
    G[i] = g * ((meas[i][0] / meas[i][1]) ** 1.3 if i in meas else 1.25)
for i in (15, 17): G[i] *= (0.113 / 0.058) ** 1.3 / 1.25
T = {i: (0.90, 0.99, 1.15) for i in range(19)}
T[7] = (1.0, 1.0, 1.02); T[14] = (0.95, 1.0, 1.1); T[18] = (1.0, 1.0, 1.04)
for i in (15, 16, 17): T[i] = (0.86, 0.98, 1.22)
SUN = {0:[0.8,1.3],1:[0.30,0.22],2:[0.45,0.15],3:[0.35,0.12],4:[0.5,1.3],5:[0.08,0.86],6:[0.25,0.65],7:[0.02,0.6],8:[0.5,1.3],9:[0.5,1.3],
       10:[0.55,1.3],11:[0.5,1.3],12:[0.12,0.75],13:[0.3,0.3],14:[0.5,1.3],15:[0.5,1.3],16:[0.5,1.3],17:[0.5,1.3],18:[0.15,1.3]}
SUNVIS = {1, 2, 3, 5, 6, 12}
shots = {}
for i in range(19):
    g = {"cool_rgb": [round(min(1.6, G[i]) * c, 3) for c in T[i]]}
    if i in SUNVIS: g.update(sunglow=0.6, beams=0.3)
    L = {"sun_screen": SUN[i]}
    if i == 13: L["sun_strength"] = 3.0
    shots[str(i)] = {"grade": g, "light": L}
shots["18"]["light"].update(titan_key_strength=4.0, rim_boost=2.0); shots["18"]["grade"]["sat"] = 0.85
D = "bpy.data.materials['%s'].node_tree.nodes['%s'].inputs[%d].default_value"
ov = {
  "look": {"light": {"fog_density": 0.0, "closeup": {"fog_density": 0.0}},
           "grade": {"cool": 1.0, "contrast": 1.12, "sunglow": 0.0, "beams": 0.0, "ghosts": 0.0, "streak": 0.15,
                     "sat": 1.0, "lo_tint": [0.95, 0.97, 1.03], "hi_tint": [1.03, 1.0, 0.96]},
           "grade_closeup": {"contrast": 1.12}},
  "shots": shots,
  "lights": [{"name": "titan_rimL", "type": "AREA", "shots": [18], "anchor": "titan", "offset": [-1.6, 0.6, -1.2],
              "color": [0.9, 0.95, 1.0], "energy": 400, "size": 1.0, "only": "titan"}],
  "set": [
    {"path": D % ('ENVC distance layered dust air', 'Math.013', 0), "value": 0.003},
    {"path": D % ('ENVC distance layered dust air', 'Math.014', 0), "value": 0.0015},
    {"path": D % ('ENVC low moving dust belt', 'Math.013', 0), "value": 0.006},
    {"path": D % ('ENVC low moving dust belt', 'Volume Scatter', 0), "value": [0.6, 0.62, 0.66, 1.0]},
    {"path": "bpy.data.scenes['Scene'].node_tree.nodes['FX3 tint mask'].inputs[2].default_value", "value": 0.7},
    {"path": "bpy.data.scenes['Scene'].node_tree.nodes['ENVC grade'].lift", "value": [1.02, 1.025, 1.04]},
  ],
  "scale": [
    {"path": "bpy.data.scenes['Scene'].node_tree.nodes['FX3 ghosts add'].inputs[0].default_value", "mul": 0.3}
  ]
}
json.dump(ov, open(sys.argv[1], 'w'), indent=1, ensure_ascii=False)
for i in range(19): print(i, shots[str(i)]["grade"]["cool_rgb"])
