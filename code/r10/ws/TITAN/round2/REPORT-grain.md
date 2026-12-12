# R10 TITAN — 金甲沙粒诊断和修复

## 结论
已实际修改并重开验证用户指定的三个 .blend。根因是 EEVEE Next 软阴影的随机采样不足（12/16 spp，1 shadow ray），并非金甲 Bump / anisotropic / specular_f0 或贴图丢失。修复保留真实阴影和金甲原材质，改场景设置为 96 spp / 4 shadow rays / 原 6 steps。三份文件的角色和剑材质节点、贴图引用、模型对象、当前帧骨骼、相机与灯光指纹保存前后相同。源 rig 仅另加两个声明渲染质量要求的元数据属性。

**Link 限制：** scene.eevee 是宿主场景数据，不随角色对象/Collection Link 自动传递。共享 rig 的自身场景已修，但花盾/冲刺等宿主必须同样设置 96 spp / 4 rays；不能诚实承诺只替换链接文件即可去除其颗粒。没有改其他团队的文件。r10/src/render_seq.py 会用命令行 spp 参数覆盖保存值，后续调用请传 96 而非 12。

## 受控诊断（冻结 A1 4K f60 = scene frame61）
原甲片使用 Material.001_baseColor、metallicRoughness、specularf0 2048×2048 原图，三张均 packed。A1/A4 brushed bronze 的 F0 已断开；rig 仍有链接。关闭 Normal/Bump 与 anisotropy、关闭 F0、固定 MR、固定 base color、隐藏连续底层、去除 Solidify、关闭 corrective、增加 shadow pool、对象 terminator offset 等均有实渲。最强因果对照是禁用单盏光的阴影：冷色天光只消画面左肩的颗粒，背光只消画面右肩的颗粒；全阴影关闭则两边消失。增采样减颗粒且平均亮度基本不变。关闭全部角色 cast shadow 虽能去颗粒但严重改变光照，拒绝采用。

ROI 为 RGB8 亮度代理 Y′=.2126R+.7152G+.0722B；四邻均值高通残差标准差（单位 0–255，包含真实纹理/边缘，不等于纯噪声）。ROI 边界 xyxy: {'left': [315, 127, 350, 208], 'right': [548, 136, 581, 200], 'chest': [406, 315, 474, 352], 'cuff': [702, 347, 728, 385]}。

| 消融 | 左肩高通std | 右肩高通std | 左肩均值 | 右肩均值 |
|---|---:|---:|---:|---:|
| base | 6.906 | 7.136 | 104.21 | 161.61 |
| normal_off | 6.909 | 7.147 | 104.21 | 161.64 |
| spec_off | 6.869 | 7.140 | 103.94 | 161.34 |
| MR_fixed | 5.172 | 5.882 | 110.26 | 161.15 |
| color_constant | 5.649 | 7.655 | 76.72 | 134.10 |
| all_fixed | 4.291 | 6.315 | 82.56 | 134.20 |
| emission | 1.766 | 1.906 | 149.58 | 149.98 |
| body_hidden | 6.942 | 7.205 | 114.87 | 164.75 |
| solidify_off | 6.564 | 6.295 | 105.27 | 164.88 |
| no_corrective | 6.912 | 7.138 | 104.25 | 161.60 |
| light_cool | 1.600 | 7.136 | 152.20 | 161.62 |
| light_sun | 6.906 | 1.736 | 104.21 | 207.28 |
| no_shadow | 1.594 | 1.598 | 153.19 | 210.59 |
| asset_shadow_off | 1.586 | 1.671 | 152.77 | 209.15 |
| asset_shell_shadow_off | 6.794 | 6.843 | 105.25 | 163.43 |
| asset_all_offset | 6.891 | 7.182 | 104.29 | 161.57 |
| rays4 | 3.420 | 3.659 | 104.53 | 162.04 |
| spp64 | 3.090 | 3.129 | 104.61 | 162.29 |
| spp128 | 2.294 | 2.448 | 104.55 | 162.24 |
| spp32_rays4 | 2.432 | 2.733 | 104.56 | 162.24 |
| spp64_rays4 | 2.013 | 2.162 | 104.60 | 162.28 |
| spp96_rays4 | 1.851 | 1.952 | 104.55 | 162.26 |
| spp128_rays4 | 1.794 | 1.942 | 104.56 | 162.24 |

