# R10 LOOK 第2轮 · request r10-LGT-20261209c

2026-12-09；本机 M5 RDC。全部写入隔离于 `r10/ws/LOOK/round2/`。A2/A3 继承第一轮最终派生场景，保留相机、动画、角色几何、灭霸占位。只改背景、灯光、材质、地形和光学效果。未改母版、第一轮、其他工作区或验收脚本；未调用 Codex、付费、注册、对外发布。4K 原片仅沿用第一轮本机 PTS 取帧作为对照，未进入任何渲染。

## 交付

- `A2_round2.blend` / `A3_round2.blend`，可编辑的 Blender 4.5.17 派生场景。
- `render/A2/f_0001.png..f_0048.png`（4K f106–153），`render/A3/f_0001.png..f_0075.png`（4K f154–228），全部 960×540 EEVEE 12 spp。
- `LOOK-round2-0-11s.mp4`，332 帧，30fps，11.066667s。A1/A4 原始编码片段 stream copy，无原片像素进入候选。
- `compare_f120.jpg`、`compare_f200.jpg`：同尺寸四联对照（4K 原片 / R10v3 / 第一轮 LOOK / 第二轮 LOOK），`sample_sheet.jpg`：两镜首中尾。
- `logs/roi-render.json`、`logs/roi-summary.txt`、`logs/timing-round2.json`、`logs/A2-freeze.json`、`logs/A3-freeze.json`、`logs/decoded-preservation.json`、`logs/ffprobe.json`。首版试验另留 `trial1/`，不混作最终输出。

## 生成命令（可复跑）

```bash
cd /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake
W="$PWD/r10/ws/LOOK/round2"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PATH="$HOME/miniconda3/bin:/opt/homebrew/bin:$PATH"
mkdir -p "$W"/{src,logs,samples,render/A2,render/A3,segments}
shasum -a 256 r10/ws/LOOK/A2_look.blend r10/ws/LOOK/A3_look_v3.blend r10/blend/A2_r10v3.blend r10/blend/A3_r10v3.blend > "$W/logs/input-sha-before.txt"
"$B" -b r10/ws/LOOK/A2_look.blend --disable-autoexec -t 4 --python-exit-code 1 --python "$W/src/round2b.py" -- A2 "$W" > "$W/logs/A2-build-b.log" 2>&1
"$B" -b r10/ws/LOOK/A3_look_v3.blend --disable-autoexec -t 4 --python-exit-code 1 --python "$W/src/round2b.py" -- A3 "$W" > "$W/logs/A3-build-b.log" 2>&1
# 先检查 samples/ 六张真实样帧；再运行完整渲染/拼接/校验。
bash "$W/src/render_round2.sh"
```

`round2.py` 为首版；`round2b.py` 为最终修订。复用了第一轮脚本中的哈希/节点辅助函数（只读）。两轮共 12 张样帧，最终实渲 123 张连续 PNG。沿用原有 miniconda3 Python 与 numpy/PIL，无安装。

## 实际变更

**A2**：世界空间云墙上左上太阳核心和宽晕（固定世界方向）；原生 Fog Glow 加少量 Streaks，非屏幕滤镜；760 W 暖色矩形边光及以世界方向、几何掠射角、原贴图 alpha 控制的窄暖 rim（33 个 PMX 材质）。新增真实破碎石网格（同一组合网格）和地面不规则起伏，暗化碎石反照率并保护行走走廊 y<3.2、|x|<1.18；不改人物网格。另在中景建立羽化空间密度/辐射的体积亮雾，4D Noise driver 缓动，降低橙染。首版雾过亮、碎石偏白，修订后保留亮雾同时恢复背景轮廓。

**A3**：左侧山坡保留暗调，右中景由距离/高度/世界 x 分区提亮，空间暖雾与小范围后方光源营造暖橙空气透视；3 组随地形贴合的细熔岩缝与局部暖点光（首版太粗，修订缩窄）；压近地反照率（原第一轮坡度颜色乘 .125）、降低镜面反射；面部保留原 PMX 贴图与 alpha，NPR 亮度提至 3.40，局部暖发缘光与同样方向性 rim，不改 PMX 几何、表情或原 DOF。

## 固定 ROI 复测（整段 PNG）

Y' 中位数 0–255，采用第一轮相同 ROI 坐标；脸与腿根据可见皮肤分别取语义对应窗口，不是同一世界点。所有精确坐标、RGB、色偏、亮度标准差与白像素比例见 `logs/roi-render.json`。

