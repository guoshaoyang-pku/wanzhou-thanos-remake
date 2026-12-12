"""Describe the source-side renderer invocation for a 60 Hz anchor in the existing master."""
import bisect,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def describe(tick):
    if not 0<=tick<6884:raise ValueError(tick)
    data=json.loads((HERE/'map.json').read_text());runs=data['runs']
    run=runs[bisect.bisect_right([x['start'] for x in runs],tick*2)-1]
    tag=run['tag'];st=(tick*2+run['offset'])//2
    if tag=='TAIL':return {'output60':tick,'kind':'white','code_values_yuv10':[940,512,512]}
    out='<destination>'; inherited=run['layers']; guard=run['guard_frame']
    base='/data/r10render/look3/look6-4k60'
    if inherited:
        ident=inherited[-1];spec=data['patches'][ident];ver=spec['version']
        root=f'/data/r10render/look3/{ver}-4k60/passes/{ident}/config'
        command=[out,tag,str(st),str(st),run['lighting'],str(int(guard is not None))]
        if ver!='look7':command+=['~'.join(inherited[:-1]) or '-']
        entry=root+'/render_pass.py'
    elif guard is not None or run['lighting']=='original':
        entry=base+'/overrides/shot-repair-v1/config/overlay_render.py'
        command=[out,tag,str(st),str(st),run['lighting'],str(guard) if guard is not None else 'none']
    else:
        entry=base+'/config/render_look6.py';command=[out,tag,str(st),str(st)]
    return {'output60':tick,'source30':st/2,'source60':st,'camera':run['camera'],
            'environment':{'WANZHOU_SHADOW_FACTOR':str(run['factor'])},
            'equivalent_4k_blender_args':[data['runtime']['blender'],'-b',data['scenes'][tag]['remote'],'--disable-autoexec','--python-exit-code','2','-P',entry,'--',*command],
            'uhd120_setup':{'scene':data['scenes'][tag]['remote'],'layers':inherited,'apply':'apply(scene, run)','start':run['start'],'end':run['end']}}
if __name__=='__main__':
    import sys
    print(json.dumps(describe(int(sys.argv[1])),indent=2,ensure_ascii=False))
