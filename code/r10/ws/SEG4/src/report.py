from pathlib import Path
import json,hashlib,collections,re
W=Path(__file__).resolve().parents[1]
def J(p):return json.loads((W/p).read_text())
s=J('src/shots.json');q=J('geometry_qa.json');m={r['id']:r for r in J('motion_metrics.json')};v=J('video_receipt.json')['streams'][0];seams=J('seam_receipt.json');gf=J('ground_fix.json')
rows=q['rows'];assert q['done']==609==len(rows) and v['nb_read_frames']=='609' and v['width']==960 and v['height']==540
fs=sorted((W/'frames').glob('f_*.png'));assert [int(p.stem[2:]) for p in fs]==list(range(1883,2492))
cmp=sorted((W/'compare').glob('f_*.jpg'))
wall=float(re.search(r'FULL_WALL ([\d.]+)',(W/'render.log').read_text()).group(1))
sha=lambda p:hashlib.file_digest((W/p).open('rb'),'sha256').hexdigest()
def fmt(n):return '—' if n is None else f'{n:.2f}'
def uv_fmt(v):return '/'.join(f'{x:.2f}' for x in v) if v else '—'
def native_box(r):
 bb=[y['raw'] for y in r.get('projected_body',{}).values() if y]
 if not bb:return None
 lo=[max(0,min(1,min(z[0][i] for z in bb))) for i in range(2)]
 hi=[max(0,min(1,max(z[1][i] for z in bb))) for i in range(2)]
 return [(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[0]-lo[0],hi[1]-lo[1]]
ncoll=sum(any(r['triangle_pairs'].values()) for r in rows);nt=sum(r['triangle_pairs'].get('T_own_blade',0)>0 for r in rows)
nbody=sum(any(r['body_pairs'].values()) for r in rows);nc=sum(r['camera']!='SEG4_'+r['shot'] for r in rows)
spass=sum(r['speed_pass'] is True for r in m.values());snum=sum(r['speed_pass'] is not None for r in m.values())
lines=[
'# SEG4 R10 · R3 blocking / 初版全段实渲回执',
'',
'**结论：全段预览已交付；不满足 Lor 定版门槛，请以 blocking 候选验收，不要当最终画面。**',
'',
'## 1. 实物和范围',
'- 4K 源帧 f1883–2491（含首尾），PTS 实测覆盖 609 帧；参考另含 f1882、2492，共 611 张 480×270 对照帧。原片只在 reference/ 内使用；未加载进生成 blend。',
f'- 交付：SEG4-r3.blend、SEG4-R10-960x540.mp4、frames/f_1883.png … f_2491.png。ffprobe：{v["width"]}×{v["height"]}，{v["r_frame_rate"]} fps，{v["nb_read_frames"]} 帧，{v["duration"]} s。无音频（本段 blocking）。',
f'- M5 本地 EEVEE 8 spp、shadow rays 至少 4；动画渲染调用墙钟 {wall:.3f}s，{wall/609:.3f}s/帧，含动画调用内合成/PNG 写盘，不含进程启动、MP4 编码和对照生成。不是 64 spp 定版。',
f'- 对照：compare/ 下 {len(cmp)} 张正式逐帧上下图（15 帧步长与镜头关键点并集），另六张样张、总览和两端 seam 图。',
'- 当前 TITAN R2 Link + individual overrides（从 SHIELD R4 继承，删除非本段宿主环境及旧代理；剑使用六份局部材质覆写与共同 bronze 脚本）。官方 PMX 三角色骨骼，盾/枪/巨剑 Child-Of；删继承的两个反向腕部驱动解决依赖环。原工程和其他 ws 不写；无 Codex、无集群、无上传。',
'- 中性逆光、简化地面，环境美术留 ENV14。FX 为原生几何占位；未精确重做色散、闪光、粒子、口型和字幕。第一轮和第二轮样张/证据在 initial/、round2/。',
'','## 2. 镜头表',
'入点含、出点不含；源机位高/焦距是手工估计，不是 camera solve。u/v 原点左上；源 uvwh 是粗估，native 是该代表帧可见角色投影几何裁入画面的 bbox 并集（不是可见像素分割），FX 镜头不宜直接比较。不能称占比验收通过。速度是 256×144 phase correlation 的相邻帧位移中位 %画宽/s；每镜内部计算，排除硬切；峰值不高或背景主导时需谨慎。方向见 motion_metrics.json 的 dx/dy。',
'','|镜头 / 入–出|动作锚点 / 内容|估计机位 m/mm|源 UVWH 粗估|native 代表帧 UVWH|原→新速度|±50%|',
'|---|---|---:|---|---|---:|---|']
for a in s:
 rr=[r for r in rows if a['a']<=r['f']<a['b'] and 'projected_body' in r]
 r=min(rr,key=lambda r:abs(r['f']-(a['a']+a['b']-1)/2));box=native_box(r);mm=m[a['id']]
 lines.append(f'|{a["id"]} {a["a"]}–{a["b"]}|{a["description"]}；{",".join(map(str,a["keys"]))}|{a["height_m"]}/{a["lens_mm"]}|{uv_fmt(a["ref_uvwh"])}|f{r["f"]}: {uv_fmt(box)}|{fmt(mm["source_median_pct_width_s"])}→{fmt(mm["native_median_pct_width_s"])}|{"PASS" if mm["speed_pass"] is True else "FAIL" if mm["speed_pass"] is False else "N/A"}|')
lines += ['',f'速度门槛 {spass}/{snum}；C10 中位速度数值合格但累积 x 方向反向（源 -140、native +100 phase 像素）；C12 y 方向反向（-136/+30）。C03、C07 的 FX/主体口径与 bbox 不可直接比较。C11 盾冲横向主体占比明显偏小；C00/C06/C10/C12 仍需机位重新拟合。','',
'## 3. 切点与动作/特效分离',
'- 实测源硬切：1883、1923、1929、1961、2004、2042、2105、2126、2159、2231、2269、2302、2403、2448、2460；2492 属 SEG5。f2041 单帧黑闪，独立 BLACK 相机，不能作为常规动作镜头。f2330 为连续甩镜，不切。',
'- f1904 刀紫光；2140 红星、2144 白紫闪、2154 蓝色速度爆发；2172/2179/2186/2199 色散冲击、2221–2224 爆光；2244/2261 双剑金光；2332 盾冲；2397 出画。源节拍已登记，但当前 FX 并未逐项视觉等价。',
f'- 逐帧 active camera：{609-nc}/609 符合镜头表；不是自动证明每次动作与原片完全一致。',
'- 无刻意使用 T/A pose：均为真实骨骼动作键；尚未对 609 帧逐帧视觉签核 T/A pose、脚滑、手掌接触和反握。',
'','## 4. 全帧 BVH 独立读回（不是零交叉结论）',
f'- {q["done"]}/609 全帧 evaluated mesh；双方 body/body 交叉帧 {nbody}；任意武器相关 BVH 非零帧 {ncoll}；灭霸自身刀体交叉 {nt} 帧。每对统计三角形交叠；T 自身只查刃体，其他角色自身兵器排除握点 0.16m 球内三角面，不排除实际碰撞双方。此统计是诊断非最终无穿模证明。',
'','|镜头|帧数|本身武器交叉帧（按角色）|对方/兵器间交叉帧（按对）|身体间|','|---|---:|---|---|---:|']
for a in s:
 rr=[r for r in rows if r['shot']==a['id']];own=collections.Counter();cross=collections.Counter();bb=0
 for r in rr:
  for k,x in r['triangle_pairs'].items():
   if x:(own if 'own_blade' in k else cross)[k]+=1
  bb+=any(r['body_pairs'].values())
 lines.append(f'|{a["id"]}|{len(rr)}|{", ".join(f"{k}: {x}" for k,x in own.items()) or "0"}|{", ".join(f"{k}: {x}" for k,x in cross.items()) or "0"}|{bb}|')
lines += ['','接触点距离为双向顶点→三角面最小距离上界，另有 BVH 交叠检查；并非仅对象原点距离：']
for r in rows:
 if 'contact_upper_bound_m' in r:lines.append(f'- f{r["f"]}: {100*r["contact_upper_bound_m"]:.3f} cm；非零 overlap：{dict((k,v) for k,v in r["triangle_pairs"].items() if v)}')
lines += [f'- 盾接触平移搜索：{len(gf["shield_search"])} 帧各找到盾+人物对灭霸无交叉的局部候选，搜索正面采样距离 ≤5 cm 的 {sum(r.get("d_front_sample_m",9)<=.05 for r in gf["shield_search"])} 帧；该搜索并未约束所有剑与自体，以上全帧 QA 才是重新打开 scene 的结果。',
'- 硬阻塞：C08/C09 巨剑自身交叉；C09 f2244/f2261 两次接招实际相距约 2.20m；C11 盾自身、双武器交叉；C12/C13/C14 灭霸自身刀体比例远大于 10%。R3 修正实际模型最低点及盾冲高度，但还需要重新解肩/腕/刀的约束，不应进入定版。ground_fix.log 有 NumPy matmul FP 警告；独立 QA 采用 einsum 并对所有坐标、投影 assert finite，609 帧无 nonfinite 退出。','',
'## 5. 与相邻段实际交接',
'以 SEG3/frames/f1882.png 和 SEG5/frames/f2492.png 只读比对，两个位置均为原片硬切；源/生成 MAE 不能单独代表动作连续。两组 480×270 RGB MAE：']
for r in seams:lines.append(f'- f{r["frames"][0]}/{r["frames"][1]}: 原片 {r["source_RGB_MAE"]:.3f}，native {r["native_RGB_MAE"]:.3f}；图片 compare/seam_{r["frames"][0]}_{r["frames"][1]}.jpg，输入哈希 seam_receipt.json。')
lines += ['- 入段：眼部特写接举刀，方向正确，但 f1883 原片只见手刃、生成仍露上身和头部，裁切未过。出段：L 左、T 右下接 L 面特写，硬切位置正确；原片 T 正在撑起而生成更接近俯卧，仍需修尾 pose；L 武器举高而原片向左前倾，需 SEG5 共同对齐。不是动作接续通过。','',
'## 6. 重跑',
'从本 WS 执行（保留旧输出或在本 WS 内归档；render_full.sh 使用 ffmpeg -n 防覆盖）。不修改源文件。',
'    bash src/build.sh',
'    B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"',
'    export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1',
'    "$B" -b SEG4-blocking.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/ground_fix.py',
'    bash src/render_samples.sh',
'    "$B" -b SEG4-r3.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/qa.py',
'    bash src/render_full.sh',
'    "$HOME/miniconda3/bin/python3" -B src/seams.py',
'    python3 -B src/report.py',
'读回文件：video_receipt.json、geometry_qa.json/.log、ground_fix.json/.log、motion_metrics.json、seam_receipt.json、build_receipt.json、reference/pts.json。',
f'- blend SHA256: {sha("SEG4-r3.blend")}',
f'- mp4 SHA256: {sha("SEG4-R10-960x540.mp4")}',
'']
(W/'REPORT.md').write_text('\n'.join(lines),encoding='utf8')
print('REPORT',len(lines),'lines; comparisons',len(cmp),'sha',sha("SEG4-R10-960x540.mp4"))
