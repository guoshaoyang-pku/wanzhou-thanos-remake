import subprocess,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,str(O/"src/motion_r2.py"),str(O/"frames"),"4",str(O/"motion.json")],check=True)
