import json,math,statistics,hashlib,subprocess
from pathlib import Path
W=Path.cwd()
def j(p):return json.loads(Path(p).read_text())
V=j('witness/verify.json');s=V['summary'];r=V['rows'][:-1];E=j('witness/encode.json');P=j('reference/shot_plan.json');src=j('reference/source_analysis.json');F={a['f']:a for a in src}
assert s['n']==260 and E['stream']['nb_frames']=='260'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert E['blend_sha256']==sha('SEG2-final.blend') and E['video_sha256']==sha('SEG2-preview.mp4')
def fmt(x):return f'{x:.2f}'
def box(b):
 return '—' if not b else '/'.join(f'{b[k]:.3f}' for k in ('u','v','w','h'))
def num(k):return s[k]['n']
def phase_med(a,b,i):return statistics.median(F[f]['shift'][i] for f in range(a+1,b+1) if F[f]['shift'] is not None)*30/256*100
O=['# SEG2 — R10 段落预演候选 / 未定版','',
'**状态：已实渲 260 帧（f730–989；24.333…–33.000 s），候选交付；尚未通过 Lor 全部门禁，不建议直接标记定版。**','',
'## 1. 交付物','',
'- SEG2-final.blend：原生动画场景；SHIELD-r4 为基础，保留 TITAN Library Link / 逐对象 Override，接续至 f990 的见证姿态不在渲染范围。',
'- SEG2-preview.mp4：960×540，30 fps，260 帧，EEVEE 8 spp，无音轨；仅 blocking 预览，未做 ≥64 spp 定版渲染。',
'- render/f_0730.png–f_0989.png：逐帧实渲；reference/compare15/：每 15 帧及各镜关键帧上下对照、seam_entry.jpg、seam_exit.jpg 与 index.tsv（全部仅在本机）。',
'- src/reproduce.sh：实际执行步骤汇总；src/build.py、refine.py、ground_patch.py、verify.py、render.py、verify_encode.py、report.py；未额外完整重跑一次汇总脚本。',
'- reference/source_analysis.json（262 帧）、shot_plan.json；witness/verify.json、encode.json、ground_patch.json、clash_end.json、shield_start.json 与各阶段日志。',
'','## 2. 分镜与源片判据','',
'已在本机按 round(PTS×30) 全量解码 f729–990（262 帧）；scene score、颜色事件、逐帧相位相关与 Vision 实例/关节分析。未把原素材上传或转出，也未完成逐帧人工视觉语义复核。强切采用 f730/779/796/852/955；f761、836 是 scene≈0.27 的弱切候选，需 Lor 本机目检确认；f990 scene≈0.011，不新增硬切。以下源片动作及镜位为估计，不冒充真实摄影参数；接触帧为按色光事件设定的候选锚，非原片已人工标定。','',
'|镜|帧区间|焦距 / 高度估计|动作/运镜设计|源相位位移中值 x/y (%画宽/s)|源/候选速度中值 (%画宽/s)|±50%|自身剑身相交帧|≤10%|',
'|---|---|---|---|---:|---:|---|---:|---|']
cn=['中挽昼左侧突入，跟进；f743 蓝光接触候选','近身交剑；f765–768 蓝、776–778 亮闪','中挽昼反斩近景；f792–795 亮光','灭霸上身反应、回防；f834–835 粉光','静止地面插镜候选；f840–846 光效','灭霸右侧与左侧小角色对视，f852–854 蓝色过渡；缓动/固定','向镜头冲刺，接 SHIELD B00']
for i,(p,m) in enumerate(zip(P,E['motion'])):
 a,b=p['range'];q=[x for x in r if a<=x['f']<=b];n=sum(x['titan_own_steel_pairs']>0 for x in q)
 O.append(f"|{p['shot']}|{a}–{b}|{p['lens']} mm / {p['height_m']:.2f} m|{cn[i]}|{phase_med(a,b,0):.1f}/{phase_med(a,b,1):.1f}|{m['source']['median_pct_w_s']:.1f}/{m['candidate']['median_pct_w_s']:.1f}|{'过' if m['within_50pct'] else '未过'}|{n}/{len(q)} ({100*n/len(q):.1f}%)|{'过' if n/len(q)<=.10 else '未过'}|")
