# R10 · Look 7

全片沿用 Look 6 的 60 fps 时间轴和原声。下表中的帧号从零开始，范围包含首尾。Blender 动画时间以原工程的 30 fps 为准，每隔半帧求值一次。每个镜头最后半帧保留出镜机位和动作，下一帧再切镜。

| 时间 | 60 fps 帧号 | 镜头 | 复查重点 |
|---|---|---|---|
| 00:28.40–00:31.83 | 1704–1909 | SEG2 读稿 | 字面朝向读稿人，摄影机见到背面透字。纸角随手腕抬起后回弹。紧接的横刀亮相保留原灯光。 |
| 00:46.92–00:47.77 | 2815–2865 | SEG3 退步 | 右脚支撑，左脚换重，右脚跟进。检查靴底接地及上肢位置。 |
| 01:36.27–01:37.30 | 5776–5837 | SEG5 反应 | 肩颈和脸颊参考同角色约 84 秒近景，保留眼睛的颜色。 |
| 01:39.33–01:41.00 | 5960–6059 | SEG6 扶头 | 手随头部转动，眨眼时轻蹭发束。取景给头顶留空，结尾沿用甩镜和白闪。 |

## 生产和复核

运行目录为本文件所在的 look7。正式生产由 production/pipeline.py 读取上版最终覆盖记录。各段依赖、场景哈希和渲染参数保存在 production/passes 下各自的 config/pass.json。对应的 assets 是生产时的快照。原场景和 Look 6 影片保留。

以下步骤在完成集群资源检查后复用已经批准的配方。resume 会跳过已验证的分块。重新创作新版本时请使用新输出名。交付目录里保留旧版，防止无意替换。

```sh
python3 production/pipeline.py audit
for pass in production/passes/SEG*; do
    python3 production/pipeline.py resume "${pass##*/}"
done
python3 production/pipeline.py assemble SEG2-1704-1909-51c50d8d44005b3e SEG3-2815-2865-1dfe1c2486c9a105 SEG5-5776-5837-7edeba2a927f9d7d SEG6-5960-6059-a12bae04895db59f
```

- footwork/validation.json 记录承重期脚底位移和握持手偏差。gesture/validate.py 在集群 Blender 打开冻结的 SEG6 场景后运行。gesture/validation.json 中的 outer_hair_x_overlap_mm 表示从侧面沿 X 方向进入最外层松散头发的距离，不能据此推断手指与头皮的距离。
- compare.py 从两条正式影片抽取相同时间和相同裁区的四组画面。comparison_reel.py 的 prepare 命令接收一个临时目录，写出旧版镜头和标签。在集群将 4K60 精选片的视频流无损封装为 look7.mp4 后，在同一目录运行 render。半速片逐帧播放两版画面，静音，原 60 帧用两秒呈现。
- check_delivery.py 校验正式影片、精选片和半速片，统计压缩包变化。编码组末尾有少量未改动作的画面需要重新编码。原始镜头修改数和重编码范围分开记录。汇总保存在 review/qa/look7/verified.json。
