# CLASH · R10 艾尔妲首次接触 blocking

状态：**原生 blocking 候选已交付，可供 Lor 独立复测；不宣称同机位逐像素复刻或最终美术完成。** 工作区仅本目录。原片与角色资产不上传；原片取帧、对照板只留本机 reference/，未作为渲染输入。

## 输出（均相对此目录）

- `clash_blocking.blend`：最终可编辑原生场景，Blender 全局帧 487–729。
- `CLASH-R10-blocking-960x540.mp4`：960×540 EEVEE 12 spp，243 帧，30 CFR，8.100 s，无音频。
- `render/f_0487.png` … `render/f_0729.png`：243 张原生 PNG。
- `witness/independent_geometry.json`：最终场景重开后实际枪剑三角网格、身体交叉、替身手/脚、光源检查；`witness/saved_rig.json`：实际鞋底与两手逐帧重开读回。
- `witness/encode.json`：PTS、逐帧编码次序、PNG/视频 SHA256、两处切点图像差。
- `reference/local_compare_{key,contact,burst}.jpg`：源/候选同帧号并排本机证据（上源下候选）；`reference/scene_scores.txt`、`reference/source_cyan_clusters.json`：源片独立计算。6 张初检样张及旧迭代放 witness/，以 render/ 和 decoded_f* 为最终版。
- `input.sha`：官方 rig、prop、axes 的输入哈希，复核一致。

## 生成命令（从 CLASH 工作目录，Mac 本机）

```sh
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p render witness/flash_test reference
"$B" -b --factory-startup --disable-autoexec -t 4 --python-exit-code 7 --python src/build_release.py
# build_release.py 生成原生场景和6张样张；确认后校准单帧闪光
cp clash_blocking.blend clash_blocking_preflash.blend
"$B" -b clash_blocking_preflash.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/flash_calibrate.py
"$B" -b clash_blocking.blend --disable-autoexec -t 4 --python-exit-code 7 --python src/render.py
ffmpeg -nostdin -v error -framerate 30 -start_number 487 -i render/f_%04d.png -frames:v 243 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart CLASH-R10-blocking-960x540.mp4
"$B" -b clash_blocking.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify_geometry.py
"$B" -b clash_blocking.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify_saved_rig.py
python3 -B src/verify_encode.py
shasum -a 256 -c input.sha
```

实际本轮先全段渲染后校准 f671，仅重新渲染并替换该帧；以上完整重跑等价地先校准再全段渲染。源片 scene score 可复跑：
```sh
ffmpeg -nostdin -v error -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -vf "scale=480:270,select='gte(scene,0)',metadata=print:file=reference/scene_scores.txt" -an -t 24.4 -f null -
python3 -B src/source_metrics.py
```

## 自检

