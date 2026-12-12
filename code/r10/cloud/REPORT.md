# R10 云渲染管线报告（2026-12-09，时间为 UTC+8）

## 结论
- 8 段全部在远端 5090 集群以 1080p / EEVEE 64spp / shadow_ray_count 4 渲完（设置与 `src/render_seq.py` 相同），取回本机并编码：`SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6 .mp4`（30fps，CRF 15，帧数 155/243/260/394/499/609/488/402）。
- CLASH 用的是 **round6**（`ws/CLASH/round6/clash_R6_env.blend`）。
- 全片：`R10-full-1080p.mp4` = OPEN v6 + 8 段 + `audio/R10-mix-v1.wav`，共 3382 帧，112.7 s。
- 63 个渲染块，0 个最终失败（1 块因 dv27 ssh 被重置、rsync 没取全而自动重试）。
- **远端与本机并非逐像素一致**：凡是“体积雾 + 灯光阴影”的画面，NVIDIA（Linux）都比 Apple Metal（本机）亮。不是缺贴图或链接丢失（见下文）。

## 一条命令重跑
```
~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/cloud/run_cloud.sh <RUN名> [SEG ...]
```
- 例：`run_cloud.sh r11` 从头重渲全部 8 段并拼全片；`run_cloud.sh r11 CLASH` 只重渲 CLASH（随后执行 `./assemble.sh`）。
- RUN 名沿用旧的就续跑：本机 `out/<RUN>/` 里已有的完整 PNG 会跳过。
- 改了源 blend 后，`pack.sh` 会按 mtime 自动重新打包。要换输入 blend，编辑 `segs.txt`。
- `hosts.txt` 每行格式：`主机 远端根目录 fast|slow`。slow 机器（H200 的 EEVEE 约慢 4 倍）只在待派块 ≥ `--slow-min`（默认 3）时才接新块，避免最后拖尾。
- 新机器先跑 `./setup_remote.sh <host>`（从 tuna 下载 Blender 4.5.17 并核对 sha256，再 apt 安装 X/GL 运行库）；dv23–27 已装好。

## 管线
| 步骤 | 文件 | 做什么 |
|---|---|---|
| 打包 | `pack.sh` → `src/pack_blend.py` | 本机 Blender -b：`pack_all`；库路径改成相对路径（`//../../ws/TITAN/round2/TITAN_rigged.blend`、`//../../ws/SEG6/round2/assets/father.blend`）；zstd 压缩存到 `pack/<SEG>.blend`；输出 `.deps`（依赖库）和 `.range`（帧范围）。两个库文件里的 28 张图本来就是 packed，场景里没有模拟、缓存或外部体积文件（见 `src/sim_check.py`）。 |
| 同步 | `sync.sh` | 把 `~/Desktop/workdir/...` 按同样相对位置用 `rsync -a --files-from` 镜像到各机 `/data/r10render/proj/...`（不加 --delete，只传打包后的 blend、依赖库和脚本），然后在每台机器上用远端 Blender 跑 `src/check_blend.py`：库可读、无 missing ID、无缺图、无磁盘缓存。6 台 × 9 个 blend 全部 `CHECK_OK`。 |
| 分发 | `dispatch.py` | 每段按 60 帧一块切分，动态派给空闲卡。每台机器每轮连采 3 次 nvidia-smi（间隔 1 s），只有利用率 < 10% 且显存 < 4096 MiB、且不在跑我方任务的卡才会被选中；每卡一个进程，`CUDA_VISIBLE_DEVICES=g nice -n 19 blender -b --disable-autoexec -t 8 ... src/render_chunk.py`。用 setsid 后台运行，以 exit 文件判定结束；结束后 rsync 取回，并校验每帧 PNG 完整（结尾有 IEND）；缺帧就重试（最多 3 次）。全部完成后编码 mp4。日志：`out/<RUN>/dispatch.log`、`jobs.jsonl`。 |
| 取回 | `fetch.sh [RUN] [SEG..]` | 手动从各机拉 PNG 并重新编码（dispatch 已自动执行）。 |
| 拼接 | `assemble.sh` | 和 `merge/full_1080/render_all.sh` 末尾的拼接方式相同（concat，CRF 16，加 aac 256k）。 |

已验证：EGL 会遵守 `CUDA_VISIBLE_DEVICES`（设 `=7` 后进程确实落在 GPU 7）。单帧 1080p 64spp 在空闲卡上约 1.0–1.7 s，每个进程启动加着色器编译约 27 s。

