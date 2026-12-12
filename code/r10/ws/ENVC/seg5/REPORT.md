# ENVC · SEG5（4K f2492–2979）环境与逆光

2026-12-09 · 只写了 `r10/ws/ENVC/seg5/`。这是候选交付，还没有通过 Lor 的目检。

## 交付
- `seg5_env.blend`：由 `../src/apply_env_seg.py seg5` 从 `SEG5/SEG5-r4.blend` 生成。输入只读，sha256 为 569c25e0…
- `seg5_env_960x540.mp4`：960×540，30 fps，共 488 帧（ffprobe 计数），16.267 s，EEVEE 12 spp，shadow_ray_count 4。
- `render/f_2492–2979.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/S1…S7_*.jpg`：每镜一页并排，左原片、右新片。原片帧只在本机 `reference/src/`，没有进入渲染。
- `logs/`：`build-receipt.json`、`fp_input.txt` / `fp_output.txt`、`compare_stats.json`、`probe.json`。

## 复跑（在 ENVC 目录执行）
```
$B -b ../SEG5/SEG5-r4.blend --disable-autoexec --python-exit-code 1 --python src/apply_env_seg.py -- seg5 $PWD/seg5/seg5_env.blend
$B -b seg5/seg5_env.blend --disable-autoexec --python ../../src/render_seq.py -- $PWD/seg5/render 960 540 12
ffmpeg -framerate 30 -start_number 2492 -i seg5/render/f_%04d.png -frames:v 488 -c:v libx264 -crf 16 -pix_fmt yuv420p seg5/seg5_env_960x540.mp4
python3 src/compare_seg.py seg5
```

## 改动（只动环境）
- **灯光**：隐藏 `hero key`、`rim`、`warm backlight` 三盏旧灯。SEG5 的光环、花瓣和纹路特效，以及 S5 拖鞋道具，全部保留未动。
- **地面**：`ground` 换成焦痕灰烬材质，并向外延伸到 96 m。
- **远景**：
  - 三层环形山，网格 1440 段。
  - 一座远处格构塔，在 S5 远景画右。
  - 650 块碎石。
  - 7 处远景火加黑烟。
  - 尘雾和低空扬尘。
- **避让**：碎石、火和塔避开逐帧采样的角色骨骼、相机轨迹，以及带动画的道具网格。新增了道具网格这一项，是为了 S5 拖鞋代理。
- **天空与光**：天空亮区、逆光太阳、后方轮廓光、相机侧补光的位置和强度，都按 7 个切点切换常量。
  - S1、S6、S7 三个正脸近景：补光放到距角色视线点 3 m、200 W。测过三档：7.5 m / 1000 W 时脸偏灰，3 m / 700 W 时脸过曝，200 W 时干净且不过曝（f2500、f2900、f2950 目检）。
- **合成**：原有的 Glare 保留，在它和 Composite 之间插入轻调色和 0.8 去饱和。

## 自检
- 冻结：输入和输出各自重新打开后跑 verify，指纹逐字节一致。覆盖 4619 个受保护对象、全部 Action、488 帧逐帧相机和姿态，以及链接库哈希。
- 488 帧全部渲出，日志里没有段错误或 Traceback。
- 各镜平均亮度 Y（原片 / 新片）：

  | 镜头 | 全画面 | 上三分之一 | 下三分之一 |
  |---|---|---|---|
  | S1 | 151 / 110 | 167 / 100 | — |
  | S2 | 101 / 105 | — | — |
  | S3 | 98 / 94 | — | — |
  | S4 | 67 / 97 | — | — |
  | S5 | 54 / 63 | — | 28 / 62 |
  | S6 | 133 / 94 | — | — |
  | S7 | 114 / 90 | — | — |

  亮度由 Lor 在合成阶段统一调色匹配，本单没有追。

## 仍不符合
1. **正脸近景缺少天空和逆光。** S1、S6、S7 的相机略俯，背景几乎全是地面；原片背后是亮天、远山和逆光光晕。相机不能动，所以没有办法补出原片那种逆光。
2. **S2 广角缺云层戏剧感。** 原片 S2 广角有戏剧化的云层和光束，新片天空偏平。S5 远景的天空也没有原片那种云隙光束。
3. 远景火在景深虚化后呈粉橙色光斑。
4. 天空亮区和太阳是每镜手动摆放的，不是同一个物理太阳。

## SHA256
- seg5_env.blend `c5a0081ca9aaf7d117e89a3161fe06a668cc7ba972fdf8da4890e3a2f99a6c59`
- seg5_env_960x540.mp4 `15a5ce626bfb29ed001f2b31ecca637d016757ecea62e30663060e1c4e927610`
- 脚本：构建时 `apply_env_seg.py` 的 sha256 为 b6c035cd…。此后为 SEG3 又改过脚本，新增了 strong 云层分支、`fog_top` 和动画对象的隐藏方式。这些改动只在 seg3 配置下生效，seg5 配置的数值没有变。但改后的脚本没有在 seg5 上重新跑过，seg5 的输出是否完全一致未经验证。