O+=['','相位为 256×144 灰度图的整数平移，含主体运动、光效与镜头运动，0 中位不等于静止全过程；方向也不能直接当摄影机世界方向。未达 S22 速度门槛，需要重新设计反斩运镜。','',
'|入帧|源 scene score|候选实际切换（相机 marker）|源切帧 MAE|候选切帧 MAE|候选前/后邻帧 MAE|',
'|---:|---:|---|---:|---:|---:|',
f"|730|{F[730]['scene']:.4f}|入口硬切，接 CLASH|—|—|—|"]
for m in E['cut_metrics']:
 f=m['f'];O.append(f"|{f}|{F[f]['scene']:.4f}|{'弱切候选' if f in (761,836) else '强切'}|{m['source_mae']:.1f}|{m['candidate_mae']:.1f}|{m['candidate_adjacent'][0]:.1f}/{m['candidate_adjacent'][1]:.1f}|")
O += [f"|990|{F[990]['scene']:.4f}|不新增切点；同 B00|—|—|—|",'','## 3. 构图实测（u/v/w/h 均归一化，v 自画面顶部计）','',
'自动最大实例会把武器/光效与人物合并，也可能切错主体，因此与原生投影分开列，不把表中原始实例指标当作经过人工分割的真值。848 源未识别有效实例，不能判过。长镜左侧人物暂以小挽昼德蕾琪娜接后续 SHIELD，身份待原片人工确认。','',
'|f|源实例 u/v/w/h|候选实例 u/v/w/h|宽/高相对误差|原始 ±20%|候选中挽昼原生投影|候选灭霸原生投影|候选小挽昼原生投影|','|---:|---|---|---|---|---|---|---|']
for q in E['occupancy']:
 e=q['instance_error'];O.append(f"|{q['f']}|{box(q['source_instance'])}|{box(q['candidate_instance'])}|{('%.1f%%/%.1f%%'%(100*e['w'],100*e['h'])) if e else '—'}|{('过' if q['raw_gate'] else '未过') if e else '不可比'}|{box(q['native_hero'])}|{box(q['native_titan'])}|{box(q['native_ally'])}|")
O+=['','## 4. 骨骼、武器与物理复验','',
f"- TITAN：{s['override_count']} 个 Override，{s['bone_count']} 骨；角色和剑实际 mesh 数据 linked={s['all_meshes_linked']}，剑 Child-Of 指向 rig={s['sword_childof_target']}。保持 SHIELD 无头盔/无无限手套角色；未引入 QA 相机或灯。剑采用本地 object-slot 古铜乘色，保持源纹理/网格引用；源 bronze 脚本副本在 src/，实际适配见 build.py。",
'- 中挽昼：官方 PMX rig/武器，原生 -X 刃向，tip 顶点 1015，握点 Bip002 Prop1；Child-Of driver + 右腕 Copy Transforms 真约束。不是贴图假角色。逐帧主动摆姿，未发现默认 T/A pose 的生成动作，但未完成人工全帧外观确认。',
f"- 106 个可见帧：实际握点最大误差 {1000*s['hero_grip_max_m']:.6f} mm；前臂→腕最大闭合误差 {1000*s['hero_chain_max_m']:.3f} mm。",
'- 预设四次交剑接触（刀尖顶点至真实钢刃 BVH 最近点）：'+ '；'.join(f"f{f} {1000*v:.3f} mm" for f,v in s['contact_gaps'].items())+'，≤50 mm 均过。源片接触精确帧仍待 Lor 确认。',
f"- 260 整帧重开评估：中挽昼身体↔灭霸身体 {num('hero_vs_titan_body')} 帧、中挽昼剑↔灭霸身体 {num('hero_sword_vs_titan_body')} 帧、中挽昼身体↔灭霸剑 {num('hero_body_vs_titan_sword')} 帧、剑↔剑 {num('sword_vs_sword')} 帧相交；小挽昼身体↔灭霸身体 {num('dracaene_body_vs_titan')} 帧、↔灭霸剑 {num('dracaene_body_vs_titan_sword')} 帧。整帧 BVH 三角交叉，不推断子帧或皮肤穿透深度。",
f"- 中挽昼真刃区（prop 局部 x<-0.28 m）自身相交 {num('hero_blade_self')}/106 帧；整体自身相交 {num('hero_sword_self')}/106 帧（包括正常手握）；离握点半径 >0.13 m 仍有 {num('hero_outside_grip')}/106 帧、峰值 {s['hero_outside_grip']['max']} 对的衣袖/护手等相交候选，严格零交叉未过。",
f"- 灭霸自身钢刃↔身体 {num('titan_own_steel_pairs')}/260 帧、峰值 {s['titan_own_steel_pairs']['max']} 对，镜头内门槛见上表；帧号：{', '.join(map(str,s['titan_own_steel_pairs']['frames']))}。",
f"- 最低灭霸网格 z={s['titan_min_z']:.6f} m；灭霸剑 z={s['titan_sword_min_z']:.6f} m；中挽昼身体 z={min(x.get('hero_min_z',1) for x in r):.6f} m；小挽昼 z={min(x.get('dracaene_min_z',1) for x in r):.6f} m（平地 z=0）。局部脚部修复见 witness/ground_patch.json。",'',
'|脚|标为支撑的帧数|鞋底间隙 min–max (mm)|负间隙次数|同镜同支撑相邻帧最大滑移 (mm)|','|---|---:|---:|---:|---:|']
for k,ss in [('titan_feet','lr'),('hero_sole','LR')]:
 for side in ss:
  q=s[k+'_'+side];d=[math.dist(a[k][side]['xy'],b[k][side]['xy']) for a,b in zip(r,r[1:]) if a['shot']==b['shot'] and a.get(k,{}).get(side,{}).get('stance') and b.get(k,{}).get(side,{}).get('stance')]
  O.append(f"|{k} {side}|{q['n']}|{1000*q['min']:.2f}–{1000*q['max']:.2f}|{q['negative']}|{1000*max(d,default=0):.2f}|")
