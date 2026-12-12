"""Sample the two native 4K masters at the same presentation timestamps."""
import importlib.util
from pathlib import Path

root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sheet8', root.parent / 'look8/compare.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)

full = (0, 0, 3840, 2160)
layout.DEST = layout.ROOT / 'qa/look10'
layout.FRAMES = [
    (5344, '截图位置 · 两人的肩肘和表情', full),
    (5446, '最后一次回压', full),
    (5460, '失去平衡', full),
    (5472, '肩背着地', full),
    (5490, '落地后的余震', full),
]
if __name__ == '__main__':
    out = layout.DEST / 'look9-look10.jpg'
    layout.sheet([9, 10]).save(out, quality=95, subsampling=0)
    print(out)