## 用到的卡（全程只用当时空闲的卡）
| 机器 | 用过的 GPU |
|---|---|
| 5090dv22 | 0–7 |
| 5090dv23 | 7 |
| 5090dv24 | 0–7 |
| 5090dv25 | 0, 1 |
| 5090dv26 | 0–7 |
| 5090dv27 | 0–7 |
| 5090dv21 | 跳过（ssh 拒绝） |
| ophis-gpu (8×H200) | 本次没用上。已接入 hosts.txt（根目录 `/data1/guoshaoyang/r10render`，TMPDIR 指向该目录下 tmp，标记为 slow），已同步，9 个 blend 远端检查全部 `CHECK_OK`；但接入时（约 00:00）6、7 号卡已被他人占用（14–23 GB，利用率 ~100%），按规则没有派任务，所以 H200 的实际出图没有验证。上传到 ophis 约 1 MB/s（636 MB 用了约 17 分钟）。 |

开始时只有 dv23:7、dv26:0 两张卡空闲。训练队列在 22:50 后陆续释放卡，dispatcher 随即自动扩展。各卡都是在空闲时才启动任务。没有杀进程，也没改系统配置。apt 只装了 Blender 运行库；另外在 dv23 上为测试 Vulkan 装了 `libvulkan1`。

## 耗时
- 第 1 轮（CLASH R6、SEG3–6，加上 20 帧抽检）：22:47 → 23:09，2261 帧共 **约 21 分钟**（前 3 分钟只有 2–3 张卡）。
- 第 2 轮（SEG1、SEG2、SHIELD 补渲，794 帧）：**230 s**，最多 19 张卡同时跑。
- 各段的 GPU 秒/帧（含启动）：CLASH 3.4，SEG3 5.6，SEG4 3.5，SEG5 1.9，SEG6 2.0，SEG1 4.9，SEG2 3.6，SHIELD 3.5。和训练任务同卡、或宿主 CPU 繁忙时会慢到 4–7 s/帧。
- 对照：本机 M 系列渲 SEG3 499 帧用了约 22 分钟。
- 上传：约 600 MB × 6 台并行，约 1.5 分钟（含远端检查）。

## 与本机抽检（`src/compare.py`；0–255 RGB；luma diff = 远端 − 本机）
| 段 | 比较帧数 | mean abs | mean PSNR | min PSNR | luma diff | 最差帧 |
|---|---|---|---|---|---|---|
| SEG1 | 155（全段） | 0.92 | 42.4 | 28.9 | +0.61 | 486 |
| CLASH(R5) | 5 | 0.63 | 46.6 | 34.4 | +0.55 | 610 |
| SEG2 | 260（全段） | 3.67 | 33.7 | 25.1 | **+3.61** | 773 |
| SHIELD | 394（全段） | 0.33 | 48.8 | 32.6 | +0.19 | 1151 |
| SEG3 | 499（全段） | 0.24 | 57.5 | 31.7 | +0.17 | 1853（雾镜头 1849–1867 为 +3–4） |
| SEG4 | 609（全段） | 0.78 | 44.0 | 28.0 | +0.54 | 2275（单帧插入镜头，−10） |
| SEG5/SEG6 | 本机还没渲出 | | | | | |

**差异来源**（实验证据，SEG2 f940，用 `src/variant.py`、`src/diffimg.py`，差异图在 `compare/`）：
- 本机用“跳帧单渲”和“顺序动画渲”结果逐像素相同，打包后的 blend 与原 blend 结果也相同，所以分块、跳帧、打包都不是原因。
- 远端结果可复现（两次渲染 diff = 0）；`--gpu-backend vulkan` 与 OpenGL 只差 0.19，和后端无关。
- 隐藏体积物体后，本机与远端只差 0.055；关闭全部阴影后只差 0.20。关闭 volumetric self-shadow、关闭 fast GI、加大 shadow pool 都不能消除差异。
- 结论：差异出在 EEVEE Next 体积光对灯光阴影图的采样上，Metal 和 NVIDIA 实现不同。在 Mac 上体积被遮挡得更多、更暗，NVIDIA 上雾和 god-ray 更亮。
- 贴图、角色、几何、动画、构图均一致；差异图里只有雾、体积光和少量高光边缘。

## 风险与待定
- 如果要以本机（Metal）的观感为准，远端的雾镜头偏亮（SEG2 最明显，均值 +3.6/255，单帧最高约 +6.4）。目前没有找到让两边一致的渲染设置。可选方案：①接受 NVIDIA 观感（全片 8 段都在远端渲，风格内部统一）；②在 SEG2 等雾段把体积密度或灯光 volume factor 调低约 8% 再云渲；③有雾的段落继续在本机渲。
- SEG5/SEG6 还没有和本机对比（本机 full_1080 还在渲 SEG4）。本机渲完后可跑：`python3 src/compare.py full1080 SEG5:../merge/full_1080/SEG5 SEG6:../merge/full_1080/SEG6`。
- 远端占用：各机 `/data/r10render` 约 2–4.4 GB（Blender、proj、out）。远端没有遗留进程。
