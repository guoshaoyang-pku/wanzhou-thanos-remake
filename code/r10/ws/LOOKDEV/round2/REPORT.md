# LOOKDEV 第二轮 · 三渲二着色 + 场景级光影 · 2026-12-10

三个代表镜头的新四宫格（原片 / 上一轮 A+B / 新着色 / 新着色+epic_light+epic_grade）已用远端 5090dv22 渲完：1920×1080，EEVEE 64 spp，shadow_ray_count 4，渲染设置与云管线一致。其中“上一轮 A+B”也在远端重渲，用的是冻结在 `src/r1/` 的第一轮脚本，四格都以远端观感为准。原片帧只在本机做对照，没有上传，也没有进入渲染。

## 交付物
| 文件 | 内容 |
|---|---|
| `compare2_A3_f200.jpg` / `compare2_SHIELD_f1052.jpg` / `compare2_SEG3_f1535.jpg` | 四宫格对照 |
| `renders/F_<shot>_{r1AB,N,NLG}.png` | 1920×1080 原图（远端渲染） |
| `r10/src/npr_heroines.py` | 着色脚本，默认已改为第二轮的三渲二风格（`style='cel2'`）。`--style soft` 可近似回到第一轮效果，严格的第一轮版本在 `src/r1/` |
| `r10/src/epic_light.py` | 新增：场景级光影 |
| `r10/src/epic_grade.py` | 新增 Ghosts 镜头光斑（`--ghosts`，默认 0，NLG 管线里设为 1） |
| `src/render_variant2.py` | 单帧渲染：orig / r1AB / N / NLG |
| `src/remote.sh` | 远端派单：只用空闲卡，nice 19，只写 `/data/r10render/lookdev/` |
| `src/compare2.py` | 拼四宫格并统计亮度 |
| `src/verify2.py` | 改动范围复测 |
| `pack/` | 三个镜头的打包 blend（贴图打包，库用相对路径），由 `cloud/src/pack_blend.py` 生成 |

复现：
```bash
cd r10/ws/LOOKDEV/round2
bash src/remote.sh src/jobs_final.txt 1920 1080 64     # 9 个任务，dv22 单卡约 6 分钟
~/miniconda3/bin/python3 src/compare2.py F_
```

## 1 · 新着色（`npr_heroines.py`，cel2 默认参数）
用法与第一轮相同：
```bash
Blender -b IN.blend --python r10/src/npr_heroines.py -- --calib-frames F [--save OUT.blend]
```
新增参数：`--style cel2|soft`、`--hair-white 0.75`、`--hair-lit 1.2`、`--face-sphere 0.85`、`--no-lineart`、`--lineart-radius 0.00045`、`--skin-shadow-tint`。Python 调用还可以传 `hair_shadow_thr`、`hair_shadow_color`、`skin_tint`、`lineart_crease`、`lineart_color`。

| 部位 | 做法 |
|---|---|
| 头发 | 底色向冷白 (0.95,0.97,1.0) 混合 75%，受光层亮度 ×1.2。只保留一阶阴影：照度低于 0.30×L_ref 时为浅冷灰蓝 (0.80,0.85,0.96)，边缘过渡 ±0.01，不再用暖紫。高光带改成窄而锐利（相机空间法线 Y 在 0.31–0.48 之间），纯白，强度 0.9×L_ref，沿发丝方向切断。 |
| 脸 | 法线朝向修正：Geometry Nodes 写入点属性 `npr_sphere_n = normalize(P − 头部中心)`。头部中心是一个空物体 `NPR_headc_*`，放在脸部网格质心向后 0.6 个半径处，骨骼父级挂在“頭”骨上，跟随动画。脸部着色法线 = 85% 球形法线 + 15% 原法线。色阶只在照度 < 0.10×L_ref 时出阴影（暖桃色，亮度 0.8），所以只剩下巴/脖子和刘海的投影；脸颊上的中间色块已经没有了。 |
| 皮肤、衣服 | 二阶色阶，阈值 0.44，过渡 ±0.01，硬边。皮肤底色再乘 (1.07,0.97,0.92) 偏暖。 |
| 发内线 | Grease Pencil v3 Line Art，物体 `NPR_lineart`，每位角色一个修改器。出线类型：轮廓 + 折痕（140°）+ 材质边界。通过材质遮罩 bit0 只出头发和脸的线，开背面剔除，外壳描边材质不参与遮挡，线半径 0.45 mm，世界空间单位，所以线宽随距离变化。 |
| 保留不变 | 外壳描边、眼睛高光、L_ref 自动标定、只细分脸和头发，与第一轮相同。 |

