# R10 LOOK — A2/A3 原生渲染候选（严格时序复测未通过）

2026-12-09；独立工作区 `r10/ws/LOOK/`。已读 LOR-PLAN、README、LOR-TIMING、AGY-RESULT；所有新增、派生、日志、取帧和对照均在 LOOK 内。原输入和母版不改；无 Codex、付费、注册、对外发布或使用原片作为渲染素材。参考图仅作本机审片。

## 交付与状态

- A2：`A2_look.blend`（look_v2），`render/A2/f_0001.png..f_0048.png`，4K f106–153。
- A3：`A3_look_v3.blend`（look_v2 + refine_A3），`render/A3v3/f_0001.png..f_0075.png`，4K f154–228。
- 0–11s 成片候选：`LOOK-v3-0-11s.mp4`，960×540、30fps、332 帧，11.066667 s。A1/A4 从 R10v3 原编码硬切处无损复制；解码 framemd5 逐帧相同 106/106、103/103。
- 对照：`compare_f120.jpg`、`compare_f200.jpg`（原片/旧版/新候选）；`samples/`、`v3samples/` 样帧；完整指标 `logs/roi.json`、`logs/timing-baseline.json`、`logs/timing-v3.json`、`logs/decoded-preservation.json`、`logs/ffprobe-v3.json`。旧 v1/v2 试验保留独立。
- **验收状态：实渲、切点、动作关键帧与相机冻结均已核；verify_timing 严格同值未过，不建议直接合入或替换 R10v3。**

## 生成命令（从现有 r10/blend 输入复跑，所有写入均为 LOOK）

```bash
cd /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake
W="$PWD/r10/ws/LOOK"
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export PATH="$HOME/miniconda3/bin:/opt/homebrew/bin:$PATH"
mkdir -p "$W"/{samples,v3samples,logs,v2,segments,render/A2,render/A3,render/A3v3,refs}
for a in A2 A3; do
  "$B" -b "r10/blend/${a}_r10v3.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$W/src/look_v2.py" -- "$a" "$W" > "$W/logs/$a-build-v2.log" 2>&1
done
cp "$W/A3_look.blend" "$W/v2/A3_look.blend"
"$B" -b "$W/v2/A3_look.blend" --disable-autoexec -t 4 --python-exit-code 1 --python "$W/src/refine_A3.py" -- "$W" > "$W/logs/A3-refine.log" 2>&1
# 本轮实际先渲 v2 六张样帧、v3 A3 三张，目检再完整实渲。
bash "$W/src/render_and_verify.sh"
"$B" -b "$W/A3_look_v3.blend" --disable-autoexec -t 4 --python-exit-code 1 --python r10/src/render_seq.py -- "$W/render/A3v3" 960 540 12 > "$W/logs/A3-render-v3.log" 2>&1
for kind in old new; do
  if [ "$kind" = old ]; then p=r10/renders/v3/R10v3-0-11s-video.mp4; else p="$W/LOOK-0-11s.mp4"; fi
  ffmpeg -v error -y -i "$p" -map 0:v -c copy -f segment -segment_frames 106,154,229 -reset_timestamps 1 "$W/segments/${kind}_%d.mp4"
done
ffmpeg -v error -y -framerate 30 -i "$W/render/A3v3/f_%04d.png" -c:v libx264 -crf 16 -pix_fmt yuv420p "$W/segments/v3_A3.mp4"
printf "file '%s'\n" "$W/segments/old_0.mp4" "$W/segments/new_1.mp4" "$W/segments/v3_A3.mp4" "$W/segments/old_3.mp4" > "$W/segments/join-v3.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/segments/join-v3.txt" -map 0:v -c copy "$W/LOOK-v3-0-11s.mp4"
python3 -B r10/src/verify_timing.py r10/renders/v3/R10v3-0-11s-video.mp4 baseline
python3 -B r10/src/verify_timing.py "$W/LOOK-v3-0-11s.mp4" LOOK-v3
for f in 120 200; do
  ffmpeg -v error -y -i "$HOME/Downloads/video-replica-BV1cQCMzXET6-4K.mp4" -vf "select='eq(round(t*30),$f)',scale=960:540" -frames:v 1 "$W/refs/f$f.png"
done
cp r10/renders/v3/A2/f_0015.png "$W/refs/old120.png"
cp r10/renders/v3/A3/f_0047.png "$W/refs/old200.png"
python3 -B "$W/src/measure_v3.py"
```

重跑前如需更新输入哈希先执行 `shasum -a 256 r10/blend/A2_r10v3.blend r10/blend/A3_r10v3.blend > "$W/logs/input-sha-before.txt"`。系统 Homebrew Python 无 numpy，使用原已安装 miniconda3 的 numpy 2.2.6 / PIL 12.2.0，无安装操作。

## 保护与时序自检

