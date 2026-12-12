import json, sys
ratio = {0:.61,1:.79,2:.70,3:.97,4:.48,5:.61,6:.67,7:.95,8:1.0,9:.8,10:.58,11:1.2,12:.83,13:.54,14:1.0,15:.6,16:.4,17:.32,18:.46}
tint = (0.93, 0.99, 1.10)
def gain(i, t=tint, extra=1.0):
    g = min(1.2, 0.95 * ratio[i] ** 1.8) * extra
    return [round(g * c, 3) for c in t]
sun_shots = {1: [0.30, 0.22], 3: [0.35, 0.12], 5: [0.08, 0.86], 6: [0.25, 0.65]}
shots = {}
for i in range(19):
    g = {"cool_rgb": gain(i, (1.0, 1.0, 1.0) if i == 14 else tint)}
    L = {}
    if i in sun_shots:
        g.update(sunglow=1.0, beams=0.35); L["sun_screen"] = sun_shots[i]
    shots[str(i)] = {"grade": g}
    if L: shots[str(i)]["light"] = L
shots["18"]["light"] = {"titan_key_strength": 4.0, "rim_boost": 2.0}
D = "bpy.data.materials['%s'].node_tree.nodes['%s'].inputs[%d].default_value"
ov = {
  "look": {"light": {"fog_density": 0.0, "closeup": {"fog_density": 0.0}},
           "grade": {"cool": 1.0, "contrast": 1.3, "sunglow": 0.0, "beams": 0.0, "ghosts": 0.0, "streak": 0.15,
                     "sat": 1.0, "lo_tint": [0.75, 0.80, 0.90], "hi_tint": [1.03, 1.0, 0.96]},
           "grade_closeup": {"contrast": 1.3}},
  "shots": shots,
  "set": [
    {"path": D % ('ENVC distance layered dust air', 'Math.013', 0), "value": 0.003},
    {"path": D % ('ENVC distance layered dust air', 'Math.014', 0), "value": 0.0015},
    {"path": D % ('ENVC low moving dust belt', 'Math.013', 0), "value": 0.006},
    {"path": D % ('ENVC low moving dust belt', 'Volume Scatter', 0), "value": [0.6, 0.62, 0.66, 1.0]},
  ],
  "scale": [
    {"path": "bpy.data.scenes['Scene'].node_tree.nodes['FX3 ghosts add'].inputs[0].default_value", "mul": 0.3}
  ]
}
json.dump(ov, open(sys.argv[1], 'w'), indent=1, ensure_ascii=False)
