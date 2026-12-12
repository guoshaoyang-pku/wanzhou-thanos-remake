# ENVC · SEG1（4K f332–486）环境与逆光

2026-12-09 · 只写了 `r10/ws/ENVC/seg1/`。这是候选交付，还没有通过 Lor 的目检。

## 交付
- `seg1_env.blend`：由 `../src/apply_env_seg.py seg1` 从 `SEG1/SEG1-R10-r3.blend`（REPORT 指定的主候选）生成。输入只读，sha256 为 66fee055…
- `seg1_env_960x540.mp4`：960×540，30 fps，155 帧（ffprobe 计数），5.167 s，EEVEE 12 spp，shadow_ray_count 4。
- `render/f_0332–0486.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/S1A|S1B|S1C_*.jpg`：每镜一页并排，左为原片、右为新片。原片帧只在本机 `reference/src/`，没有进入渲染。
- `logs/`：`build-receipt.json`、`fp_input.txt` / `fp_output.txt`、`compare_stats.json`、`probe.json`。

## 复跑（在 ENVC 目录执行）
```
B=~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender
$B -b ../SEG1/SEG1-R10-r3.blend --disable-autoexec --python-exit-code 1 --python src/apply_env_seg.py -- seg1 $PWD/seg1/seg1_env.blend
$B -b seg1/seg1_env.blend --disable-autoexec --python ../../src/render_seq.py -- $PWD/seg1/render 960 540 12
ffmpeg -framerate 30 -start_number 332 -i seg1/render/f_%04d.png -frames:v 155 -c:v libx264 -crf 16 -pix_fmt yuv420p seg1/seg1_env_960x540.mp4
python3 src/compare_seg.py seg1
```

## 改动（只动环境）
- **灯光与地面**：隐藏 `SEG1 neutral back rim` 和 `SEG1 soft front` 两盏灯。地面 `SEG1 neutral floor` 换成与 CLASH 相同的焦痕灰烬材质。
- **远景**：三层环形山，网格加密到 1440 段，加高频起伏，使 S1B 长焦下的山脊是锯齿形。S1C 背景右侧远处有一座格构塔。
- **碎石**：650 块碎石和少量巨石，按角色骨骼和相机轨迹逐帧避让（26208 个采样点）。
- **雾与火**：远景尘雾、低空扬尘，5 处远景火加黑烟，火的位置由每镜视线自动选在战斗区外。
- **天空**：World Shader，只对相机光线可见。每镜的亮区和太阳灯方向用 frame 驱动在切点切换常量：S1B 太阳在灭霸头部左上方（对应原片），S1C 天空暗、偏冷。
- **补光**：相机侧柔光的位置和强度按镜头设定，S1C 两位挽昼的正脸用 520 W。
- **合成**：原片段没有合成节点。新建的链路为辉光 → 轻调色 → 0.8 去饱和 → S1C 冷色。

## 自检
- 冻结：输入和输出各自重新打开后跑 `apply_env_seg.py seg1 verify`，指纹逐字节一致。覆盖 4591 个受保护对象的结构、网格、材质、Action 关键帧，逐帧相机、骨骼姿态和链接库哈希。
- 155 帧全部渲出，渲染日志里没有段错误或 Traceback。
- 平均亮度 Y（原片 / 新片，取整镜平均）：

  | 镜头 | 全画面 | 上三分之一 | 下三分之一 |
  |---|---|---|---|
  | S1A | 67 / 50 | 86 / 57 | — |
  | S1B | 68 / 110 | 109 / 172 | 36 / 64 |
  | S1C | 93 / 76 | 104 / 70 | — |

- 正脸：在 f450、f470 目检，没有灰脏阴影。

## 仍不符合
1. S1B 偏亮：天空和雾形成的亮幕太强，原片的暗云和逆光剪影感不足。把天空曝光降到 0.4 几乎没有变化，判断主要来自雾的散射。
2. S1A 俯拍偏暗，缺少原片的暖色扬尘光带和成片大岩块；碎石偏小。
3. 原片 S1A 尾段的速度线和冲锋扬尘拖影没有做，属于 FX。
4. 远景火在景深虚化后呈粉橙色光斑，不如原片那样红。
5. 天空亮区是每镜手动摆放的，不是同一个物理太阳。

## SHA256
- seg1_env.blend `350d0b899b13b602207efbab541d1699c2f64240c6a269c3ee0dd9be7f5447f5`
- seg1_env_960x540.mp4 `8762bb2d0facfd1ce253aceee71145f141415f31bee87604b574cdf3fbc82a44`
- src/apply_env_seg.py `8f2b28f544c317a31a427170331a9e06ad4c7e848025782134b0c0f124ce4580`
