"""Evaluate the original outgoing cut or sword lighting at the actual native half tick."""
from pathlib import Path
import json,runpy,sys,types
import bpy
here=Path(__file__).resolve().parent
out,tag,a,b,lighting,guard=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(here))
if guard!='none':
    assert int(a)==int(b)==int(guard)*2+1
    from cut_guard import apply
    apply(bpy.context.scene,int(guard))
if lighting=='original':
    # The higher-roughness material and masked solar pass are exclusively part of the Look6 lighting module.
    # Loading the frozen performance scene and bypassing that single module restores the approved sword shot.
    sys.modules['wanzhou_sun']=types.SimpleNamespace(apply=lambda scene:None)
else:
    assert lighting=='look6'
base=Path('/data/r10render/look3/look6-4k60/config/render_look6.py')
sys.argv=sys.argv[:sys.argv.index('--')+1]+[out,tag,a,b]
print('SHOT_OVERRIDE',lighting,guard,a,b,flush=True)
runpy.run_path(str(base),run_name='__main__')
