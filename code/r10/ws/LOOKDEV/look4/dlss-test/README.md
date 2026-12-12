# Blender EEVEE 离线 DLSS SR 实验

此目录保存测试程序。农场上的输入、逐帧浮点输出和 NGX 日志位于 `/data/r10render/look4/dlss-experiment`，本地审片放在 `r10/review/qa/dlss`。

## 输入与时序

`render_passes.py` 在 EEVEE 导出合成前的线性 HDR RGBA、透视深度和连续帧的形变运动。文件均按行从左上角起，以小端 float32 存储。每帧目录包含 `color.f32`、`depth.f32`、`motion.f32`、`info.json`。运动从当前像素指向上一帧，单位为当前输入分辨率的像素。深度近面为 0、远面为 1。`frames.tsv` 各列依次为帧号、相机采样横向及纵向偏移（像素）、历史重置标志。以实际摄影机投影测量采样偏移，切镜后的第一帧重置历史。

## 重建与合成

`ngx_sr.cpp` 在指定 PCI 设备上创建 Vulkan 1.2 实例、队列和离屏图像，查询 NGX SuperSampling 功能、建立持久 feature，并按帧上传颜色、深度和运动。每次求值都提交到 GPU，等队列完成后从输出图像读回 RGBA32F。直接测试使用 720p → 2160p Ultra Performance。串联测试用 720p → 1440p Performance，然后以新建的 Quality feature 从 1440p 到 2160p。两次运行拥有各自的时序历史。

`prepare_cascade.py` 将第一级输出的居中网格按新的亚像素相位作双线性取样，传给第二级；以最近邻取出对应的原始深度和运动，按分辨率比率缩放运动。该设计反映把已重建画面作为第二次输入的代价。额外的 Quality 对照直接从实际重新渲染的 1440p 几何输入重建至 4K。

`finish_graph.py` 在内存中用三路输入分别替换对应镜头的 Render Layers Image，保留原场景的合成节点、按帧动画、AgX 视图设置和 4K 像素模糊半径，输出等规格 PNG。`review.py` 在视频压缩前计算数据、生成标出 1:1 裁切位置的短片。末端 8 位数字只用于观片与画质比较，NGX 本身使用线性 HDR 浮点缓冲区。

原生尺寸模式显式使用 SDK 的 `NVSDK_NGX_PerfQuality_Value_DLAA` 枚举，输入、输出都为 3840×2160。该组使用真正以 4K 导出的亚像素抖动颜色、深度和运动。在审片报告中所有片段均标记为 30 Hz，逐帧检查处理时序。

## SDK 与农场执行

使用 NVIDIA 公开 DLSS SDK，固定提交 `9981c6350dc58c0ce21f024fd65e31e851c31689`。Linux x86_64 发布库版本是 `310.9.16`，SHA-256 是 `30982c937afed85c96b8d313323de9a650a2eec6de1bb0f714b21750f4ce98f6`。SDK 原始文件与许可证保存在农场实验目录 `sdk/`。[NVIDIA DLSS SDK](https://github.com/NVIDIA/DLSS/tree/9981c6350dc58c0ce21f024fd65e31e851c31689)

同目录下的构建命令为

```sh
g++ -std=c++17 -O2 -Isdk/include -Isdk/Vulkan-Headers-1.3.239/include \
  code/ngx_sr.cpp sdk/lib/libnvsdk_ngx.a -Lsdk/lib -l:libvulkan.so.1 \
  -ldl -lpthread -o bin/ngx_sr
```

在获准使用的物理卡上设置 `NGX_GPU`。`run_pass.sh` 使用与渲染队列相同的独占锁，检查利用率与占用，按 PCI 地址选定 Vulkan 卡。SDK 特征版本、每次求值、读取的实际帧和输出哈希由 `receipts.py` 采集。
