"""Make the before/after proof from decoded local master frames at matched timestamps."""
from pathlib import Path
import importlib.util
base=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('sheet8',base.parent/'look8/compare.py')
layout=importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
full=(0,0,3840,2160)
layout.FRAMES=[
    (5440,'失去平衡',full),
    (5466,'肩背落地',full),
    (5586,'落地后的停顿',full),
    (5598,'切到地面机位',full),
    (6128,'灭建国亮相时闭口',(1352,708,896,504)),
]
out=layout.ROOT/'qa/look9/fall-before-after.jpg'
layout.sheet([8,9]).save(out,quality=94,subsampling=0)
print(out)
