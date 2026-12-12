"""Verify production inputs, including camera-only redraws on top of validated animation."""
from pathlib import Path
from hashlib import sha256
import json

HERE=Path(__file__).resolve().parent


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def check(plan):
    summary={}
    configs={}
    for name,fp in plan['passes'].items():
        f=HERE/'production'/'passes'/name/'config'/'pass.json'
        assert sha(f)==fp
        configs[fp]=(name,f.parent,json.loads(f.read_text()))
    draws={int(t):v['recipe'] for j in plan['jobs'].values() for t,v in j['replacements'].items()}
    cameras={}
    for patch,lo,hi,base in (('overhead.py',3619,3622,3600),('whip.py',5103,5114,5072),('reverse.py',5210,5216,5072)):
        parent=draws[base]
        orig,root,info=configs[parent]
        patch_fp=draws[lo]
        name,path,data=configs[patch_fp]
        assert (data['patch'],data['start'],data['end'])==(patch,lo,hi-1)
        assert data['supersedes']=={orig:parent}
        assert data['scene']==info['scene']
        assert sha(HERE/'reverse'/patch)==sha(path/'assets'/patch)==data['assets'][patch]
        clone=path/'inherited'/orig
        assert sha(clone/'pass.json')==parent
        for asset,fingerprint in info['assets'].items():
            assert sha(clone/'assets'/asset)==sha(root/'assets'/asset)==fingerprint
        observed={int(t):setting[-1] for j in data['jobs'].values() for t,setting in j['settings'].items()}
        assert observed=={t:orig for t in range(lo,hi)}
        assert sorted(t for t,v in draws.items() if v==patch_fp)==list(range(lo,hi))
        for t in observed:
            draws[t]=parent
        cameras[patch]=dict(first=lo,last=hi-1,under=orig,pass_id=name)
    for label,folder,start,stop,files in (
            ('S2+S3','lock',5072,5370,('lock.py','lock.json')),
            ('S4','clash',5370,5598,('clash.py','poses.json'))):
        src=HERE/folder
        metrics=json.loads((src/'validation.json').read_text())
        key=draws[start]
        recipe,path,meta=configs[key]
        assert meta['start']==start and meta['end']==stop-1
        for name in files:
            assert sha(src/name)==sha(path/'assets'/name)==meta['assets'][name]==metrics['sha256'][name]
        applied=[t for t,v in draws.items() if v==key]
        rows=metrics['rows']
        assert sorted(applied)==[r[0] for r in rows]==list(range(start,stop))
        assert all(len(r)==18 and not any(r[1:7]+r[12:15]) for r in rows)
        assert max(r[15] for r in rows)<.001
        assert max(r[16] for r in rows)<.001
        assert max(r[17] for r in rows)<.00001
        contact=[r[8] for r in rows if r[0]>=5084]
        assert min(contact)>0 and max(contact)<.010
        summary[label]=dict(exposures=len(rows),recipe=recipe,
                            max_shaft_plane_angle_deg=max(r[15] for r in rows),
                            max_blade_plane_angle_deg=max(r[16] for r in rows),
                            max_hub_line_offset_m=max(r[17] for r in rows),
                            sampled_clearance_m=[min(contact),max(contact)])
    summary['camera_patches']=cameras
    return summary
