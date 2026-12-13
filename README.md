# 挽昼大战灭霸 · Blender 复刻

> Wanzhou vs. Thanos — a 4K/60fps Blender recreation of a fan-fight cinematic.

一段用 Blender 4.5 + EEVEE 重做的同人打斗短片：挽昼与灭霸从对冲到角力，全长 **114.73 秒**，
输出 **3840×2160 / 60 fps / 6884 帧**。本仓库公开成片、渲染工程（.blend）与全部渲染代码，
**仅限非商业使用**（见 [LICENSE](LICENSE)）。

**[▶ 在线观看](https://guoshaoyang-pku.github.io/wanzhou-thanos-remake/)** ｜
[哔哩哔哩](https://www.bilibili.com/video/BV1geyNzhEdR) ｜
[4K 成片下载](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/tag/v1.0) ｜
[资产清单](ASSETS.md)

---

## 成片

| 版本 | 规格 | 大小 | 说明 |
| --- | --- | --- | --- |
| `R10-full-look11-DLSS-4K60-HEVC.mp4` | 3840×2160 / 60p / HEVC Main10 / 19 Mbps | 264 MiB | 交付版，全片一遍 DLAA 超采样 |
| `R10-full-look11-4K60-HEVC.mp4` | 3840×2160 / 60p / HEVC Main10 | 245 MiB | 原生渲染版（无 DLAA） |
| `hero-1080p.mp4` | 1920×1080 / 60p / H.264 | 45 MiB | 网页播放用，位于 [`media/`](media) |

成片音频 = 参考原片的音轨 + 按接触帧对齐的 CC0 打击音效（`code/r10/src/audio_mix.py`）。
两条 4K 母版、四个开场镜头工程、8 段分段工程（.blend）与混音音轨放在
[Release v1.0](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/tag/v1.0)，
文件大小与 SHA-256 见 [ASSETS.md](ASSETS.md)。

## 内容

| 区间 | 内容 |
| --- | --- |
| 0 – 11 s | 开场：灭霸近景、断刃、地貌与逆光天空 |
| 11 – 24 s | 挽昼落地与冲刺，第一次兵刃接触，迟滞与震退 |
| 24 – 50 s | 五处落脚、刹停带出碎石与薄尘；四叶草盾格挡 |
| 50 – 73 s | 蓝色冲击闪光、断裂、尘浪翻滚 |
| 73 – 93 s | 角力段：轮缘对握杆，13 次冲击，火星与金属碎屑 |
| 93 – 114.7 s | 跨步收势、倒地、尘土落定，末 2 秒纯白场 |

镜头与动作的逐帧说明写在
[`code/r10/ws/LOOKDEV/look11/README.md`](code/r10/ws/LOOKDEV/look11/README.md)，
时间校对与切点证据见 [`audit/LOR-TIMING.md`](audit/LOR-TIMING.md)。

## 工程与代码

```
media/                       网页用成片与剧照
index.html                   展示页（GitHub Pages）
audit/                       时间轴、切点、分工与验收记录
code/
  r10/src/                   镜头补丁、相机、调色、音频混音、渲染脚本
  r10/cloud/                 多机渲染：打包、同步、按空闲卡派块、取回、拼接
  r10/ws/LOOKDEV/look1..11/  11 轮观感迭代的求解、校验与合成脚本
  r10/ws/SEG*/               分段工作区（衣物、特效、环境、角色）
```

几个关键入口：

- `code/r10/src/r10_patch.py` — 用脚本从源工程生成 A1–A4 四个镜头工程，不改源文件；帧号与 4K 原片一一对应。
- `code/r10/src/verify_timing.py` — 逐帧复核切点与相机动画，结果与基线哈希一致。
- `code/r10/cloud/dispatch.py` — 60 帧一块动态派给空闲 GPU，取回后校验每帧 PNG 完整（IEND），缺帧自动重试。
- `code/r10/ws/LOOKDEV/look11/production/pipeline.py` — 正式合成：按 `pass.json` 里的依赖与哈希串起各镜头的通道。
- `code/r10/ws/LOOKDEV/look11/dlss/handoff.py` — 4K60 单层 DLAA：从成片估计光流与相对深度，按剪辑点重置历史。

## 复现说明

需要 Blender 4.5.17（EEVEE）与 Python 3。脚本按 `code/r10/` 的相对路径引用工程与素材：

```bash
# 把 Release v1.0 的 A1–A4_r10v3.blend 放进 code/r10/blend/ 后，可以先出 540p 预览
Blender -b code/r10/blend/A2_r10v3.blend --python code/r10/src/render_seq.py -- /tmp/prev 960 540 12
# 用脚本从源工程重新生成镜头工程（需要自己的源工程）
Blender -b <src.blend> --python code/r10/src/r10_patch.py -- A2 /tmp/A2_patch.blend
```

单机或少机渲染直接用 `render_seq.py`；多机管线见 `code/r10/cloud/REPORT.md`。
仓库不含参考用的 4K 原片（只在本机对照取帧，未上传），也不含渲染中间帧与缓存。

## 许可

代码、镜头工程与成片以 **CC BY-NC 4.0** 发布：可查看、学习、修改、转载，**不可商用**，须署名。
工程内含的第三方角色与场景资产（MMD/PMX 模型、Sketchfab 的灭霸模型、参考原片的音轨）版权归各自权利人，
不在本许可范围内，仅作非商业研究与存档用途。详见 [LICENSE](LICENSE)。

## 致谢

- 角色模型：挽昼系列 PMX 模型的原作者；灭霸模型来自 Sketchfab（CC-BY）。
- 音效：StarNinjas 的剑击音效与 CC0 SFX 包（opengameart.org）。
- 参考：原 4K 同人短片的构图、机位与动作节拍。
