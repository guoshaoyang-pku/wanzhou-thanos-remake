"""Apply one approved editorial patch before the frozen 60 Hz renderer evaluates this exposure."""
import importlib.util
import json
from pathlib import Path
import runpy
import sys
import types

BASE = Path('/data/r10render/look3/look6-4k60')
HERE = Path(__file__).resolve().parent
plan = json.loads((HERE / 'pass.json').read_text())
out, tag, lo, hi, light, guard = sys.argv[sys.argv.index('--') + 1:]
assert tag == plan['tag'] and plan['start'] <= int(lo) <= int(hi) <= plan['end']
assert light in ('original', 'look6')
sys.path.insert(0, str(BASE / 'config'))
from wanzhou_sun import apply as apply_sun

assets = HERE / 'assets'
sys.path.insert(0, str(assets))
loader = importlib.util.spec_from_file_location('r10_shot', assets / plan['patch'])
patch = importlib.util.module_from_spec(loader)
sys.modules[loader.name] = patch
loader.loader.exec_module(patch)

def apply(scene):
    if light == 'look6':
        apply_sun(scene)
    patch.apply(scene)
    if guard == '1':
        assert lo == hi and int(lo) % 2
        sys.path.insert(0, str(BASE / 'overrides/shot-repair-v1/config'))
        from cut_guard import apply as hold_outgoing_pose
        hold_outgoing_pose(scene, int(lo)//2)

sys.modules['wanzhou_sun'] = types.SimpleNamespace(apply=apply)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [out, tag, lo, hi]
runpy.run_path(str(BASE/'config/render_look6.py'), run_name='__main__')
