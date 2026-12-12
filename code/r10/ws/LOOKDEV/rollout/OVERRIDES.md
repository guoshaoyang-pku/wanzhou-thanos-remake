# 分段灯光覆盖（overrides）说明

每段的覆盖文件是 `rollout/overrides/<SEG>.json`；没有这个文件，就按全局默认走。
修改后可以单帧预览；整段重建用 `src/build_all.sh <SEG>`。所有脚本都会重新生成 `<SEG>_look.blend`，不改相机、不改动画，也不改原始输入。

段名与输入文件的对应关系在 `src/inputs.txt`：A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6。

## 单帧远端预览（1080p，EEVEE 64 spp）
```bash
cd ~/Desktop/workdir/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout
bash src/preview.sh SEG3 1500,1535        # 段名 + 帧号列表（4K 帧号，即该段 blend 的帧号；OPEN 用本地帧号）
open preview/SEG3/                        # 输出：preview/<SEG>/f_NNNN.png
```
脚本依次做三件事：
1. **Mac 本机构建**：只构建包含这些帧的镜头（套用 overrides）。大约 1–5 分钟，SEG3/SEG6 这类大场景慢一些。
2. **打包上传**：只传这一段。
3. **远端渲染**：在空闲卡上一帧一卡渲染（nice 19），然后取回。

几个注意点：
- 不同段可以同时预览；**同一段不要同时跑两次预览**。
- 镜头编号和每个镜头当前的设置（对焦目标、光圈、太阳屏幕位置、是否快速、是否特写），看 `preview/<SEG>_pv.json` 里的 `shots` 和 `light`；整段的在 `<SEG>_look.json`。
- 构建日志在 `logs/pv_build_<SEG>.log`，渲染日志在 `cloud/logs/dispatch_pv_*.log`。

## 覆盖文件格式
```json
{
  "look":   { "light": {...}, "grade": {...}, "npr": {...},
              "grade_closeup": {...}, "grade_titan": {...} },
  "shots":  { "3":     { "light": {...}, "grade": {...}, "npr": {"lref_mul": 1.2} },
              "f1052": { "light": {"focus": "hero:德蕾琪娜_mesh", "fstop": 5.6} } },
  "lights": [ { "name": "thanos_fill", "type": "AREA", "shots": [2, 3], "anchor": "titan",
                "offset": [-0.8, 0.4, 1.5], "color": [1.0, 0.85, 0.7], "energy": 150, "size": 1.0,
                "only": "titan" } ]
}
```
- `look`：整段生效，深度合并到 `src/build_look.py` 里的 `LOOK` 默认值上。
- `shots`：按镜头生效。键可以写镜头号（从 0 开始，`"3"`），也可以写 `"f<帧号>"`，表示包含该帧的那个镜头。多个键命中同一镜头时按顺序合并。
- `lights`：追加灯光，详见下文。

### 常用参数（括号里是全局默认）
**light**（epic_light，每个镜头在起始帧打常量关键帧）：

| 参数 | 默认 | 说明 |
|---|---|---|
| `fog_density` | 0.0015（特写 0.001） | 体积雾盒密度。0 等于无雾 |
| `fog_color` | (0.84,0.89,0.97) | 雾的颜色，冷灰蓝 |
| `fstop` | 4.0 | 自动模式：实际光圈 = min(22, max(fstop, 让 `focus_depth` 全部落在景深内所需的 f 值))。**在 `shots` 里写 `fstop` 时就用这个值，不再自动收小** |
| `focus_depth` | 0.30 m | 必须全清晰的深度（整个头） |
| `focus` | 自动 | `"hero:<网格名>"` / `"titan"` / `"none"`（不改相机原有景深） |
| `dof` | true | false = 这个镜头不碰景深 |
| `sun_screen` | 自动 | 逆光太阳在画面上的位置 `[x, y]`（0–1，左下为原点）。默认取原主太阳所在的一侧，放在画面上缘 |
| `sun_strength` | 5（灭霸镜头 2.5） | 逆光太阳的强度（W/m²） |
| `rim_boost` | 1.6 | 角色边缘光倍数 |
| `titan_key` | true | 灭霸正面暖主光：只照灭霸，开启光照链接 |
| `titan_key_strength` | 3.0 | 正面主光强度（W/m²） |
| `titan_key_side` / `titan_key_up` | 35° / 25° | 主光相对“脸→相机”方向的侧偏角和仰角 |
| `titan_key_color` | (1,0.84,0.66) | 正面主光颜色 |
| `fx_light_volume` | 0.15 | 蓝紫色特效灯在体积雾里的系数。避免特效光把整帧雾染紫，表面照明不变 |
| `disk` | false | 可见日轮。默认关，改用后期的“云中亮区 + 光柱” |
| `closeup_frac` | 0.06 | 主角脸部面积超过画面这个比例算特写 |
| `hero_face_min` | 0.005 | 主角脸部超过画面 0.5% 才能成为对焦目标，否则对焦灭霸，再否则对焦主角上半身 |
| `fast_deg` / `fast_pan` | 1.5°/帧 / 0.04 画宽/帧 | 判定“快速运动镜头”的阈值：相机旋转的 p90，或主体平移的 p90。快速镜头关掉日轮和光斑，光束降到 ×0.3 |

