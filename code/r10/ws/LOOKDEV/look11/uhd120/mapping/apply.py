"""Recreate one signed Look11 shot state on a freshly opened original .blend."""
import importlib.util
import json
import sys
from functools import lru_cache
from pathlib import Path

HERE=Path(__file__).resolve().parent

@lru_cache(maxsize=1)
def catalog():
    return json.loads((HERE/'map.json').read_text())

def _module(folder,name,alias):
    path=folder/name
    sys.path.insert(0,str(folder))
    spec=importlib.util.spec_from_file_location(alias,path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[alias]=mod
    spec.loader.exec_module(mod)
    return mod

def _reset_namespace():
    # Multiple Blender scene opens in one interpreter may otherwise retain a sibling
    # dependency such as fall.py from a different generation of the signed recipe.
    for name,mod in list(sys.modules.items()):
        file=getattr(mod,'__file__',None)
        if file and Path(file).is_absolute() and (HERE/'layers') in Path(file).parents:
            sys.modules.pop(name,None)
    sys.path[:]=[p for p in sys.path if not isinstance(p,str) or not p.startswith(str(HERE/'layers')+'/')]

def _guard(scene,frame):
    mod=_module(HERE/'base','cut_guard.py','uhd120_source_cut_guard')
    changed=mod.apply(scene,frame)
    for name,strips in changed['extended'].items():
        actor=scene.objects[name]
        for tr in actor.animation_data.nla_tracks:
            for st in tr.strips:
                if (st.name in strips and abs(st.frame_end-(frame+.5))<.0001 and
                    st.extrapolation=='NOTHING' and not st.mute):
                    # The original holds its last keys to .50. Keep the outgoing pose
                    # for the additional .75 exposure up to the next integer cut.
                    st.action_frame_end+=.25/st.scale
                    st.frame_end_raw=frame+.75
    return changed

def apply(scene,run):
    """Apply geometry and lighting; return the signed + fractional cut adjustments.
    Handles multiple ranges sharing one setup. Open the source again between setup changes.
    Pass map.runs entries unchanged. Set the render time after this call.
    """
    if run['tag']=='TAIL':
        raise ValueError('TAIL is a 2-second uniform limited-range video generator')
    fingerprint=json.dumps([run['tag'],run['lighting'],run['layers'],run['guard_frame'],run['guard_order']])
    prior=scene.get('look11_uhd120_mapping')
    if prior is not None and prior!=fingerprint:
        raise ValueError('Reopen the frozen .blend before applying a different shot setup')
    info=None
    if prior is None:
        _reset_namespace()
        layers=[]
        for idx,ident in enumerate(run['layers']):
            spec=catalog()['patches'][ident]
            layers.append(_module(HERE/spec['folder'],spec['entry'],f'uhd120_layer_{idx}'))
        frame=run['guard_frame']
        if frame is not None and run['guard_order']=='before_lighting':
            info=_guard(scene,frame)
        if run['lighting']=='look6':
            sun=_module(HERE/'base','wanzhou_sun.py','uhd120_frozen_sun')
            sun.apply(scene)
        for layer in layers:
            layer.apply(scene)
        if frame is not None and run['guard_order']=='after_layers':
            info=_guard(scene,frame)
        scene['look11_uhd120_mapping']=fingerprint
    scene.camera=scene.objects[run['camera']]
    scene.eevee.shadow_resolution_scale=run['shadow_scale']
    return info