**Line Art 成本**（dv22 单卡，1920×1080 64 spp 单帧，开/关对比）：
- A3（三人全身入画）：42.1 s 对 8.9 s，每帧多约 33 s，是 CPU 开销。A3 全镜 75 帧约多 41 分钟。
- SEG3 脸部特写：14.5 s 对 11.7 s，差别在误差内，基本不增加。
- 结论：保留 Line Art。全身多人镜头如果嫌慢，用 `--no-lineart` 关掉，外壳描边仍然在。

## 2 · `epic_light.py`（新增，场景级）
```bash
Blender -b IN.blend --python r10/src/epic_light.py -- --frames F [--fstop 1.8] [--focus-depth 0.10] \
   [--fog 0.004] [--fog-aniso 0.65] [--vol-end 30] [--sun-screen x,y] [--sun-strength 6] [--disk 60] \
   [--rim-boost 1.6] [--key-scale 1.0] [--no-dof|--no-fog|--no-backsun] [--save OUT.blend]
```
应用顺序：`npr_heroines` → `epic_light` → `epic_grade --ghosts 1`。NLG 版本额外设了 `--streak 0.5 --contrast 1.0`。

- **景深**（真实相机 DOF）：对 `--frames` 用到的每台相机，自动找画内离相机最近的主角，以她眼睛材质的质心为焦点。焦点用空物体 `EPIC_focus_<相机名>` 实现，骨骼父级挂在头上，所以能跟随动画。如果焦距本来有关键帧（A3 有 `dof.focus_distance` 拉焦），就把那条曲线静音，并在日志里报告。
  - **光圈不是固定 f/1.8**：取 max(1.8, 让脸部 10 cm 深度落在景深内所需的 f 值)。A3 实际 f/2.42（1.26 m），SHIELD f/1.8（1.61 m），SEG3 特写 f/35（0.50 m，65 mm 焦距）。
  - 原因：特写里 f/1.8 的景深只有约 1 cm，第一次试渲时整张脸都虚了。按物理换算，SEG3 用 f/35 背景虚化仍有约 15 px。如果一定要标称 f/1.4–2.0，就得接受特写脸部发虚，或改镜头焦距，而改焦距不在这次授权范围内。
- **空气光**：一个跟随相机的体积盒 `EPIC_fog_box`（半边长 30 m），材质为 Volume Scatter，密度 0.004，前向各向异性 0.65。体积 tile 4，体积采样 64。
  - 没有用世界体积，因为第一版试过：EEVEE Next 把世界体积当成无限远，天空背景被吃成暗褐色（SHIELD 均值 .37→.29），改成体积盒后天空和云层恢复（均值 .45）。
- **强逆光**：新增暖色太阳 `EPIC_backsun`（强度 6，角径 1.5°，开体积光）和可见日轮 `EPIC_sundisk`（发光片，Copy Location 跟随相机平移，只对相机可见）。
  - 太阳的屏幕位置：原场景主太阳本来就在画前方时沿用它那一侧，否则放到画面上缘 (0.15 或 0.85, 0.92)。三个镜头分别是 A3 (0.95,0.97)、SHIELD (0.07,0.70)、SEG3 (0.85,0.92)。
  - 同时把 NPR 的边缘光方向改为指向逆光，边缘光强度 1.4×1.6 = 2.24，形成外轮廓亮边。日轮给 epic_grade 的 Fog Glow / Ghosts / Sun Beams 提供光源。
