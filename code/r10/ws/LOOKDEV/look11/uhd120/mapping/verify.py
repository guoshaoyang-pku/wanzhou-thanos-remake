"""Independently walk each delivered assembly, then compare every legacy exposure and asset."""
from bisect import bisect_right
from collections import Counter
import json
from pathlib import Path
import hashlib
import sys
HERE=Path(__file__).resolve().parent
LD=HERE.parents[2]
OLD=LD/'rollout/cloud/out/look6-4k60'
def load(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check():
    m=load(HERE/'map.json'); rows=m['runs'];base=load(OLD/'config/recipe.json')
    starts=[r['start'] for r in rows]
    assert starts[0]==0 and rows[-1]['end']==13768 and all(a['end']==b['start'] for a,b in zip(rows,rows[1:]))
    assert 1+sum(a['camera']!=b['camera'] or a['tag']!=b['tag'] for a,b in zip(rows,rows[1:]))>60
    anchors=load(HERE/'provenance.json')['anchors']
    d=load(OLD/'delivery.json');prev=d['sha256']
    source=[]
    for job in sorted(base['jobs'],key=lambda r:r['timeline_first']):
        assert len(source)==job['timeline_first']
        source.extend((job['tag'],t) for t in range(job['first'],job['last']+1))
    assert len(source)==6884
    owners={}; validated=set()
    for v in range(7,12):
        a=m['lineage'][f'look{v}'];path=LD/f'look{v}/production/assemblies'/a['assembly'];recipe=load(path/'config/assembly.json');receipt=load(path/'delivery.json')
        assert recipe['base_master']==prev and receipt['sha256']==a['media_sha256'] and digest(path/'config/assembly.json')==receipt['recipe']
        by_sha={h:i for i,h in recipe['passes'].items()}
        for item in recipe['jobs'].values():
            for t,proof in item['replacements'].items():
                n=int(t)-item['first']+item['timeline_first'];assert source[n]==(item['tag'],int(t))
                ident=by_sha[proof['recipe']];cfg=LD/f'look{v}/production/passes'/ident/'config';pr=load(cfg/'pass.json') if ident not in validated else None
                if pr:
                    assert digest(cfg/'pass.json')==proof['recipe']
                    validated.add(ident)
                owners[n]=(ident,proof)
        prev=receipt['sha256']
    expected_guards=[]; counts=Counter()
    for n,(tag,t) in enumerate(source):
        q=n*2;r=rows[bisect_right(starts,q)-1];assert r['tag']==tag and q+r['offset']==2*t
        assert (q+r['offset'])/4==t/2
        if tag=='TAIL':assert r['lighting']=='white' and not r['layers'];continue
        v=owners.get(n);counts['blender']+=1
        a=anchors[str(n)];assert a[1]==t
        if v:
            ident,proof=v
            assert a[3:]==[proof['recipe'],proof['sha256']]
            assert r['layers'][-1]==ident
            assert [r['camera'],r['factor'],r['lighting'],bool(r['guard_frame'])]==[proof['camera'],proof['shadow_factor'],proof['lighting'],proof['cut_guard']]
            # Recover the ancestry using precisely the file layout baked by the original shim.
            spec=m['patches'][ident];cfg=LD/spec['source_config']
            original=load(cfg)
            job=next(j for j in original['jobs'].values() if j.get('lo',original['start'])<=t<=j.get('hi',original['end']) and str(t) in j['settings'])
            setting=job['settings'][str(t)]
            chain=(setting[3].split('~') if len(setting)>3 and setting[3] else [])+[ident]
            assert chain==r['layers'],(tag,t,chain,r['layers'])
            for parent in chain[:-1]:
                ref=cfg.parent/'inherited'/parent
                assert digest(ref/'pass.json')==m['patches'][parent]['config_sha256']
                for name,h in m['patches'][parent]['assets'].items():
                    assert digest(ref/'assets'/name)==h
        if r['guard_frame'] is not None:expected_guards.append(q)
    for key,h in m['runtime']['baked_files'].items():assert digest(HERE/key)==h
    for layer in m['patches'].values():
        for name,h in layer['assets'].items():assert digest(HERE/layer['folder']/name)==h
    report={'verified_120hz_frames':rows[-1]['end'],'verified_60hz_anchors':len(source),'blender_anchors':counts['blender'],
            'authoritative_passes_across_six_masters':len(validated),'latest_approved_ancestors_checked':len(owners),
            'cut_guard_anchor_count':len(expected_guards),'cut_guard_60hz_ticks':[q//2 for q in expected_guards],
            'original_light_120hz_frames':sum(r['end']-r['start'] for r in rows if r['lighting']=='original'),
            'map_sha256':digest(HERE/'map.json'),'apply_sha256':digest(HERE/'apply.py')}
    (HERE/'verified.json').write_text(json.dumps(report,indent=1)+'\n')
    print(json.dumps(report))
if __name__=='__main__':check()
