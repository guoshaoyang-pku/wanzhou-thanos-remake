"""Sample the two native 4K masters at the same presentation timestamps."""
import importlib.util
from pathlib import Path

root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sheet8', root.parent / 'look8/compare.py')
layout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)

full = (0, 0, 3840, 2160)
layout.DEST = layout.ROOT / 'qa/look11'
layout.FRAMES = [
    (4422, '登龙斩后，肩膀先后仰', full),
    (4435, '脚步接住重心', full),
    (5085, '蹬地起跳', full),
    (5344, '落地后屈膝角力', full),
    (5400, '光轮压进胸甲', full),
    (5472, '收势与倒地', full),
]
if __name__ == '__main__':
    out = layout.DEST / 'look10-look11.jpg'
    layout.sheet([10, 11]).save(out, quality=95, subsampling=0)
    print(out)