- **改动范围复测**（`logs/verify2_A3.log`、`logs/verify2_SHIELD.log`；连续应用 N+L+G 两次后对比）：
  - 网格拓扑、Action 关键帧、相机矩阵和焦距/位移都相同；非角色对象和非角色材质改动 0 个。
  - 合成节点数 29→29，边缘光强度两次都是 2.24，即幂等。
  - 新增对象：EPIC_backsun、EPIC_focus_*、EPIC_sundisk、EPIC_fog_box（复测时还是世界雾版本，日志里没有它）、NPR_headc_*、NPR_lineart。
  - 体积盒版本没有单独再跑一次复测。它只新增对象，不碰已有数据。

## 3 · 三镜对照（`logs/compare2_stats.json`，480×270 亮度统计）
| 镜头 | 原片 | 上一轮 A+B | 新着色 | 新着色+光影+后期 |
|---|---|---|---|---|
| A3 f200 均值/P5/std | .460/.150/.229 | .464/.150/.251 | .491/.180/.247 | .532/.186/.248 |
| SHIELD f1052 | .396/.133/.241 | .372/.035/.289 | .370/.053/.274 | .453/.094/.273 |
| SEG3 f1535 | .567/.195/.211 | .441/.045/.256 | .490/.053/.285 | .654/.335/.173 |

肉眼观察：
- **新着色**：白发明显更白更干净，发丝内有 Line Art 细线；脸是平涂，只留刘海投影；衣服和皮肤是硬边二阶。
- **加光影后**：三镜都有逆光日轮、暖色空气透视、前实后虚。SHIELD 左上太阳和光斑的位置、A3 的背景虚化程度，都比上一轮更接近原片。

## 仍不像原片之处
1. **白发太白**：原片白发其实是带灰紫阴影的浅灰。按这轮要求做白后，SEG3 特写的头发接近一片纯白，层次不足。如果要回调，建议 `--hair-lit 1.0 --hair-white 0.55`，并加宽阴影带（`hair_shadow_thr` 0.40）。
2. **SEG3 光影过曝**：加光影后整体发雾、对比低（均值 .654，std .173；原片 .567/.211）。原因是特写里体积雾、日轮辉光和高光暖调叠加。脸色仍然偏灰，因为 SEG3 段原有调色链里有去饱和和冷灰色调，会抵消皮肤的暖色。建议这个镜头用 `--fog 0.002` 或 `--no-fog`，后期 `--strength 0.7`，并把段落调色里的冷灰色调减弱。
3. **Line Art**：线是均匀的细线，没有原片手绘线那种粗细变化和断续。眼眶、鼻子、嘴的线主要靠贴图，原片的鼻梁和嘴部线更明显。
4. **脸部球形法线**：只修正了明暗；下巴、脸颊轮廓仍然取决于模型。头部中心是在单帧上估的，侧脸角度很大时，阴影位置可能偏。
5. **SHIELD**：逆光太阳和光斑做出来了，但锐利的金色横向星芒落在灭霸剑上，比原片花哨（可调 `--streak`）。原片暗部是偏青的灰云，我们偏暖褐。
6. **A3**：原片前景脸的位置和大小与我们不同，这是构图问题，不归本轮。原片左侧有彩虹色鬼影，我们的 Ghosts 偏暖，也更弱。
7. **只验证了单帧**：多机位段落要给每个机位一帧（`--calib-frames` / `--frames`）。整段的 DOF 跟焦、Line Art 帧间闪烁和稳定性**都没有验证**。Line Art 每帧都会重新计算，可能带来少量闪烁，需要看动画才能判断。
8. 远端 `/data/r10render/lookdev/`（277 MB：打包 blend、脚本、输出）留着方便复用，远端没有遗留进程。本机试渲时 Blender 退出仍报 “Not freed memory blocks”，属于已知的退出期现象。
