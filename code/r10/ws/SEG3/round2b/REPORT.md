# SEG3 round2b（基于 round2，针对 Lor 两条意见）

交付：`SEG3-r2b.blend`、`SEG3-r2b-960x540.mp4`（499 帧，960×540，12 spp）、`frames/`、`compare/fix_check_1584-1852.jpg`（上原片下候选）、`motion.json`、脚本 `src/fix_r2b.py`。
命令：`$B -b ../round2/SEG3-r2.blend --disable-autoexec -P src/fix_r2b.py -- $PWD/SEG3-r2b.blend`，然后 `render_seq.py ... 960 540 12`、ffmpeg、`python3 src/motion_r2.py frames 3 motion.json`。

1. **棕色“念珠/管子”**：查明是中性环境占位 `far ridge.*`（一排球体组成的远山脊）。C3 俯拍（f1584–1595，相机高 38 m）直接看到它；C5 降落段 f1841–1847 也被它和 `broken columns*`/`broken cross beam*` 挡住。处理：这 32 个占位物体在 f1584–1595 与 f1837–1882 关键帧隐藏（hide_render，CONSTANT，段外恢复），没有改模型。在我最终的 round2 渲染里 f1600–1680 并没有这串几何（那段是云天+光环+巨枪），所以你看到的应该是 C3 这 12 帧，或者是更早的 round1/中间渲染。
2. **C5 f1848 附近**：round2 最终版 f1848–1882 已经是按眼球骨求解的脸→双眼（眼距 .058/.11/.17/.30/.73，与原片 0% 误差，见 round2/occupancy.json）。真正的问题在 f1841–1847：俯视到正脸的过渡穿过山脊和断柱，画面先是一团暗色遮挡。本轮在 f1844 加了一个从正面偏上看灭霸的中间锚点（灭霸 v.12–1.1，40 mm），1836 和 1848 以后保持不变。相机没开景深，不存在虚焦设置。
3. 回读：切点不变；速度 C3 26.2 对原片 23.4（PASS），其余各镜与 round2 相同（5/6，C2 仍是量化 0 的问题）；动画、交叉、接触距离都没变（只动了 C5 相机 1836–1850 和占位物体的可见性）。

仍需注意：f1843 灭霸在画面下缘（原片在中间），f1838–1841 仍是俯视。
