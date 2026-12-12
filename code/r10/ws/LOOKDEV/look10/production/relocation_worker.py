"""Run an unstarted block at its amended placement, keeping the immutable source recipe."""
import json
from pathlib import Path
import sys

folder=Path(__file__).resolve().parent
config=folder.parent/'config'
sys.path.insert(0,str(config))
import worker

name=sys.argv[1]
amendment=json.loads((folder/'relocation.json').read_text())
recipe=config/'pass.json'
assert worker.sha(recipe)==amendment['recipe']
old=worker.read
placement=amendment['jobs'][name]
def read(path):
    value=old(path)
    if path==recipe:
        assert value['jobs'][name]['host']==placement['previous']
        value['jobs'][name]['host']=placement['actual']
    return value
worker.read=read
worker.render(name)