**grade**（epic_grade 合成，每个镜头打常量关键帧）：

| 参数 | 默认 | 说明 |
|---|---|---|
| `strength` | 1.0（特写 0.7，灭霸镜头 0.8） | 后期总强度 |
| `contrast` | 1.15（特写 1.22） | CDL power，以画面中位亮度为枢轴 |
| `bloom` | 0.5（灭霸镜头 0.4） | Fog Glow 混合强度，阈值自动取 P96 |
| `streak` | 0.3 | 水平星芒 |
| `ghosts` | 0.5 | 镜头光斑（快速镜头为 0） |
| `beams` | 0.6 | 屏幕空间光柱，光源是逆光太阳的投影位置，太阳出画时为 0 |
| `sunglow` | 1.5 | 太阳位置的云中亮区，叠加量 = 中位亮度 × 该值 |
| `warm_size` | 0.45 | 太阳附近暖金区的大小（画宽比例） |
| `warm_rgb` | (1.14,1,0.80) | 太阳附近暖金区的颜色 |
| `cool` | 1.0（A1/A2/SEG2/SEG4 为 1.7） | 冷灰蓝整体倾向。0 = 不偏冷 |
| `cool_rgb` | (0.93,0.98,1.08) | 冷色乘子 |
| `lo_tint` / `hi_tint` | (0.90,0.95,1.06) / (1.04,1,0.95) | 暗部 / 高光分调 |
| `sat` | 1.08 | 饱和度 |
| `dispersion` | 0.012 | 色散 |
| `vignette` | 0.35 | 暗角 |

**npr**：
- 整段级（写在 `look.npr`）：`hair_lit`、`hair_white`、`hair_shadow_thr`、`hair_shadow_color`、`skin_tint`、`rim`、`outline_px`、`lineart`（false 关掉 Line Art）、`lineart_radius`。
- 镜头级只有一个：`lref_mul`。大于 1 时这个镜头的角色更亮，例如 1.2；小于 1 时更暗。

### 追加灯光 `lights`
| 字段 | 说明 |
|---|---|
| `name` | 灯名，生成的对象叫 `EPIC_xl_<name>` |
| `type` | `AREA` / `POINT` / `SPOT` / `SUN` |
| `shots` | 镜头号列表，或 `"all"`。其余镜头里这盏灯的能量为 0 |
| `anchor` | `camera`：以相机为原点；`titan`：以灭霸双眼为原点；`hero:<网格名>`：以该主角眼睛为原点；`world`：`offset` 即世界绝对坐标 |
| `offset` | 相对锚点的偏移，用镜头标定帧时相机的坐标轴：[右, 上, 朝向相机]，单位米。灯自动朝向锚点（锚点为 camera 时朝向画面中心） |
| `color` / `energy` / `size` / `spot_deg` | 颜色 / 能量（AREA、POINT、SPOT 单位 W，SUN 单位 W/m²）/ AREA 尺寸 / SPOT 角度 |
| `volume` | 体积雾系数，默认 0，不照亮雾 |
| `only` | 只照指定对象（EEVEE 光照链接，已实测生效）：`"titan"`、`"heroes"`，或网格名列表 |

注意：灯的位置只在每个镜头的标定帧（镜头中间帧）按锚点放好并打关键帧，**镜头内不会跟随角色移动**。角色在镜头里移动很大时，请把灯放得远一些、尺寸大一些。

## 示例
**SEG3：7 号镜头（f1526 起的特写）收小光圈、关掉雾；包含 f1500 的镜头（5 号）对焦艾尔妲，并给她补一点正面光：**
```json
{
  "shots": {
    "7":     { "light": { "fstop": 8, "fog_density": 0 }, "grade": { "bloom": 0.3 } },
    "f1500": { "light": { "focus": "hero:SEG3_E_艾尔妲_mesh" } }
  },
  "lights": [
    { "name": "eld_fill", "type": "AREA", "shots": [5], "anchor": "hero:SEG3_E_艾尔妲_mesh",
      "offset": [0.6, 0.3, 1.2], "color": [1, 0.9, 0.8], "energy": 40, "size": 0.8, "only": "heroes" }
  ]
}
```
**SEG4 整段更冷、紫色更收：**
```json
{ "look": { "grade": { "cool": 2.0, "sat": 1.0 }, "light": { "fx_light_volume": 0.05 } } }
```

这个示例已经实测过：示例文件在 `overrides/examples/SEG3_example.json`，预览图里 f1500 的角色变亮并补了光，f1535 的雾被关掉、光圈为 f/8。**注意示例文件放在 `examples/` 子目录里不会被读取**；要生效，必须复制成 `overrides/<SEG>.json`。