| ROI | 原片 | R10v3 | 第一轮 LOOK | 第二轮 |
|---|---:|---:|---:|---:|
| f120 左上太阳/天空 | 245.91 | 215.20 | 241.40 | 251.20 |
| f120 中央天空 | 150.90 | 110.12 | 145.56 | 151.56 |
| f120 左地面 | 83.41 | 124.96 | 80.40 | 76.61 |
| f120 中央地面 | 59.92 | 102.06 | 64.84 | 62.19 |
| f120 中景间隙 | 117.35 | 71.68 | 67.98 | 120.91 |
| f120 腿部皮肤 | 125.23 | 86.62 | 110.79 | 119.79 |
| f120 灭霸附近胸甲窗口 | 85.04 | 78.42 | 62.28 | 96.05 |
| f200 右上天空 | 229.39 | 197.06 | 237.18 | 238.04 |
| f200 右中背景 | 138.10 | 97.56 | 83.12 | 141.82 |
| f200 右地面 | 69.77 | 130.77 | 125.18 | 87.26 |
| f200 脸颊 | 226.08 | 132.13 | 182.16 | 211.50 |

f120 腿部 R−B 34.31（原片34.45，第一轮32.09）；地面中央亮度标准差18.68（原片11.00，第一轮6.24），证明局部地面变化增多，不等价于完全匹配纹理。f200 中景 R−B 33.07（原片30.64，第一轮24.78），右中景暖雾亮度和彩色方向都接近。脸颊 R−B 28.60（原片44.51，第一轮39.61），更亮但偏白；右地仍比参考高17.49码值。原片太阳左上 ROI 标准差9.08，候选2.09，仍太均匀。灭霸窗口 R−B 从第一轮39.30→33.15，仍高于参考15.77（非精确胸甲分割）。

## 冻结与剪辑验证

所有四个输入 blend SHA256 前后完全一致（`logs/input-sha-before.txt` 与 `logs/input-sha-final.txt`）。两镜原 Action FCurve 坐标/手柄/插值哈希，逐帧 camera world matrix/lens/shift/DOF 哈希均相同；新增原 PMX / titan 选定网格顶点坐标、顶点/面数、matrix_basis 哈希前后相同。A2 关键哈希 c7143df8 / 466d8495 / bf6e9349；A3 1081f0b4 / 95b48a16 / 09d6cd4f（完整见 freeze JSON）。未做逐帧脚底碰撞独立审计，地形走廊只是保护措施。

原版 `verify_timing.py` 最终复测：

| 指标 | R10v3 | 第一轮 LOOK | 第二轮 |
|---|---|---|---|
| 总帧数 | 332 | 332 | 332 |
| 硬切 | 106/154/229 | 106/154/229 | 106/154/229 |
| other_gt0.2 | [] | [] | [] |
| E1 | true | true | true |
| A1 锁机 / MAD | 1.0 / .50 | 1.0 / .50 | 1.0 / .50 |
| A3 first/half/settle | 169/178/184 | 167/178/183 | 167/177/182 |
| A3 后段位移 | 6 | 6 | 6 |
| A4 first10/total/MAD | -14/-20/5.62 | -14/-20/5.62 | -14/-20/5.62 |

A1/A4 解码帧 MD5 分别 **106/106、103/103** 与 R10v3 相同。A3 MAD 阈值因背景和角色材质发生漂移，非修改动画；Lor 上轮已接受 first=167 的亮度漂移。本轮 half/settle 另提前1帧，明确留给 Lor 复检，不将全部指标标为完全一致。时间线 4K f0–331 无补帧/删帧。

## 剩余偏差及建议

- A2 太阳和暖边光已可见，亮雾和地面核心 ROI 明显接近原片；太阳光晕仍偏宽/均匀，欠精细透镜鬼影与云边；碎石呈程序化棱面，距真实断裂废墟纹理尚有差距。腿/裙边仍不及原片的强金色；右披风内侧仍偏亮。
- A2 占位灭霸仍有假甲、蹲伏/握剑不符合原片、雾中胸甲仍偏橙。这不是可在 LOOK 内解决的动画/模型问题，未修改占位几何。
- A3 背景右暖雾、局部熔岩、面部提亮均可见；地面仍比参考亮，背景轮廓仍低模、雾有明显灰阶分区、脸偏白少桃暖色，发缘和肩部受光还可进一步精细化。受冻结机位及表演限制，主角占画与参考依旧不同。
- 建议以第二轮作为 LOOK 候选交 Lor；硬切、冻结与实际渲染验证通过，观感改善明显，但不声称全部视觉目标达成，且完整 MAD 数值并未完全相同。
