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
out, tag, lo, hi, light, guard, inherited = sys.argv[sys.argv.index('--') + 1:]
assert tag == plan['tag'] and plan['start'] <= int(lo) <= int(hi) <= plan['end']
assert light in ('original', 'look6')
sys.path.insert(0, str(BASE / 'config'))
from wanzhou_sun import apply as apply_sun

def load_patch(assets,filename,module_name):
    sys.path.insert(0,str(assets))
    loader=importlib.util.spec_from_file_location(module_name,assets / filename)
    module=importlib.util.module_from_spec(loader)
    sys.modules[module_name]=module
    loader.loader.exec_module(module)
    return module

previous=[]
if inherited!='-':
    for i,ident in enumerate(inherited.split('~')):
        prev=HERE/'inherited'/ident
        previous.append(load_patch(prev/'assets',json.loads((prev/'pass.json').read_text())['patch'],f'previous_patch_{i}'))
if plan.get('before'):
    previous.append(load_patch(HERE/'before/assets',plan['before']['patch'],'r10_preceding'))
patch=load_patch(HERE/'assets',plan['patch'],'r10_shot')

def apply(scene):
    if light == 'look6':
        apply_sun(scene)
    for layer in previous:
        layer.apply(scene)
    patch.apply(scene)
    if guard == '1':
        assert lo == hi and int(lo) % 2
        sys.path.insert(0, str(BASE / 'overrides/shot-repair-v1/config'))
        from cut_guard import apply as hold_outgoing_pose
        hold_outgoing_pose(scene, int(lo)//2)

sys.modules['wanzhou_sun'] = types.SimpleNamespace(apply=apply)
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [out, tag, lo, hi]
runpy.run_path(str(BASE/'config/render_look6.py'), run_name='__main__')