## 改完之后
1. 先用 `bash src/preview.sh <SEG> <帧号...>` 抽帧确认。
2. 整段重建：`bash src/build_all.sh <SEG>`。
3. 相机逐帧核对（必须 0 帧不一致）：`Blender -b <原 blend> --python src/camcheck.py -- $PWD/<SEG>_look.blend`。
4. 交回 Lor，由 Lor 统一远端渲全片：`cd cloud && ./run_cloud.sh look2`。

## "set"：直接改场景自带的值（Lor 2026-12-10 新增）
用于 EPIC 层管不到的东西：场景自带的体积雾材质、世界参数、原有合成节点等。
```json
"set": [
  {"path": "bpy.data.materials['ENVC low moving dust belt'].node_tree.nodes['Math.013'].inputs[0].default_value", "value": 0.004, "shots": {"14": 0.0}},
  {"path": "bpy.data.objects['ENVC far aerial dust'].hide_render", "value": false}
]
```
- path 必须以 `bpy.data.` 开头，最后一段是要设的属性名。
- 没有 `shots` 时，整段直接设为 value；有 `shots` 时，在每个镜头起始帧打常量关键帧，没列出的镜头用 value。镜头键写法同 `shots`（镜头号或 `f帧号`）。
- 构建结果的 json 里 `set` 字段记录实际应用的项。

## "scale"：按比例改场景自带、可能带动画的值（Lor 2026-12-10 新增）
同时改当前值和该属性的全部关键帧（含手柄），用来压上游合成/世界/材质里已经打了关键帧的色调或强度。
```json
"scale": [
  {"path": "bpy.data.scenes['Scene'].node_tree.nodes['FX4 tint fac'].inputs[1].default_value", "mul": 0.25},
  {"path": "bpy.data.scenes['Scene'].node_tree.nodes['ENVC per-shot grade tint'].inputs[2].default_value", "lerp_to": [1,1,1,1], "t": 0.5}
]
```
- `mul`：标量或逐通道列表；`lerp_to` + `t`：朝目标值拉近 t。
- 世界节点：`bpy.data.worlds['名字'].node_tree.nodes['节点名'].inputs[i].default_value`。
- 执行顺序：set 之后、保存之前；构建 json 的 `scale` 字段记录改了多少个关键帧。

## "grade_bypass"：按帧区间让 EPIC 后期变中性（Lor 2026-12-10 新增）
`"grade_bypass": [[666, 681]]`：这些帧里 EPIC_cool、CDL、饱和度回到中性，bloom/streak/ghost/beam/sunglow/分调/色散/暗角归零；
上游的负片、白闪、特效帧保持原样；b+1 帧恢复原值。适合原片里已有的白闪/负片插帧。

## "early": true（set 项，Lor 2026-12-10 新增）
在 set 的某一项里加 `"early": true`，它会在三渲二标定和 EPIC 标定**之前**执行（同样支持 shots 常量关键帧）。改天空、雾、曝光这类会影响标定的值时用 early，CDL 枢轴和角色亮度标定会按改后的画面计算。
关于 `view_settings.curve_mapping.black_level` 不能逐镜头打帧：请改用逐镜头的 EPIC 调色参数（grade 的 contrast/cool_rgb）或 early set 的曝光值；若仍不够，把需要的逐镜头黑位数值写进 REPORT，我再评估在 EPIC 里加一个可打帧的黑位节点。

## "gain_keys"：镜头内按帧插值的增益（Lor 2026-12-10 新增）
`"gain_keys": [[420, [1.3,1.3,1.3]], [465, [0.75,0.75,0.78]]]`：在该帧所在镜头的调色（EPIC_cool）之上再乘一个 RGB 增益，同一镜头内的几个关键帧之间线性插值，第一个/最后一个值分别保持到镜头首/尾；其他镜头不受影响。帧号是该段 blend 的场景帧号。适合原片在一个镜头内由亮变暗（SEG1 镜5、A1）的情况。

## "black"：逐镜头黑位抬升（Lor 2026-12-10 新增）
`"black": {"3": 0.02, "f1052": 0.015}`：在 EPIC_cdl 的 Offset 上按镜头打常量关键帧（三通道相同），未列出的镜头为 0。正值抬黑位（暗部变灰亮），负值压黑。

## 经验条目（灯光师反馈汇总）
- `set` 可以按镜头打曝光：`{"path": "bpy.data.scenes['Scene'].view_settings.exposure", "value": 0.0, "shots": {"3": 0.4}}`（SEG5 实测生效）。
- ColorBalance 节点有两个同名 `Lift` 输入，`set` 路径里要用索引 `inputs[2]`，不能用 `inputs['Lift']`。
- 黑位不要用 `view_settings.curve_mapping.black_level`（不能打帧），用 `"black"`。
