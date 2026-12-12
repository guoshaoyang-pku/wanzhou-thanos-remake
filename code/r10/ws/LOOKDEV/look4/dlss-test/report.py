"""Write the short Chinese screening notes from the verified machine receipts."""
from pathlib import Path
import argparse
import json
import re


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('tags', nargs='+')
    args = parser.parse_args()
    out = args.root/'delivery'
    results = {k: json.loads((out/f'{k}-metrics.json').read_text()) for k in args.tags+[k for k in ('A3-quality','A3-dlaa','A3-dlaa64') if (out/f'{k}-metrics.json').exists()]}
    receipt = json.loads((out/'ngx-receipt.json').read_text())
    lines = [
        '# 挽昼 4K DLSS 审片',
        '',
        '三个全幅 4K 文件共用同一帧序。分别打开 `4k-native.mp4`、`4k-direct.mp4`、'
        '`4k-double.mp4` 可以在同一时间点切换版本。并排文件 `comparison-1080p.mp4` 的上幅显示同一镜头，'
        '下面是原始 4K 的 1:1 裁切，黄色方框标示位置。每个镜头原速播放四遍，30 fps。',
        '',
        'A3 检查眼睛和发丝，CLASH 检查交锋时的武器、头发和护甲。SEG2-dust 涵盖场景中的尘效与一次硬切。'
        ' f742 是上一镜头末帧，f743 是下一镜头首帧，这两帧分别初始化时序历史。',
        '',
        'A3 与 CLASH 的画质样片使用冻结的 look4 场景。CLASH 使用修正的阴影分辨率比例 0.85，阴影池 1024 MiB。'
        'SEG2-dust 使用 look5 尘效场景（SHA-256 前八位 8026a32e）。这些实验反映画质模式差异，最新的独立灯光迭代另行评估。',
        '',
        '原生基准是 3840×2160、EEVEE 64 采样。两种 720p 方法使用逐像素相同的原始输入，包含真实深度、镜头及角色运动、每帧相机抖动。'
        '一次为 720p → 2160p Ultra Performance；两次为 720p → 1440p Performance → 2160p Quality。'
        '第二次使用独立时序历史，对第一级已重建画面做双线性抖动采样，再按相同位置提供深度及运动。',
        '',
        '额外的 `A3-quality-comparison.mp4` 和 `A3-quality-4k.mp4` 使用 8 帧真正从几何重新渲染的'
        ' 2560×1440 单采样输入，以 Quality 一次重建到 4K，每段原速播放八遍。所有方法沿用各镜头的 Blender 合成节点和 AgX 输出。',
        '',
        '原生 4K 抖动输入还经过一次 3840×2160 → 3840×2160 NVIDIA DLAA，其输入含独立真实几何采样、'
        '深度及移动角色的运动矢量。在 `A3-dlaa-comparison.mp4` 里可以同时看原生、Quality、DLAA。'
        '`A3-dlaa-4k.mp4` 保留 DLAA 的全画幅输出。此处的动画输入和 NGX 时间步均为 30 Hz。',
        '',
        '## 与原生 4K 的差异',
        '',
        '以下均值使用进入镜头第 5 帧起的画面，数据取自压制前的 4K PNG。PSNR 和 SSIM 越大越接近参照。'
        '细边的绝对误差以 0–255 的亮度单位计算，在原生画面梯度最高的 5% 像素上测量，越小越好。'
        '边缘对比度是同一掩膜中梯度幅值的比例，原生为 1。时序误差是相邻帧亮度变化与原生对应变化的平均绝对差，越小越好。',
        '',
        '| 镜头 | 输入与处理 | 亮度 PSNR (dB) | 亮度 SSIM | 细边误差 | 边缘对比度 | 时序误差 |',
        '| --- | --- | ---: | ---: | ---: | ---: | ---: |',
    ]
    labels = {'direct':'720p 一次', 'double':'720p 两次', 'quality':'1440p 一次', 'dlaa':'2160p 单采样 DLAA', 'dlaa64':'2160p 64采样再 DLAA'}
    for tag, result in results.items():
        for mode, m in result['mean'].items():
            lines.append(f'| {tag} f{result["first"]}–{result["last"]} | {labels[mode]} | '
                         f'{m["psnr_y_db"]:.2f} | {m["ssim_y"]:.4f} | {m["edge_mae_8bit"]:.2f} | '
                         f'{m["edge_contrast_ratio"]:.3f} | {m["temporal_delta_mae_8bit"]:.2f} |')
    a = results['A3']['mean']
    lines += ['', f'A3 眼部近景，一次重建的细边对比度为原生的 {a["direct"]["edge_contrast_ratio"]:.1%}，'
              f'两次为 {a["double"]["edge_contrast_ratio"]:.1%}。第二次使银发的细轮廓趋软。'
              '1440p Quality 减少睫毛和发丝附近的误差；真实 4K 单采样 DLAA 的发丝更连续，'
              '上睫毛与虹膜交界仍能看见原生 64 采样中较少出现的细颗粒。']
    if 'CLASH' in results:
        battle = results['CLASH']['mean']
        lines += ['', f'CLASH 交锋段，两次处理的时序亮度误差从 {battle["direct"]["temporal_delta_mae_8bit"]:.2f} '
                  f'降到 {battle["double"]["temporal_delta_mae_8bit"]:.2f}，同时细边对比度从原生的 '
                  f'{battle["direct"]["edge_contrast_ratio"]:.1%} 降到 {battle["double"]["edge_contrast_ratio"]:.1%}。'
                  '武器亮边、发丝和铠甲交界的线条随之变软。']
    if (out/'dust-diagnostic.json').exists():
        dust = json.loads((out/'dust-diagnostic.json').read_text())['errors_against_native_in_identified_dust_footprint']
        lines += ['', f'尘效 f747 仅在脚后方纯体积变化的像素内，一次和两次重建相对原生的亮度误差分别为 '
                  f'{dust["direct"]["masked_luma_mae_8bit"]:.2f} 和 {dust["double"]["masked_luma_mae_8bit"]:.2f}/255。'
                  '原生以薄雾与碎石为主，两路 720p 重建可见更明显的浅色团块。右下角热图通过单独关闭五个体积物体测得，'
                  '其他八粒实体保持相同。仅据这张开关对照无法严格区分低采样噪声和时序残影。见 `dust-f747.png`。']
    lines += ['', '## 运行记录', '',
              f'设备为 {receipt["driver"]}，Linux Vulkan NGX SR 库 310.9.16。'
              '表中秒数含 RGBA32F 文件读写、Vulkan 提交及同步读回。两级分别计时，中间 CPU 取样、原始几何渲染、'
              '合成和视频压制另计，因此这里不能作为实时游戏帧率或整片渲染速度。',
              '', '| 镜头 | 帧数 | 720p 直达 4K（秒） | 720p→1440p（秒） | 再到 4K（秒） |',
              '| --- | ---: | ---: | ---: | ---: |']
    for tag in args.tags:
        row = receipt['runs'][tag]
        lines.append(f'| {tag} | {row["direct"]["evaluated"]} | {row["direct"]["seconds_with_io"]:.2f} | '
                     f'{row["mid"]["seconds_with_io"]:.2f} | {row["double"]["seconds_with_io"]:.2f} |')
    quality = receipt['runs']['A3'].get('quality', {})
    if quality:
        lines += ['', f'1440p Quality 共 {quality["evaluated"]} 次 GPU 求值与读回，耗时 {quality["seconds_with_io"]:.2f} 秒。']
    dlaa = receipt['runs']['A3'].get('dlaa', {})
    if dlaa:
        lines += ['', f'4K 原生输入 DLAA 共 {dlaa["evaluated"]} 次 GPU 求值与读回，耗时 {dlaa["seconds_with_io"]:.2f} 秒。']
    if 'A3-dlaa64' in results:
        lines += ['', '完整 64 采样再加 DLAA 的画质对照为 `A3-dlaa64-comparison.mp4`，'
                  '对照中的三个版本依次为未继续处理的 4K64、4K 单采样 DLAA、4K64 再 DLAA。'
                  '三个版本共用真实几何和原始场景后期。']
        got = results['A3-dlaa64']['mean']['dlaa64']
        ch = json.loads((out/'A3-dlaa64-change.json').read_text())['mean']
        lines += ['', f'原生 64 采样再做 DLAA 后，稳态帧的细边对比度保留原生的 {got["edge_contrast_ratio"]:.1%}，'
                  f'整幅有 {ch["within_one_rgb_code_fraction"]:.1%} 的像素每个 RGB 通道变动至多 1/255。'
                  '对比图中，64 采样输入本身已使睫毛和虹膜交界平整；再做 DLAA 会使细发线稍软。'
                  '这一近景未显示额外的可辨细节，母版采用直接原生 64 采样更合适。此结论针对这段测试画面的比较。']
    timings = receipt['blender_export_including_exr_save_seconds']
    items = [('native_4k_64', '4K 原生 64 采样'), ('720p_1','720p 单采样带辅助通道'),
             ('1440p_1','1440p 单采样带辅助通道'), ('4k_1','4K 单采样带辅助通道'),
             ('4k_64_aux','4K 64 采样带辅助通道')]
    lines += ['', 'A3 在共享农场的 Blender 几何渲染与 EXR 保存中位耗时为 ' +
              '，'.join(f'{name} {timings[key]["median_seconds"]:.2f} 秒/帧'
                       for key, name in items if key in timings) +
              '。辅助通道导出包含用于形变运动的连续帧求值。共享负载随时间变化，这套离线流程的总耗时没有显示出加速。']
    match = json.loads((out/'native-match-A3f38.json').read_text())
    lines += ['', f'A3 f38 经过同一离线合成与正式渲染逐像素复核，{100*match["identical_channels_fraction"]:.5f}% 的 RGB 通道值完全相同，'
                  f'各通道最大差 {match["max_abs_display_8bit"]}/255。', '', '每场的 JSON 文件包含逐帧指标。NGX 库版本、PCI 设备、每帧抖动与重置、评估次数、'
              '逐帧读回次数、可执行文件与交付视频的 SHA-256 见 `ngx-receipt.json`。',
              '', '[NVIDIA DLSS SDK](https://github.com/NVIDIA/DLSS/tree/9981c6350dc58c0ce21f024fd65e31e851c31689)']
    markdown = '\n'.join(lines)+'\n'
    markdown = re.sub(r'`([\w.-]+\.(?:mp4|json|png))`', r'[\1](\1)', markdown)
    (out/'README.md').write_text(markdown)


if __name__ == '__main__':
    main()
