# ENVC · SEG4（4K f1883–2491）环境与逆光

2026-12-09 · 只写了 `r10/ws/ENVC/seg4/`。这是候选交付，还没有通过 Lor 的目检。以下特效对象原样保留，没有改动：紫环（violet wave / ray / contact core / point）、蓝盾（blue sword trail / contact core / point）、spark，以及 f2041 的黑帧（`SEG4 black flash` 和 SEG4_BLACK 相机）。

## 交付
- `seg4_env.blend`：由 `../src/apply_env_seg.py seg4` 从 `SEG4/round3/SEG4-r3.blend` 生成，输入只读（sha256 4c6996ef…）。
- `seg4_env_960x540.mp4`：960×540，30 fps，609 帧（ffprobe 计数），20.300 s；EEVEE 12 spp，shadow_ray_count 4。
- `render/f_1883–2491.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/*.jpg`：6 页并排，左原片、右新片，按镜头组划分：C00–01、C02–04 紫环、C05–07、C08–10、C11–12、C13–14。原片帧只在本机 `reference/src/`。
- `logs/`：build-receipt、fp_input / fp_output、compare_stats、probe、final_run。

## 复跑
```
$B -b ../SEG4/round3/SEG4-r3.blend --disable-autoexec --python-exit-code 1 --python src/apply_env_seg.py -- seg4 $PWD/seg4/seg4_env.blend
$B -b seg4/seg4_env.blend --disable-autoexec --python ../../src/render_seq.py -- $PWD/seg4/render 960 540 12
ffmpeg -framerate 30 -start_number 1883 -i seg4/render/f_%04d.png -frames:v 609 -c:v libx264 -crf 16 -pix_fmt yuv420p seg4/seg4_env_960x540.mp4
python3 src/compare_seg.py seg4
```

## 改动（只动环境）
- **隐藏的旧环境**：灯 `SEG4 key`、`SEG4 neutral reverse`、`SEG4 rim`，以及 6 个方块占位 `SEG4 distant landmark 0–5`。
- **地面**：`SEG4 ground`（90 m）换成焦痕灰烬材质，外圈从 44.5 m 延伸到 96 m。
- **远景**：三层环形山（本段把高频起伏降到 0.035，避免锯齿状尖峰）；两座远处格构塔，位置对应 C08 右侧和 C00 左侧；650 块碎石；9 处远景火加黑烟。
- **尘雾**：远景尘雾和低空扬尘，雾顶 8 m。
- **天空**：沿用 SEG3 的平面云层（strong 云）。每个镜头单独设定天空亮区方向、日轮强度和曝光。
  - C00 的日轮放在左上，对应原片 f1883 起的灭霸仰拍。
- **紫色调**：紫环段 C02–C06（f1929–2125）里，天空乘紫色 (0.66, 0.46, 1.0)，合成里也加按镜头切换的紫色调；C07 用淡紫。
- **补光**：林德薇恩近景（C05、C06）和小挽昼持盾近景（C10）的补光，放在距视线点 3 m、200 W 处。
- **切换方式**：本段有 16 个切点，按镜头变的值写成驱动表达式会超过 Blender 的 256 字符上限。首轮因此全部失效，画面全黑。现在改为在 ENVC 自己的数据上打 CONSTANT 关键帧，Action 名一律以 `ENVC ` 开头，不碰任何原有 Action。
  - 例外：灯光位置、旋转和补光强度仍然直接写在灯对象和灯数据上，因为这些灯本身就是 ENVC 新建的。
- **合成**：原有的 Glare 保留，后面依次接轻调色、0.8 去饱和、按镜头切换的色调。

## 自检
- **冻结**：输入和输出各自重新打开后跑 verify，指纹逐字节一致。覆盖 4647 个受保护对象，包括全部特效、相机、姿态、Action 和链接库。
- **渲染**：609 帧全部渲出；build 和 render 日志里段错误、Traceback、PyDriver 报错均为 0。
- **亮度**：各镜头组平均亮度 Y（原片 / 新片）如下，亮度匹配由 Lor 在合成阶段统一处理。

| 镜头组 | 全画面 | 上三分之一 |
|---|---|---|
| C00–01 | 127 / 122 | 142 / 153 |
| 紫环 C02–04 | 96 / 80 | — |
| C05–07 | 106 / 84 | — |
| C08–10 | 77 / 97 | — |
| C11–12 | 81 / 74 | — |
| C13–14 | 98 / 82 | — |

- **脸**：f2110 林德薇恩近景目检，脸干净，没有灰脏阴影。

## 仍不符合
1. **C00/C01 天空偏白灰。** 原片是深蓝灰的暗云，阳光从左上斜射，光束很强；新片只有云层轮廓，缺光束和体积感。远山前的低尘偏亮、偏米色。
2. **紫环段暗紫感不足。** 原片紫环段背景是低反差、发灰的暗紫，有大面积紫雾和光斑；新片只靠天空和调色上紫，地面仍是灰褐色。原片的斜向光带和镜头紫雾属于特效，本单没有做。
3. **C08–C14 的地面和远景不够暗、不够碎。** 原片是暗色碎石废墟，前景有火和飞溅的火星，远处是塔和断墙；新片地面偏亮、偏平，碎石偏小。结尾灭霸翻滚段的扬尘只有环境层的低空尘，没有跟随撞地的尘土爆发（属于特效）。
4. **远山偏尖、偏近。** 远山轮廓比原片尖，且离得近。两座格构塔在 C01 远景里同时出现在左右两侧，显得对称、不自然。
5. **天空亮区按镜头单独摆放。** 不是同一个物理太阳贯穿全段。
6. **脚本改动。** `apply_env_seg.py` 这次新增了几项：`ridge_hf`、`outer_r`、`tint`，以及切点超过 8 个时改用关键帧。旧段落用的切换方式不变（seg1、seg2、seg5、seg3 的切点都不超过 7 个，仍走驱动），但这三项新增改动之后没有在旧段落上重新验证。

## SHA256
- seg4_env.blend `f36b9705558257e3b6caa84b9e0a67caf38bb8d13b9677a03379d6166d5f3a98`
- seg4_env_960x540.mp4 `574d7546ff68655acfdfdc74c95a2988ec60b89009a602824c625074abf9af04`
- src/apply_env_seg.py `3ddc63eddc94c7d5fbabd2e96ff2b818b52d1fb41cd7760422a6e1bcf90b773d`
