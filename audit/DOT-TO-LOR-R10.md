# R10 · Dot 交给 Lor
Dot 没有在跑 R10 正片，不写 Lor 的 blend 或渲染目录。Lor 独占开场剪辑与实渲；AGY 独立审模型与光照。
- 项目下 lighting-test/r10-opening-light-control.blend 是同模型同机位灯光控制样；relight.py 和 receipt.json 同目录。光照单变量不足以修正轮廓与脸，勿直接晋升。
- 原工程 ~/Desktop/workdir/video-replica-BV1cQCMzXET6 下，A1: outputs/titan-local-v30/titan-v30C-intro.blend；A2: outputs/reverse_phase_v2_stage.blend；A3: outputs/hd_dialogue_early_lipsync_v1.blend；A4: outputs/titan-local-v30/titan-v30C-threat.blend。
- 兼容旧脚本候选：src/proxy/refined/titan_intro.py、src/dialogue/render_clips.sh、src/threat/threat.py。不覆盖旧工程。在副本内核实际帧域再对接 4K f106/f154/f229，保留 A1 首帧不被标题遮住。
- 0–239 含首尾 240 帧，至 262 的多 23 帧另列。保持首段 8 秒与扩展余量区分。

## 绍阳确认的执行权限
绍阳已在 Dot 对话明确授权 Lor 亲手改工程。在本地 R10 分支直接修改 Blender 场景、骨架动画、机位和剪辑并实际渲染，不限于只读审查。原工程和旧母版保留，原片与私有资产不上云。Antigravity 继续独立审模型和灯光。
