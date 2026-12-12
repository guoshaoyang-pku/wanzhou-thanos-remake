# Look10 附加特效

独立补丁，尚未渲染。保留原有的火星、接触灯、砂尘与动作曲线。仅用于独立的镜头场景进程。将 after_contact.py 作为最后的补丁，放在原动作和特效之后、切镜保护之前。分发资产时附带 contacts.json 和 Look10 的 impact/ground9.py。工作区中可直接从相邻目录读取这个依赖。

| 原始场景 | Blender 调用 | 新增效果 |
|---|---|---|
| SEG5 2605–2684，先加载 Look10 press | apply(scene) | 82 条摩擦火星 |
| SEG5 2685–2798，先加载 Look10 fall 近景 | apply(scene) | 32 条火星、31 颗弹跳碎石及 5 股低空浮尘 |
| SEG2 743 落脚 | apply(scene, 'SEG2') | 4 颗碎石和浮尘 |
| SEG3 1385、1396、1403、1479 | apply(scene, 'SEG3') | 15 颗碎石和 4 股浮尘 |

contacts.json 记录 press.json 的 contact 和 fall.json 从 2685 开始的 contacts。动作重做后须重新取样。以 30 Hz 工程时间为准，半帧对应成片一帧。落脚坐标沿用 r10/src/wanzhou_contact_dust.py。实拍前重点检查 2670 和 2725 的光环附近是否过曝、2736 和 2747 是否挡住脸、2798 是否仍有悬空的石块。
