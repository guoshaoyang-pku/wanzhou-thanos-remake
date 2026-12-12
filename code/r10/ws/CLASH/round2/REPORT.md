# CLASH / R10 第二轮 · 构图、表演与运动机位
状态：原生 8.1 s 候选已实际渲染，物理接触保持，构图验收部分通过，**未宣称全面过线**。本轮仅 CLASH/round2 写入；原片和角色资产仅本机读取，未作为渲染输入、未上传。第一轮文件未覆盖。

## 交付
- 最终候选：clash_round2_tuned.blend（非中间 final.blend），CLASH-R10-round2-960x540.mp4，render/f_0487.png–f_0729.png。
- 先做的源片每6帧计划：reference/source_plan_6f.tsv、reference/targets6.json；实际对照：reference/compare6.tsv、compare6.json。41 个定步长采样＋7 个切点/动作锚（共48）。左上原点，H 为裁切后主体高度/画高；u/v 为归一化中心；枪角为屏幕投影，源端边缘线候选不等同已确认枪轴；源机位高度/朝向为 Lor 语义与局部图像推定，不是可由单目确定的绝对米数。候选端从保存场景独立读回相机、骨架、枪尖/尾端、替身及配角投影。
- 每12帧上下对照：reference/compare12/page_01.jpg–page_06.jpg，index.tsv 指明列对应原片全局帧及本段PTS；上原片、下候选。第6页额外关键帧。原片证据不外传。
- witness/composition_summary.json、projected_readback6.json、independent_geometry.json、native_geometry.json、encode.json 是最终读回，pre_tune 留存局部再调前版本。

## 改动
A：前方偏左的低机位中近景，竖持枪、原生交替支撑向前行走约0.9m，头/躯干表演与发披风侧向风动，后半段连续环绕并拉开为艾尔妲及原生小挽昼背影；小挽昼 PMX 465 个物理辅助网格隐藏，只有原生角色可见。嘴形仅基础近似。
B：逆光仰角侧面近景，右手单持向上扫枪至肩后，左手约束释放至 f586、f587 重握；修复自由左腕残留平移。最后局部改 f563–577 的扫枪节奏与相机位置。
C：保留首轮全部世界接触动画、替身站位与剑约束，只改跟拍机位为低位后侧追冲，f588–601 微拉开距离，接触点仍 f607，靠近碰撞时两者充满画面。保留时序闪光，加原生3D速度线及蓝色点光。LOOK 做法复制到 src/LOOK-reference.py 供参照，程序天空、暖光、层叠山/残墙碎石、地面与体积尘雾为原生几何/材质。仍为简化美术候选。

## 构图实测
统一 gate：相对高度误差 ≤20%、水平中心误差 ≤0.1画宽。48/48 原生网格投影符合**拟定构图目标**（最大高度误差10.0%、横向0.0781），不能将此等同源片验收。
源/成片独立本机 Vision 实例遮罩只有18帧中等可信可比较；30帧低可信或被FX/多主体遮挡，未计通过。原始实例框15/18通过，失败 f559/562/571（前两者源/候选竖枪、发披风等纳入遮罩的范围不同）。统一以行列占据峰值10%裁去细杆的核心框16/18通过，失败 f563/571。f563 横向差0.1021；f571 高度误差21.86%、横向0.1760。不能以核心框替代严格原框 gate。相对再调前 raw14→15、core14→16。
C 后段替身显著偏小（f729 实际投影高约0.41，目标约0.75）；真实源片双刃剑斜角、精确人体轮廓/枪轴位置、源相机绝对高度未独立可靠标注，尤其蓝色FX阶段。保留首轮接触世界几何优先于任意缩放替身。A/B 台词嘴形、手指、披风真实惯性与光效/美术仍近似。

## 物理、时序
重开最终 tuned.blend 复验：243整数帧＋33个四分之一帧，枪剑三角面相交0；C 采样主角身体对替身身体/剑、武器对替身身体相交0。f607 刃尖对钢面距离1.500mm，f607–609刃尖漂移0；C 枪尖、双方根轨迹与首轮差0m。左右约束激活时握持误差最大0.000495mm，腕链L0.354/R1.585mm。A/B 单手阶段不要求空闲左手握持。325个支撑鞋底帧无穿地，左右最大相邻支撑滑移0.370/0.521mm，替身0。A/B 真刃对自身零相交，但杆身对自身（握点排除后）的BVH相交候选在101帧存在，非全身无穿插保证。
切点 f563/f588 不变，源全局 f487–729；243/243编码帧对应PNG、30 CFR、960x540、8.100s、无音频；EEVEE 12 spp。原生全段曾渲染，最后29个局部变更帧重渲并重新编码、验证。第一轮三个文件及官方 Eldreda rig/prop/axes SHA核对均OK。

## 本机重跑（在 CLASH/round2）
```sh
B="$HOME/Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/Blender.app/Contents/MacOS/Blender"
export TMPDIR="$PWD/cache" PYTHONDONTWRITEBYTECODE=1
# 已保存源帧及遮罩；先复跑计划（源/遮罩只本机）
"$B" -b --factory-startup --disable-autoexec -t 2 --python-exit-code 7 --python src/targets.py
"$B" -b ../clash_blocking.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/round2.py
"$B" -b clash_round2.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/refine.py
"$B" -b clash_round2_release.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/final_fix.py
"$B" -b clash_round2_final.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/tune_composition.py
"$B" -b clash_round2_tuned.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/render.py
ffmpeg -nostdin -v error -y -framerate 30 -start_number 487 -i render/f_%04d.png -frames:v 243 -an -c:v libx264 -threads 4 -preset fast -crf 17 -pix_fmt yuv420p -movflags +faststart CLASH-R10-round2-960x540.mp4
ffmpeg -nostdin -v error -y -i CLASH-R10-round2-960x540.mp4 -an -vf "select='not(mod(round(t*30),6))+eq(round(t*30),52)+eq(round(t*30),53)+eq(round(t*30),75)+eq(round(t*30),76)+eq(round(t*30),100)+eq(round(t*30),101)+eq(round(t*30),120)+eq(round(t*30),242)',scale=480:270:flags=area" -fps_mode passthrough -start_number 1 reference/candidate_frames/q_%03d.png
cache/mask reference/candidate_frames reference/candidate_masks > witness/candidate_masks.jsonl
"$B" -b clash_round2_tuned.blend --disable-autoexec -t 2 --python-exit-code 7 --python src/measure_projection.py
python3 -B src/compare_table.py
"$B" -b clash_round2_tuned.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/verify_geometry.py
"$B" -b clash_round2_tuned.blend --disable-autoexec -t 3 --python-exit-code 7 --python src/check_native.py
python3 -B src/verify_encode.py
(cd .. && shasum -a 256 -c round2/input_v1.sha && shasum -a 256 -c input.sha)
```
本机 Vision 掩码工具源代码 src/mask.m（Swift SDK 版本不匹配，改用 Objective-C 实现）；独立读回以 JSON 为准。
最终 MP4 SHA256 b9f96d07eaffe2f386e0a779c727198076e52f3e651012e87be2f9ea7a34a891
最终 blend SHA256 7f5c88156ac2cf94b97faceae2c69413cd4be189abc899706f289aea868845fa