| 项目 | 实测 | 判定 |
|---|---|---|
| 源片起点 f487 | scene score 0.037859；不是 >0.08 候选切点 | 从镜 A 中途起，不新增切镜 |
| 镜头边界 | A f487–562 (76f)，B f563–587 (25f)，C f588–729 (142f)。相机标记与实际切换 f563/f588，零帧偏差；f730 下一镜属范围外 | 过（以 Lor 逐帧计数为准，非 AGY 表中近似 75/24/141） |
| MP4 读回 | 243/243 编码帧分别匹配原生 PNG、无近邻错序/并列；局部 PTS 0–8.066667s，含末帧时长 8.100s | 过 |
| f607（20.233s）真实刃尖 | 顶点 348，权重 Ctr_Wp_Blade_01，原生 −Z 端；+Z 是尾端，旧顶点 2267 不能当枪尖。真实剑面最近距离 1.500 mm，交点容差 <50mm | 过 |
| 零反持 | 整段物理刃向对 +X 最小 dot=0.65209，方向不反；枪刃向前 | 过 |
| 双手握持 | 主驱动→武器 CHILD_OF；左右 socket 各自 CHILD_OF 武器，左右手骨 COPY_TRANSFORMS socket；避免同时对武器叠加两份约束造成循环。最大左右实际掌点误差 0.000492 mm，腕链最大闭合误差 1.410 mm | 过（指节闭合/真实手掌包覆仍需美术） |
| 几何相交 | 243 整数帧＋f603–614 额外33个四分之一帧，真实兵刃三角面重叠均0；C 段整数帧和该子帧样本，艾尔妲身体 vs 替身身体/剑、艾尔妲武器 vs 替身身体均0 | 样本通过；不等于连续时间任意子帧/自身披风碰撞全过 |
| 艾尔妲贴地 | L189/R190 支撑鞋底帧，296个固定鞋底顶点（148/脚）。间隙 L 3.791–4.085 mm，R 3.733–4.015 mm；穿地0；单帧平移最大 L 0.334/R 0.440 mm | 过（平面 blocking 地面） |
| 替身脚/剑 | 替身支撑靴 L190/R191，支撑期相邻帧水平漂移0；剑下端最小离地127.7mm；手代理点到剑柄误差0 | 过（替身几何，不是真实人体蒙皮） |
| 双向冲刺与制动 | f606→607 刃尖 X +5.42 m/s，替身根 X −6.58 m/s；f607–609 刃尖漂移0；f610 后恢复，f666 后分离、双向震退 | blocking 过 |
| 受光/闪光 | f607 前接触点灯 0 W；f607 起点光；f666–667 负片、f668–670 去色、f671 单帧亮白（编码 RGB 250，源 f671 均值249.07），f672 后蓝色点光。不将 f666–707 高 scene score 当成切点 | timing proxy，不是最终蓝电/径向震波 |
| 本地范围 | 仅 CLASH，资产三个 SHA256 一致；无源片/模型外传、无 Codex、无 4K 渲染 | 过 |

f607 新刃尖世界位置约 (-0.0060,-0.0470,1.4577)m，正交近剑面点相距1.5mm，屏幕投影约 (0.482,0.443)，左上归一化原点。碰撞前最小整数帧间隙401.5mm（f606），后续角力至f665保持1.5mm。碰撞后灯光的视觉强度及方向不是物理破坏模拟。

## 仍不像原片 / 验收边界

1. 灭霸只有明确标注的简单几何替身（双臂、双足、身体根和斜横双刃剑），尚未使用最终真人比例资产，肩甲、面部表演、真正双手蒙皮握剑不能算通过。
2. 源片对照板仅本机保存，当前 source cyan 聚类 f607 主亮区中心约 (0.705,0.383)，不能把蓝光质心当成枪尖/剑真实交点。候选接触点已按原片的动作方向、时刻和胸前斜横剑阻挡构造，**精确二维接触点、剑斜角与原片同机位轮廓尚未独立标注复测**，不能宣称源片空间构图逐项一致。镜 A/B/C 焦距分别45/52/26mm，是 blocking 选择；镜 B 有意近景，f563 枪尖投影超画右（x≈1.158）。f487 的前一镜余量未渲，f730 属下一 WS，不承诺边界外接缝。
3. 鞋底检测是平面、每脚148个原生评估顶点的接触指标；不是所有身体面片自碰撞证明。披风和头发只有轻量滞后骨驱动，未做物理缓存或完整穿插审计。手指握合、面部神态只基础形态键。
4. 光照、废墟、空间蓝电、冲击环、径向模糊、色散仍是 blocking/未制作；f693–707 后续原片光效节拍尚未逐项复现。f666–671 只保留基本事件，不能声称整体电影观感或 AGY 全部 P0–P3 完成。未渲1080p/4K，也未接入主片。
5. Lor 可优先看 `reference/local_compare_contact.jpg`、`reference/local_compare_key.jpg`，标定实际源片剑/枪尖的像素坐标，再在替身升级时修相机与接触空间位置。任何未通过的原片轮廓指标不记通过。


## 最终文件校验

- MP4 SHA256: `2a40939d62cd0865f79bc7a10d567630aad80b2227a8048aec7fdd13254ff490`
- Blend SHA256: `6a416a2055237b2aa3593e1c08ae461728c097843b2dc4c34af4cdb596586226`
- f563 实际图像切换 RGB MAE@160×90: 19.380（邻帧 0.433/1.793）。
- f588 实际图像切换 RGB MAE@160×90: 21.866（邻帧 0.969/0.811）。