O+=['','切镜有坐标重置，不计入镜内滑移；支撑标记是本次编排，不代表源片真值。鞋底高度取实际选定顶点，身体最低 z 另统计。部分支撑滑移/离地偏高，物理门禁未全过。','',
'## 5. 两端接续与资产版本','',
'- f729→730 是硬切。CLASH 和 SHIELD 原场景世界坐标、灭霸 root scale 不同（约 0.20319 vs 0.15100）；本段选择 SHIELD 尺度与坐标体系（小挽昼约 2.3×），首镜沿用 CLASH 末端局部姿态作为反应起点并归一化，不主张世界变换逐项连续。源片硬切与武器/角色事件衔接由 Lor 对照确认。',
'- f989→990 非硬切，保留同 B00 相机；最后一帧 root/剑速度延续 SHIELD。重开 f990 对 SHIELD 原生采样：','',
'|项|实测|','|---|---|']
for k,v in s['boundary990'].items():O.append(f'|{k}|{v}|')
O+=['','f990 验证帧不进入成片。剑材质与背景光仍可能造成视觉缝，不宣称像素连续。','',
'输入记录：CLASH/SHIELD 两份 blend 与两份 mp4 的 SHA 在执行前后均一致。TITAN 是外部链接源，执行期间其 SHA 从 aa43cc1f… 变为 a219a445…（本机 mtime 14:57:55，在最终保存与重开渲染之前）；本工作流未写该源。保留 input.sha 初始记录，input.render.sha 记录本次最终版本；后续链接更新须重新开场景复验。','',
'## 6. 编码与未通过项','',
f"- ffprobe：{E['stream']['width']}×{E['stream']['height']}，{E['stream']['avg_frame_rate']}，{E['stream']['nb_frames']} 帧，{E['stream']['duration']} s，局部 PTS {E['first_pts']}–{E['last_pts']}。图像序列按 f730–989 连续编码；邻近图像 MAE 最小一致 {E['neighbor_matches']}/260（并列 {E['ties']}，压缩或近静止帧可能影响，此指标非逐帧内容哈希）。",
f"- 镜头速度门禁 {sum(x['within_50pct'] for x in E['motion'])}/7；实例框宽高双通过 {sum(x['raw_gate'] is True for x in E['occupancy'])}/{sum(x['raw_gate'] is not None for x in E['occupancy'])} 可比关键帧。构图尚未达标。",
'- f807 实渲样张仍可见灭霸剑挡脸；S22 反斩运镜不足、S25 与 B00 源/候选实例框有差，弱切及 S24 语义未独立人工确认。需要 Lor 本机目检后继续调镜；不要直接送 ENV14 定版。',
'- 自身剑身、部分手/袖和脚部支撑余项见 §4。光效仅时间提示（中性场景、局部接触光和色调），没有做 ENV14 环境美术、完整原片特效或嘴型音轨。','',
'## SHA256','',f'- MP4: {E["video_sha256"]}',f'- Blend: {E["blend_sha256"]}','']
Path('REPORT.md').write_text('\n'.join(O))
print('REPORT',Path('REPORT.md').stat().st_size)
