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

## 分段工程（8 段 + 资产库）

分段工程由 `code/r10/cloud/pack.sh` 打包：贴图已 pack，库路径改成相对路径（`//../../ws/TITAN/...`、`//../../ws/SEG6/...`），
zstd 压缩。要直接打开，请保持目录结构：`r10/ws/TITAN/round2/TITAN_rigged.blend`、`r10/ws/SEG6/round2/assets/father.blend`。

| 文件 | 内容 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [SEG1.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG1.blend) | 11.03 – 16.17 s 落地 | 64,608,381 | `3d506cf9dbc6b8c876dd829ebce1f0a7065c5eaab23822d730fb899d4513c5ed` |
| [CLASH.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/CLASH.blend) | 16.23 – 24.33 s 冲刺与第一次接触（round6） | 46,057,901 | `0fed0a04d894644a46fbbc30dddfee46749d031d27ff9a9ef7fdfd12b4e86fa5` |
| [SEG2.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG2.blend) | 24.33 – 33.0 s 落脚与碎石 | 45,165,760 | `facc00fd1eaec48c6805867e7bcbc9f6ae5115118722774046a876d136637477` |
| [SHIELD.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SHIELD.blend) | 33.0 – 46.13 s 四叶草盾格挡 | 21,243,811 | `959543d0fa0be13463cc249c301b55555e9919accbb5fa061d9d9af9b556c7be` |
| [SEG3.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG3.blend) | 46.13 – 62.77 s 冲击与尘浪 | 72,122,151 | `e383155efc27903ec42ec463aa234af60f9e6b88f361581e4249ad2acbeacea0` |
| [SEG4.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG4.blend) | 62.77 – 83.07 s 角力前段 | 70,523,332 | `96dcd373ef1bc60103ef00513e5040ccc8dcbb9bf05286982620bbfd296e11dc` |
| [SEG5.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG5.blend) | 83.07 – 99.33 s 轮缘压进胸甲 | 63,818,545 | `3082b103a5036d8e23e3322714133d66a0f50fb5a094c22a5f6351b298037d02` |
| [SEG6.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/SEG6.blend) | 99.33 – 112.7 s 收势与倒地 | 142,159,150 | `3e56726713ee3e33a94c73d157f418c2799837eb6c44be6f2ede2ace8550ddd7` |
| [TITAN_rigged.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/TITAN_rigged.blend) | 灭霸绑定资产库（被各段引用） | 47,314,974 | `241bdf6a28c318831b7f173b1bb41c0be40a964b99dfefa7564d05bd03d71a28` |
| [father.blend](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/father.blend) | 父级角色资产库（被各段引用） | 47,324,224 | `eebafc685bab47f398e1e6440d728e9892d73e42dbbb5b64178d705a70fd461e` |

## 音频

| 文件 | 说明 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [R10-mix-tail.wav](https://github.com/guoshaoyang-pku/wanzhou-thanos-remake/releases/download/v1.0/R10-mix-tail.wav) | 全片混音，含对齐到接触帧的打击音效 | 22,029,214 | `3dd1d94e4134b60db1ef81bc055f10a3d3be8dcbb7d19351d9916ebfb5b20804` |

## 仓库内

| 文件 | 说明 | 字节 | SHA-256 |
| --- | --- | --- | --- |
| [media/hero-1080p.mp4](media/hero-1080p.mp4) | 网页播放版，1920×1080 / 60p / H.264 | 45 MiB | `b38fc2e01fdd3e2afc6dc7ace22382d2ae2aa5ecea6f4c20c2cc4c1da3968925` |

未上传：参考用的 4K 原片、渲染中间帧、体积缓存、多机工作区（共约 100 GB），只保留脚本与校验记录。
