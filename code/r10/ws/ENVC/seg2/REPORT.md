# ENVC · SEG2（4K f730–989）环境与逆光

2026-12-09 · 只写了 `r10/ws/ENVC/seg2/`。这是候选交付，还没有通过 Lor 的目检。

## 交付
- `seg2_env.blend`：由 `../src/apply_env_seg.py seg2` 从 `SEG2/round2/SEG2-r2.blend` 生成。输入只读，sha256 为 bdf217d8…
- `seg2_env_960x540.mp4`：960×540，30 fps，260 帧（ffprobe 计数），8.667 s，EEVEE 12 spp，shadow_ray_count 4。
- `render/f_0730–0989.png`：用 `r10/src/render_seq.py` 渲染。
- `compare/S20…S25、B00_*.jpg`：每镜一页并排，左为原片、右为新片。原片帧只在本机 `reference/src/`。
- `logs/`：`build-receipt.json`、`fp_input.txt` / `fp_output.txt`、`compare_stats.json`、`probe.json`。

## 复跑
与 seg1 相同，把参数换成 `seg2`，输入换成 `../SEG2/round2/SEG2-r2.blend`。编码时 `-start_number 730 -frames:v 260`。

## 改动（只动环境）
- **隐藏的旧环境**：灯 `hero key`、`rim`、`warm backlight`；尖锥状的 `debris scattered outside fighting area`；十字架状的 `broken columns*` 和 `broken cross beam*`；`far ridge*`。
- **保留未动**：`R2 sword glow`、接触点光、`R3 B06 halo` 等 FX 和动画对象。
- **地面**：`ground` 换成焦痕灰烬材质，并向外延伸到 96 m。
- **远景**：
  - 三层环形山；
  - 两座远处格构塔，一座在 S20 画右（原片 f760），一座在 S23/S25/B00 画右上；
  - 650 块碎石，避开角色骨骼和相机轨迹。
- **雾与火**：远景尘雾、低空扬尘，9 处远景火加黑烟。
- **天空**：World Shader。每镜的天空亮区、太阳灯方向、后方轮廓光、相机侧补光都在切点切换常量：
  - S20 太阳在画右；S21/S22 亮区在左上；S24 太阳在左上；B00 为亮雾；
  - S25 降低太阳强度，合成里加冷灰色调；
  - S21/S22 中挽昼近景和 S25 小挽昼的补光为 520 W。
- **合成**：原有的 Glare → HueSat → Mix（粉色 / 蓝色叠加的关键帧）全部保留。ENVC 的调色、去饱和和 S25 冷色调只插在 Glare 与 HueSat 之间。

## 自检
- 冻结：输入和输出重新打开后的指纹逐字节一致。覆盖相机、角色、武器、R2 paper、FX、Action、标记和 TITAN 链接库。
- 260 帧全部渲出，日志里没有段错误或 Traceback。
- 平均亮度 Y（原片 / 新片）：

  | 镜头 | 全画面 | 上三分之一 | 下三分之一 |
  |---|---|---|---|
  | S20 | 81 / 83 | 97 / 80 | 67 / 83 |
  | S21 | 130 / 108 | 171 / 111 | — |
  | S22 | 122 / 92 | 168 / 91 | — |
  | S23 | 100 / 81 | 150 / 92 | — |
  | S24 | 83 / 81 | 134 / 79 | 41 / 82 |
  | S25 | 85 / 80 | 111 / 79 | — |
  | B00 | 102 / 88 | 151 / 83 | — |

## 仍不符合
1. **天空普遍偏暗，地面普遍偏亮。** 原片 S20–S24 和 B00 有大面积亮云和日轮，新片上三分之一比原片低 15–70。天空曝光已提到 1.6–2.2，但这些机位上方大多被角色和雾遮住，收效有限。地面下三分之一比原片高 15–40。
2. 中挽昼跃斩段（S20）缺少原片的云层戏剧感。S24 原片左上的日轮看不到。
3. 原片 S21/S22 的蓝色速度线、S24 的火花，以及 f852 的整屏蓝闪，都属于 SEG2 原有 FX 或缺失的 FX，本单没有做。
4. 远景火呈粉橙色光斑。格构塔比原片的多层塔简单。
5. 天空和太阳是每镜手动摆放的，不是同一个物理太阳。

## SHA256
- seg2_env.blend `9f67d1827576b82e81263452d7ec7b23f640ef4a33fc10fbdc44822d1df5e2fb`
- seg2_env_960x540.mp4 `8d3f929e49731c26abcd91b57181f7fac0df62358b225d2f55a59864e3cc7bd3`
- src/apply_env_seg.py `8f2b28f544c317a31a427170331a9e06ad4c7e848025782134b0c0f124ce4580`
