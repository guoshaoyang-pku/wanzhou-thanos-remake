from pathlib import Path
p=Path('src/apply_env.py');s=p.read_text()
s=s.replace('(990,1383)','(487,729)').replace('cuts=[990,999,1013,1015,1089,1101,1116,1154,1166,1185,1222,1236,1262,1290,1336,1384]','cuts=[487,563,588,702,707,730]')
s=s.replace("[(cuts[i],f'B{i:02}') for i in range(15)]","list(zip(cuts[:-1],['A low heroic','B close start','C low wide follow','D f702 hit close','E f707 stagger medium']))")
a=s.index('def old_env(o):');b=s.index('def new_env(o):',a)
s=s[:a]+'''def old_env(o):
 return o.name in ('stage plane flat z=0','warm rear key','cool weak camera fill','edge sky','R2 world cloud dome','R2 warm rear sunset','R2 face soft fill','R2 north sun edge','R3 distant broken ridge','R3 middle serrated ridge','R3 foreground eroded earth','R3 distant smoky air east','R3 low warm dust east','R3 mid dusty horizon north','R3 mid dusty horizon south','R3 warm sun through ruins') or o.name.startswith(('R2 terrain ring','R2 low moving dust'))
''' +s[b:]
s=s.replace("'pose_all_394'","'pose_all_243'").replace("'camera_all_394'","'camera_all_243'").replace('ENV14_SHIELD_FINGERPRINT','ENV14_CLASH_FINGERPRINT').replace('ENV14_SHIELD_PATCH_OK','ENV14_CLASH_PATCH_OK').replace('ENV14 | Shield storm battlefield','ENV14 | Clash storm battlefield').replace('s.frame_set(990)','s.frame_set(487)').replace("'frame_range':[990,1383]","'frame_range':[487,729]")
s=s.replace("o.name not in ('ground','debris scattered outside fighting area')","o.name!='stage plane flat z=0'")
s=s.replace("ground=bpy.data.objects['ground']\ndebris=bpy.data.objects['debris scattered outside fighting area']\nassert not ground.library and not ground.data.library and not debris.library and not debris.data.library","ground=bpy.data.objects['stage plane flat z=0']\nassert not ground.library and not ground.data.library")
s=s.replace("debris.data.materials.clear();debris.data.materials.append(rock)","")
s=s.replace("inner=22.0/max(abs(math.cos(a)),abs(math.sin(a)))","inner=30.0/max(abs(math.cos(a)),abs(math.sin(a)))").replace("(inner,inner+8,53,83,108)","(inner,inner+5,60,83,108)")
# Keep accepted original R3 ruins, rubble and R4 E towers, add only distant tiers.
s=s.replace("radial_ridge('low ruined ridge',29,4.1,.9","radial_ridge('low ruined ridge',42,4.1,.9").replace("radial_ridge('middle dust ridge',47,7.0,1.6","radial_ridge('middle dust ridge',62,7.0,1.6").replace("radial_ridge('distant blue grey range',77,11,3.0","radial_ridge('distant blue grey range',86,11,3.0")
s=s.replace("r=rng.uniform(13,23)","r=rng.uniform(26,35)").replace("r=rng.uniform(28,36)","r=rng.uniform(40,49)").replace("r=rng.uniform(6.5,21)","r=rng.uniform(12.5,25)")
# shot-oriented white sky only on B, D and E; A/C are much darker in the actual source.
s=s.replace("keys=[994,1006,1013,1052,1095,1108,1135,1160,1175,1203,1229,1249,1275,1312,1360]","keys=[505,575,607,704,718]")
a=s.index('uvs=[');b=s.index('\nfixed=',a);s=s[:a]+"uvs=[(.22,.82),(.83,.77),(.17,.83),(.15,.79),(.19,.84)]"+s[b:]
a=s.index("width=shot_value('sky broadness'");b=s.index('\nzone=',a);s=s[:a]+"width=shot_value('sky broadness',[.65,.70,.65,.9,.85])"+s[b:]
a=s.index("power=shot_value('native solar glow B03/B06'");b=s.index('\nsunrad=',a);s=s[:a]+"power=shot_value('native solar glow B03/B06',[.22,3.0,.55,3.0,3.7])"+s[b:]
# Disable only the visual sun bank on A/C via per-shot radiance, preserving actual blue insert.
s=s.replace("visible.inputs[1].default_value=1.0","link(nt,shot_value('scene sky radiance',[.17,1.0,.36,.82,.85]),visible.inputs[1])")
# preserve original FX compositor exactly; do not process white/blue/negative again.
a=s.index('# Preserve contact sparks and original compositor.')
b=s.index('# Exact range and 12 spp',a)
s=s[:a]+"# Keep original CLASH R4 compositor chain (negative, monochrome, white, blue) exactly.\n"+s[b:]
# Additional geometry behind actual action area. Keep original contact lights and keyframes.
s=s.replace("(-3.8,5.6,5.3),(0,.7,1.5),2150","(-3.8,5.6,5.3),(0,.7,1.5),1900")
s=s.replace("175,(1,.91,.83),4.2","170,(1,.91,.83),4.2")
s=s.replace("[(7.3,10.8),(-9.4,15.5),(10.1,-9.2)]","[(15.3,16.8),(-15.4,19.5),(18.1,-16.2)]")
s=s.replace("s.render.filepath=str(out.parent/'render/f')","s.render.filepath=str(out.parent/'render/f_')")
p.write_text(s)
