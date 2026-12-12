# ENVC · SEG6（4K f2980–3381）环境、逆光与紫色能量雾

2026-12-09 · 只写了 `r10/ws/ENVC/seg6/`。这是候选交付，还没有通过 Lor 的目检。

## 输入
按主控更正，使用 `SEG6/round2/SEG6.blend`（灭建国新外观，sha256 df229526…），不用旧的 `SEG6/SEG6.blend`。旧版只渲过样张，没有交付。

原有对象全部保留，没有改动：
- 传送光柱 `teleport K/L/R`、响指星芒 `snap star`、`fog sweep`；
- 每个镜头的白闪 `flash`；
- 灭建国的眼光（eyeglow / eyeflame / eyehalo）和王座。
- 灯 `father key` 与 `father purple rim` 只照灭建国那一侧，保留。

## 交付
- `seg6_env.blend`：由 `../src/apply_env_seg.py seg6` 生成。
- `seg6_env_960x540.mp4`：960×540，30 fps，402 帧（ffprobe 计数），13.400 s，EEVEE 12 spp，shadow_ray_count 4。
- `render/f_2980–3381.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/S1…S5_*.jpg`：每镜一页并排，左为原片，右为新片。原片帧只放在本机 `reference/src/`。
- `logs/`：build-receipt、fp_input/fp_output、compare_stats、probe、final_run。

## 复跑
```
$B -b ../SEG6/round2/SEG6.blend --disable-autoexec --python-exit-code 1 --python src/apply_env_seg.py -- seg6 $PWD/seg6/seg6_env.blend
$B -b seg6/seg6_env.blend --disable-autoexec --python ../../src/render_seq.py -- $PWD/seg6/render 960 540 12
ffmpeg -framerate 30 -start_number 2980 -i seg6/render/f_%04d.png -frames:v 402 -c:v libx264 -crf 16 -pix_fmt yuv420p seg6/seg6_env_960x540.mp4
python3 src/compare_seg.py seg6
```

## 改动（只动环境）
- **场景结构**：本段有两个舞台。主场在原点；灭建国单独在 x=60 的王座场景；不出镜的角色停在 y=200。因此做了以下处理：
  - 环境中心固定在 (0, 0)，不再按角色位置求平均。
  - 远山在灭建国周围 30 m 内压到地面以下。
  - S2/S5 两个灭建国镜头不放火和塔。
  - 后方轮廓光和补光在 S2/S5 改以 (60, 0) 为中心。
- **隐藏**：两盏旧灯 `warm backlight`、`cool fill`；6 张平面紫雾卡片 `purple fog 0–5`，它们在画面里是生硬的矩形。紫雾改为环境体积（见下）。
- **地面和远景**：`ground` 换成焦痕灰烬材质。加三层远山、一座远处格构塔（S4 画面右侧，对应原片）、650 块碎石、5 处远景火和烟、尘雾。
- **天空**：沿用分层云层；每镜单独设亮区、日轮强度和曝光：
  - S1 暖白逆光在右上；
  - S3 艾尔妲侧脸，太阳在脸的右侧；
  - S4 五人并排，背后是大片亮天，日轮在右上；
  - S2/S5 天空压暗，并加紫色调。
- **紫色能量雾**：新增 `ENVC violet energy fog`，放在灭建国周围，尺寸 26×22×9 m。
  - 两层 4D 噪声，随帧缓慢翻涌，形成丝缕状。
  - 以紫色自发光为主，散射为辅。
  - 灭建国身体和脸周围留出一块变稀的区域。
  - 合成里在 S2/S5 加紫色调。
- **脸部补光**：以下镜头的补光放在距视线点 3 m 处。
  - S1 德蕾琪娜特写、S3 艾尔妲侧脸特写：200 W。
  - S2/S5 灭建国：260 W。
- **合成**：保留原有的 Glare，之后接轻调色、0.8 去饱和、按镜头切换的色调。

## 自检
- 冻结：输入和输出各自重新打开后的指纹逐字节一致。覆盖 11630 个受保护对象，含全部角色、Robin、灭建国、特效对象、Action、相机和姿态。
- 402 帧全部渲出。build 和 render 日志里段错误、Traceback、PyDriver 报错的计数都是 0。
- 各镜平均亮度 Y（原片 / 新片）：

  | 镜头 | 原片 | 新片 |
  |---|---|---|
  | S1 | 128 | 93 |
  | S2 | 128 | 134 |
  | S3 | 135 | 89 |
  | S4 | 114 | 107 |
  | S5 | 142 | 138 |

  亮度由 Lor 在合成阶段统一处理。
- 脸部：S1 德蕾琪娜和 S3 艾尔妲目检干净。

## 仍不符合
1. **S2/S5 紫雾**：
   - 新片是偏灰白、偏均匀的一层薄雾。原片是高反差的亮紫丝缕，有强光源，灭建国本人比较暗，背景是暖金色天空。
   - 雾的体积噪声在 EEVEE 体积网格上出现细密的格点纹，在王座背板和胸口上看得到。
   - 后方天空的云在紫色调下仍偏白。
   - 灭建国的脸偏灰、偏平，胡须呈颗粒状（可能来自新外观的材质，我没有改）。
2. **S1/S3 特写**：机位略俯，背景几乎全是地面。原片在角色背后是亮天、远山和逆光光晕；新片补不出这些。
3. **S4**：远山偏近、偏尖。原片右侧的塔是多层的平台结构，新片是格构塔。
4. **f3370 白闪**：原片是整屏白，新片偏灰。白闪来自原有的 `flash` 对象，紫雾叠在它前面导致变灰，我没有动这个对象。
5. 天空亮区按镜头单独摆放，不是同一个物理太阳。
6. **脚本**：`apply_env_seg.py` 为 seg6 新增了 `center`、`shot_center`、`env_skip`、`ridge_hole`、`purple_fog` 五个参数，只在 seg6 配置里使用。没有在其他段落上重新验证。

## SHA256
- seg6_env.blend `2846e9c75a82e759e0350e5353617363e0740013dc9fa76f4bd7a80ee149f2c7`
- seg6_env_960x540.mp4 `a0e4ef128666d2875865b1b825d0b905783fd3192861ab14c4294763a1aa7823`
- src/apply_env_seg.py `73b45296ea85c1fb8784fef5b5849e9b1c02cc487fd85fefbbc55eafde953600`
