# 资产清单 / Assets

大于 100 MiB 的文件不能进 git，统一放在
[Release v1.0](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/tag/v1.0)。

## 成片

| 文件 | 规格 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [R10-full-look11-DLSS-4K60-HEVC.mp4](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/R10-full-look11-DLSS-4K60-HEVC.mp4) | 3840×2160 / 60p / HEVC Main10 / 114.733 s | 276,393,599 | `2437d131c80b51f471361cf07ab29965db4645e9510f16b1f741c3480c6ec0ef` |
| [R10-full-look11-4K60-HEVC.mp4](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/R10-full-look11-4K60-HEVC.mp4) | 3840×2160 / 60p / HEVC Main10 / 原生 | 256,819,321 | `bc58369e9eea70cded8e60087336069b96b84eab4f12d0392fc34fada99a8650` |

## Blender 镜头工程

四个镜头工程（A1–A4）由 `code/r10/src/r10_patch.py` 从源工程生成，帧号与 4K 原片一一对应。
内含第三方角色模型，见 [LICENSE](LICENSE) 的第三方资产说明。

| 文件 | 覆盖区间 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [A1_r10v3.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/A1_r10v3.blend) | 0 – 3.53 s（f0–105） | 14,738,782 | `82afa38953ad44362dd32500484a98cc79819cc2da857868f182346c09ca617d` |
| [A2_r10v3.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/A2_r10v3.blend) | 3.53 – 5.13 s（f106–153） | 222,934,659 | `5511055a89236350321b7fa2e43dbe42c08a525700b34b819ccc0ec6b6b9ca2c` |
| [A3_r10v3.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/A3_r10v3.blend) | 5.13 – 7.63 s（f154–228） | 216,386,419 | `7fbe5f504af81c9a2f8a82545cd41ecb4916d0580a2bcd7a31f2d26b5de39cca` |
| [A4_r10v3.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/A4_r10v3.blend) | 7.63 – 11.03 s（f229–331） | 14,114,125 | `e338620380da165e457b99e4e623db4a9b17ab115c6fe84506a2bcf85bf8cf35` |

## 音频

| 文件 | 说明 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [R10-mix-tail.wav](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/R10-mix-tail.wav) | 全片混音，含对齐到接触帧的打击音效 | 22,029,214 | `3dd1d94e4134b60db1ef81bc055f10a3d3be8dcbb7d19351d9916ebfb5b20804` |

## 仓库内

| 文件 | 说明 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [media/hero-1080p.mp4](media/hero-1080p.mp4) | 网页播放版，1920×1080 / 60p / H.264 | 45 MiB | `b38fc2e01fdd3e2afc6dc7ace22382d2ae2aa5ecea6f4c20c2cc4c1da3968925` |

未上传：参考用的 4K 原片、渲染中间帧、体积缓存、多机工作区（共约 100 GB），只保留脚本与校验记录。
