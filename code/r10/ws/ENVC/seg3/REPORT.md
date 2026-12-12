# ENVC · SEG3（4K f1384–1882）环境、逆光与云层天空

2026-12-09 · 只写了 `r10/ws/ENVC/seg3/`。这是候选交付，还没有通过 Lor 的目检。光环、巨光枪、斩击光束等特效全部原样保留，本单没有改动。

## 交付
- `seg3_env.blend`：由 `../src/apply_env_seg.py seg3` 从 `SEG3/round2b/SEG3-r2b.blend` 生成，输入文件只读（sha256 fd526e54…）。
- `seg3_env_960x540.mp4`：960×540，30 fps，499 帧（ffprobe 计数），16.633 s；EEVEE 12 spp，shadow_ray_count 4。
- `render/f_1384–1882.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/C0…C5_*.jpg`：每镜一页并排，左原片、右新片；C5 取 8 帧，覆盖整个高空段。原片帧只放在本机 `reference/src/`。
- `logs/`：build-receipt、fp_input/fp_output、compare_stats、probe。

## 复跑（在 ENVC 目录执行）
```
$B -b ../SEG3/round2b/SEG3-r2b.blend --disable-autoexec --python-exit-code 1 --python src/apply_env_seg.py -- seg3 $PWD/seg3/seg3_env.blend
$B -b seg3/seg3_env.blend --disable-autoexec --python ../../src/render_seq.py -- $PWD/seg3/render 960 540 12
ffmpeg -framerate 30 -start_number 1384 -i seg3/render/f_%04d.png -frames:v 499 -c:v libx264 -crf 16 -pix_fmt yuv420p seg3/seg3_env_960x540.mp4
python3 src/compare_seg.py seg3
```

## 改动（只动环境）
- **隐藏旧环境（36 个对象）**：
  - 三盏旧灯：`hero key`、`rim`、`warm backlight`。
  - 尖锥状的 `debris scattered outside fighting area`。
  - `far ridge*`、`broken columns*`、`broken cross beam*`，也就是 round2b 提到的“念珠/管子”占位。它们原本带 hide_render 关键帧，现在移进一个禁止渲染的集合，关键帧和 Action 本身没动。因此 f1584–1595 和 f1837–1882 之外，这些占位也不会再出现（原来的 f1780、f1820 里能看到它们）。
- **地面**：`ground`（200 m）换成焦痕灰烬材质。
- **新增环境**：三层环形山、两座远处格构塔、650 块碎石、4 处远景火加黑烟（离角色 11 m 以上）、尘雾和低空扬尘。远景尘雾顶部压到 6 m，这样 C2、C4、C5 的高机位往上拍时不会隔着一层白雾。
- **云层天空（本单重点）**：
  - 做法：World Shader 把视线投影到一层平面云层上，所以云会带透视地往地平线收拢。
  - 质感：域扭曲加 9 层噪声，分出薄云、厚云和云隙。
  - 受光：在朝太阳方向偏移一点的位置再采一次噪声，两者相减得到朝阳一侧的亮边。太阳附近的薄云更亮，云隙露出蓝灰色天空。
  - 太阳：日轮和光晕会被云遮挡衰减。
  - 每镜天空亮区：C1 仰拍时太阳在画面中部，C2 在左上，C4 在左上，C5 开头在画面中下。
- **灯光**：逆光太阳、后方轮廓光、相机侧补光按 6 个镜头分别取值，切点处切换。C3 是 38 m 高空俯拍，太阳仰角在这一镜单独抬到约 53°。原因是低角度太阳会让 58–108 m 外的山脊把整个场地罩进阴影，排查时逐项隐藏烟和山脊才找到这个原因。
- **合成**：原有的 Glare 保留，后面插入轻调色和 0.8 去饱和。

## 自检
- **冻结**：输入和输出各自重新打开后跑 verify，指纹逐字节一致。覆盖 1356 个受保护对象（含全部特效对象、关键帧、相机、姿态和链接库）。
- **渲染**：499 帧全部渲出，日志里没有段错误或 Traceback。
- **各镜平均亮度 Y**（原片 / 新片）：

  | 镜头 | 全画面 | 上三分之一 | 下三分之一 |
  |---|---|---|---|
  | C0 | 90 / 83 | — | — |
  | C1 | 146 / 147 | — | — |
  | C2 | 107 / 95 | 132 / 127 | — |
  | C3 | 86 / 58 | — | — |
  | C4 | 133 / 137 | — | — |
  | C5 | 99 / 119 | — | — |

  亮度由 Lor 在合成阶段统一调色。
- **脸**：f1540 艾尔妲近景目检，脸干净，没有灰脏阴影。

## 仍不符合
1. **云的颜色偏暖白、偏亮。** 太阳附近的云比原片白（f1440、f1625），整体缺少原片那种深蓝灰、对比强烈的暗云。云在低仰角处被平面投影拉成条纹，原片是体积感更强的积云。
2. **远山太大、太平。** C2 的远山比原片高、离得近，颜色偏浅灰，看起来像平面剪影。原片是暗色起伏的山体，前景有大量暗色碎岩。新片 C2 地面偏亮，C3 也缺原片的碎岩块。
3. **C5 后段地面过平。** f1780–1820 俯冲段的地面是平整的棕色，原片是带运动模糊的碎石和小火。
4. **天空和太阳不是同一个。** 天空亮区和太阳都是每镜手摆的，不对应同一个物理太阳。
5. **脚本版本。** `apply_env_seg.py` 在跑 seg3 时加了几项只对 seg3 生效的配置：`lamp_zmin`、`fire_clear`、`fog_top`、`strong` 云层分支，以及塔不投影。seg1、seg2、seg5 的配置值没有变，但没有用当前版本的脚本对它们重新验证。

## SHA256
- seg3_env.blend `38eacd7ff728e94f199f0ee9c15c1882c1026edb3d2249cd44138a730e46d7cf`
- seg3_env_960x540.mp4 `50ce00b7c9af829ec7a1ac8eb3dfa108481fbd238771141553c2f370affebb14`
- src/apply_env_seg.py `942d988d6568e771261f9aa2d2815773076db935ecba3b2fc308292e4165065c`
