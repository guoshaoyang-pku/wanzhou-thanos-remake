# LOR-PLAN · R10 主控派单（Lor 为主控与质检）

更新：2026-12-09（Asia/Shanghai）。所有 worker 先读本文件、`README.md`、`audit/LOR-TIMING.md`、`audit/AGY-RESULT.md`。

## 共同规则（每个 worker 必须遵守）
1. **只写自己的工作区** `r10/ws/<WS>/`。不改 `r10/blend/`、`r10/src/`、其他 ws、原工程 `~/Desktop/workdir/video-replica-BV1cQCMzXET6`（只读）。需要别处的文件就复制进自己的 ws。
2. Blender：`~/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender`（4.5.17）。一切改动写成可重跑的 Python 脚本放 `r10/ws/<WS>/src/`，由脚本从输入 blend 生成输出 blend；不要只在 GUI 里手改。
3. 预览一律本机 EEVEE 960×540、≤16 spp；先渲 3–6 帧样张自检，再渲整段。不渲 4K，不排长任务。
4. 原片 `~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4` 只用于本机对照取帧，**不得把原片帧放进渲染画面**。帧号一律用 4K 帧号（30 fps，f = round(PTS×30)）。
5. 不用 Codex，不付费，不注册，不上传原片或角色模型到外部服务。
6. 交付时回复：输出文件路径、生成命令、自检数字（见各 WS 验收），以及仍不符合原片之处。没做到的不写“完成”。Lor 会独立复测，复测不过会退回。
7. 动作要比原片更符合物理（重心、接触、惯性、受力反应），但**每个动作节拍、方向、切点都必须能在原片里找到对应**；不许为省事改动作或删镜头。

## 已定事实
- 0–11 s 时序与机位：`r10/blend/*_r10v3.blend`（由 `r10/src/r10_patch.py` 生成），复测脚本 `r10/src/verify_timing.py`。切点 f106/f154/f229/f332。
- 旧程序灭霸（`titan*`）报废，新灭霸资产待用户从 Sketchfab 下载 CC-BY “Thanos: The Endgame”+“Thanos Infinity Sword”到 `~/Downloads`；到位前任何 WS 都只把旧灭霸当占位替身，不在其上投入表演细节。
- 三位挽昼 PMX 资产保留：`~/Desktop/workdir/video-replica-BV1cQCMzXET6/assets/sunbringer/{eldreda,lindverne,dracaene}/`（rig.blend、武器）。

## 工作流
| WS | 负责 | 内容 | 输入 | 验收（Lor 复测） |
|---|---|---|---|---|
| LOOK | GPT·LGT | A2/A3 环境与角色观感：暖色逆光天空与云、体积尘雾、近中远废墟层次、地面熔岩裂缝与小火、PMX 角色二次元着色（脸无脏灰）、暖金轮廓光 | `r10/blend/A2_r10v3.blend`、`A3_r10v3.blend` | ① 时序与相机动画逐帧不变（verify_timing 结果与 R10v3 相同）；② 与原片 f120/f200 并排：主光方向（逆光）、天空亮区位置、前中后景明暗层次一致；③ 角色脸部无灰脏阴影 |
| SHIELD | GPT·CAM | 33.0–46.133 s（f990–f1383）花盾段的分镜与机位 blocking：按 `LOR-TIMING.md` §3 的 B0–B14 切点、机位、运动速度建镜头，小挽昼（德蕾琪娜 PMX＋四叶草盾）真实骨骼姿态，灭霸用占位 | `LOR-TIMING.md` §3、德蕾琪娜 rig | ① 切点帧与 §3 表逐帧一致；② 每镜全局位移中位与 §3 表同量级（±50%）；③ 盾、刀、身体零穿模，格挡时刀与盾有真实接触点 |
| CLASH | GPT·RIG | 16.233–24.333 s（f487–f729）艾尔妲冲刺与第一次兵刃接触的 blocking：Lor 实测切点 f563（scene 0.19，弱切）、f588（0.48）、f730（0.41）；f487 处没有 scene>0.08 的切点，起点需你逐帧确认；**更正（Lor 2026-12-09 13:55 逐帧复核）**：f666–f667 负片、f668–f670 去色、f671 白闪、f672–f679 蓝色风格化特效插入、f680 白闪、f681 回主镜；**f702 硬切到灭霸被蓝电击中的近景（至 f706），f707 硬切到灭霸被震退的中景（至 f729）**，这两刀是真切点，艾尔妲长枪朝向正确、Child-Of 握持，冲刺重心、接触 hit-stop、震退 | AGY-RESULT §三、艾尔妲 rig | ① 切点 ±0 帧；② 接触帧枪尖与剑的三维距离 <5 cm；③ 无脚滑、无反持武器 |
| TITAN | GPT·TITAN | 资产到位后：导入新灭霸，去头盔成裸头、Rigify 绑定、权重、下颌/眨眼/口型形态键、双刃剑 Child-Of 手握，出 T 姿与 3 个测试姿势的转台 | `~/Downloads` 的下载包 | ① 原片 f60、f248 姿势复现无破面；② 张嘴/眨眼可动；③ 剑随手 |

## Blender 崩溃规则（2026-12-09 15:12）
- 今天本机 7 次 Blender 崩溃里，2 次是脚本一边遍历 `collection.all_objects` 一边增删、链接对象，导致段错误（`Collection_all_objects_next`）。增删对象前一律先 `list(...)` 拷一份再遍历。
- 只用 `-b` 后台模式，不开 GUI。用完不要留 Blender 进程。
- 退出时偶发 OpenImageIO 线程池段错误，属于已知的退出期崩溃，渲染结果完整就不算失败，但要在 REPORT 里注明。