- `logs/input-sha-before.txt`、`logs/input-sha-final.txt` 逐字相同。
- 所有现有 action 的 layer/strip/slot FCurve 坐标、手柄、插值方式哈希相等；逐帧相机矩阵、焦距、shift、DOF 参数哈希相等（见 `logs/A2-freeze.json`、`logs/A3-freeze.json`、`logs/A3-v3-freeze.json`）。A2 camera=466d8495...，actions=c7143df8...；A3 camera=95b48a16...，actions=1081f0b4...。新环境尘雾/火焰仅用新材质 driver，无改写任何原 keyframe。未修改角色几何/rig；旧灭霸仅保留占位，灯光降低橙染。
- 实测原脚本：baseline 与最终候选（未改验收脚本）：

| 项 | R10v3 | LOOK 最终 | 判定 |
|---|---:|---:|---|
| 帧数 | 332 | 332 | 同 |
| f0–239 scene >.3 | 106/154/229 | 106/154/229 | 同 |
| other >.2 | [] | [] | 同 |
| E1 | true | true | 同 |
| A1 locked / MAD | 1.0 / .50 | 1.0 / .50 | 同 |
| A3 first / half / settle | 169/178/184 | 167/178/183 | **不同，first -2、settle -1；first 亦不满足源 170±2** |
| A3 f188 后位移 | 6 | 6 | 同 |
| A4 first10 / total / MAD | -14/-20/5.62 | -14/-20/5.62 | 同 |

原始全部重编码候选的 A4 total=-19；直接以旧 MP4 关键帧分段 stream-copy，复核 A1/A4 解码逐帧等同，消除此编码误差。A3 在 v2 与 v3 均为 167/178/183。其阈值为图像 MAD，并非骨骼进入画面的几何位置：旧版 f167/f168 的 MAD 3.291/3.833，v2 为 4.209/4.899，峰值 63.831→70.794；v3 去除左侧火光并抬中景后仍未恢复严格同值。保留验收失败事实，未用伪造像素或改关键帧去追指标。

## LOOK 具体变更与实帧结果

- A2：保留原低角机位。新建分层坡地/远山、废墟断墙与破碎石、空间噪声云与左上暖光区、地面稀疏低位熔岩裂缝、新体积尘雾、3D 小火与局部点灯；原火光 155→9 W，暖边光 2500 W，地面降反照率。不是全屏滤镜。
- A3：同样的空间云、远山与废墟，右上暖光；真实灯光方向与肤色着色分开；低地裂缝由世界坐标 z<.4 限制，删除抢眼的左侧新增火光，远坡采用温和暖灰材质提亮，保持原景深与 camera/pose。每镜 14 个皮肤相关材质保留 PMX base texture/alpha，并增加 diffuse→ShaderToRGB→柔和色阶；A3 脸部较高权重混合，未替换角色网格。
- 用相同 960×540 局部 ROI 统计显示 Y' 中位数（RGB 0–255；并非物理照度），依次原片/旧版/候选。脸/腿是按各自可见皮肤区域取样，其他为同画幅矩形，不是相同世界点，详见 roi.json。

| ROI | 原片 | 旧版 | 候选 |
|---|---:|---:|---:|
| f120 左上天光 | 245.91 | 215.20 | 241.40 |
| f120 天空中部 | 150.90 | 110.12 | 145.56 |
| f120 地面左 | 83.41 | 124.96 | 80.40 |
| f120 地面中央 | 59.92 | 102.06 | 64.84 |
| f120 中景间隙 | 117.35 | 71.68 | 67.98 |
| f120 腿部皮肤 | 125.23 | 86.62 | 110.79 |
| f200 右上天光 | 229.39 | 197.06 | 237.18 |
| f200 右中背景 | 138.10 | 97.56 | 83.12 |
| f200 右地 | 69.77 | 130.77 | 125.18 |
| f200 脸颊 | 226.08 | 132.13 | 182.16 |

f200 脸颊平均 R-B 44.51/14.25/39.61；Y' 标准差 .95/6.23/2.97，肤色灰脏显著缓解但仍暗于参考。f120 旧灭霸附近胸甲窗 R-B 15.77/59.25/39.30，橙色减弱仍偏橙，窗口不等于精确胸甲分割。A2 亮区方向恢复、地面不再泛白、山脊有错层；A3 右上光与面部暖调明显改善。

## 仍不像原片 / 交回 Lor

1. A2 中景间隙太暗（68 vs117），地面起伏/碎石粒度与源不同；天空亮区太平（左上 Y' std .77 vs 9.08），云隙缺精细银边。A2 旧灭霸仍无法呈现蹲伏拄剑和解剖肩甲；严格遵守占位规则不再改它。
2. A3 中景 83 vs138、右地 125 vs70，仍不具原片空气透视和复杂废墟；皮肤比参考暗 44 码值，发丝、暖金描边、脸部软阴影仍需独立再精修。新火和碎石仍为程序化风格而非真实资产。地面 fissure 已建材质但参考帧可见程度有限，不宣称完成熔岩表现。
3. 镜头/角色投影位置与源不一致（A3 左侧主角占画及脸部比例尤其明显）；这是冻结输入遗留，LOOK 不改。A3 严格 timing 失败，因此本轮只交候选与复测证据；不替主控决定放宽验收、不改其他工作流。