## 保存后独立实渲复验
| A1 f60 ROI | before std | after std | 降幅 | mean before→after |
|---|---:|---:|---:|---:|
| left | 6.906 | 1.851 | 73.2% | 104.21→104.55 |
| right | 7.136 | 1.952 | 72.7% | 161.61→162.26 |
| chest | 2.366 | 2.028 | 14.3% | 75.79→75.81 |
| cuff | 4.722 | 1.445 | 69.4% | 115.82→115.94 |

A1 scene60/61/62（4K f59/60/61）相邻实帧；另实渲 A1 f0、A4 f248/f278/f331、rig f1。共 16 张前后 PNG。未重跑整段序列或其他镜头，未做全片时序闪烁跟踪；本报告为固定机位与相邻帧的颗粒证据。实际图像 residual 不是零；原甲面纹理、接缝等仍保留。

| A1 4K frame | 左肩 before→after std | 右肩 before→after std |
|---|---:|---:|
| 59 | 6.97→1.86 | 7.29→1.96 |
| 60 | 6.91→1.85 | 7.14→1.95 |
| 61 | 6.92→1.85 | 7.11→1.95 |

本机 warm A1 f60 实测 render+save 0.137s→0.717s；非全流程 benchmark。96/4 较 128/4 已接近收敛。保持 6 shadow steps，因为增加 steps 在消融中改变了局部阴影均值。

## 文件与回滚
- 备份：round2/grain/backup/{rig,A1,A4}.blend；哈希核验通过。恢复对应备份即可完全回滚。
- 实渲对照：round2/grain/renders/A1_f60_armor_AB.png（左旧右新）、A1_061_AB.png、A4_020_AB.png、A4_050_AB.png、rig_001_AB.png。
- 完整消融/数值：grain/qa/{probe.log,ablate.log,shadow_test.log,shadow_test2.log,asset_vs_scene.log,metrics.json,applied.json,final_metrics.json,final_renders.json}。
- 宿主场景设置脚本：grain/src/apply_quality.py；可在 Blender 中 import apply_quality 后执行 apply_quality(bpy.context.scene)，或 Blender -b HOST.blend --python grain/src/apply_quality.py（脚本不保存，后续渲染保持 >=96 spp）。场景级修复不需要改材质、灯或角色几何。
- 不重做剑材质，不动别线，不发布/上传。

## SHA256
- rig target: /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/TITAN/round2/TITAN_rigged.blend
  - before/backup: aa43cc1fdd8e3b71596cb471fc15339fdef8c0ae14419043083106c866c7cd94
  - after: a219a4453dcb60f9c7c5b06dfe5cf5b32a087796bd45baa4980783370af99ba6
- A1 target: /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/TITAN/integrate/v2/A1_titan.blend
  - before/backup: 1abad10253b606ed54d5cf5396dec4847d9af8971d850ede656dfd28f0aca716
  - after: 5c58649866dd523d651103ab6640b0dc4f435f17a15038e339b510142e044777
- A4 target: /Users/guoshaoyang/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/TITAN/integrate/v2/A4_titan.blend
  - before/backup: 6ffe04f45ae4a110a6b6bf41f99e7c07b986a15b1a955d24ea0cca7bde884ab6
  - after: 985be47b3d586462505d96dd83217a84dea7f00a7877f7c222ffdd941fadc1fc
- qa/metrics.json: 91294bc07e8c6212d46c0201c36cf0fb4f6bab2692e5c6e471ba9725c47cda53
- qa/applied.json: 88c4f2b33a144909d1cc5ed0bfa649a0577aae0d2eed2f79836270e54485a239
- qa/final_metrics.json: 440d4faf3901fc83b58abecfd856ba456a435cbcfedd6c221ddc66dcdbdd078c
- renders/A1_f60_armor_AB.png: 53e0e2b3b9a70e26760b2fe38b46d35f20b6fc49ba2be34aa3d6418153aae32f
- src/apply_quality.py: 9b91397649b7effd06ef6d72e6851707f38289df136962941373715450e28979
