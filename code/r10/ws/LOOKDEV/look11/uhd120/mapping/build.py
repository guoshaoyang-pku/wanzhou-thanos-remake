"""Freeze every 60-Hz Look11 exposure and the corresponding quarter-source-frame evaluation."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib,json,shutil,sys
HERE=Path(__file__).resolve().parent
LOOKDEV=HERE.parents[2]
PROD=LOOKDEV/'look11/production'
sys.path.insert(0,str(PROD))
import pipeline as p
import baseline
read=p.read
sha=p.sha
def put(name,data): (HERE/name).write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
def copy(path,target,digest):
    assert sha(path)==digest,(path,digest)
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path,target)
    return digest

@lru_cache(None)
def frozen(ident):
    folder=baseline.pass_config(ident)
    return folder,read(folder/'pass.json')
@lru_cache(None)
def exposed(ident):
    folder,recipe=frozen(ident)
    images={}
    for sub in (folder.parent/'pieces').glob('*/pass-verified.json'):
        report=read(sub)
        assert report['recipe']==sha(folder/'pass.json')
        for n,row in report['frames'].items():
            assert n not in images
            images[n]=row
    assert len(images)==recipe['end']-recipe['start']+1
    return images

def project():
    master=p.R10/'review/R10-full-look11-4K60-HEVC.mp4'
    final=PROD/'assemblies/21342efb54dddd1b'
    receipt=read(final/'delivery.json'); manifest=read(final/'config/assembly.json')
    assert sha(master)==receipt['sha256']=='bc58369e9eea70cded8e60087336069b96b84eab4f12d0392fc34fada99a8650'
    assert sha(final/'config/assembly.json')==receipt['recipe']
    base,rows=p.catalog()
    ids={v:k for k,v in manifest['passes'].items()};assert len(ids)==7
    native=read(HERE/'native-base.json')
    archives=read(p.OLD/'native-exposures.json')
    observed=[];sources={};layers=set()
    for key,row in rows.items():
        tag=row['tag'];ar=archives[key]
        old=read(p.OLD/'shot-overrides/receipts'/(key+'.json'))['sources'] if 'final_override' in ar else {}
        if tag!='TAIL':default=ar['remote']+'/native.json'
        latest=manifest['jobs'].get(key,{}).get('replacements',{})
        for t in range(row['first'],row['last']+1):
            timeline=row['timeline_first']+t-row['first']
            assert timeline==len(observed)
            if tag=='TAIL':
                observed.append(dict(tag=tag,offset=0,factor=1.,shadow_scale=1.,camera=None,lighting='white',layers=[],guard_frame=None))
                continue
            rec=old.get(str(t));real=default
            if rec:real=str(Path(rec['src']).parents[1]/'native.json')
            anchor=native[real]; assert anchor['source_sha256']==base['scenes'][tag]['sha256']
            val=anchor['native'][str(t)]; assert val[0]==t/2
            factor=anchor.get('shadow_factor',1.0)
            source_scale=val[2]/factor
            camera=val[1];light=rec['lighting'] if rec else 'look6';guard=rec['cut'] if rec else False
            stage=row['inherited'].get(str(t),'').split('~') if row['inherited'].get(str(t)) else []
            proof=None
            if str(t) in latest:
                proof=latest[str(t)]
                ident=ids[proof['recipe']]
                stage=baseline.layers_at(ident,t)
            elif stage:
                proof=exposed(stage[-1])[str(t)]
            if proof:
                assert proof['time']==t/2 and proof['recipe']==sha(frozen(stage[-1])[0]/'pass.json')
                assert proof['camera']==camera,(tag,t,camera,proof['camera'])
                if str(t) not in latest and str(t) in row.get('source_exposure',{}):
                    assert proof['sha256']==row['source_exposure'][str(t)]['sha256']
                camera,light,guard,factor=proof['camera'],proof['lighting'],proof['cut_guard'],proof['shadow_factor']
            layers.update(stage)
            sources[timeline]=[key,t,anchor['receipt_sha256'],proof['recipe'] if proof else None,proof['sha256'] if proof else (rec['sha256'] if rec else None)]
            observed.append(dict(tag=tag,offset=2*(t-timeline),factor=factor,shadow_scale=round(source_scale*factor,5),
                                  camera=camera,lighting=light,layers=stage,guard_frame=t//2 if guard else None))
    assert len(observed)==6884 and sum(bool(x['tag']=='TAIL') for x in observed)==120
    assert sum(x['lighting']=='original' for x in observed)==70
    assert len(sources)==6764
    rules=[]
    for q in range(2*len(observed)):
        n=q//2
        state=observed[n].copy();tag=state['tag']
        # Hold only discontinuous cross-cut curves. The next .25 exposure already
        # lies inside the outgoing frame when its .50 anchor has a signed cut guard.
        if q%2 and state['guard_frame'] is None and n+1<len(observed):
            right=observed[n+1]
            if right['tag']==tag and right['guard_frame'] is not None and (q+state['offset'])%4==1:
                state['guard_frame']=right['guard_frame']
        state['guard_order']=('after_layers' if state['layers'] else 'before_lighting') if state['guard_frame'] is not None else None
        if not rules or any(rules[-1][k]!=v for k,v in state.items()):
            rules.append(dict(start=q,end=q+1,**state))
        else:rules[-1]['end']=q+1
    layer_index={}
    for ident in sorted(layers):
        cfg,rec=frozen(ident); dest=HERE/'layers'/ident
        assets=rec['assets']; assert rec.get('before') is None,(ident,'has additional before layer')
        for name,h in assets.items():copy(cfg/'assets'/name,dest/name,h)
        layer_index[ident]={'version':cfg.parents[3].name,'entry':rec['patch'],'folder':str(dest.relative_to(HERE)),
                            'config_sha256':sha(cfg/'pass.json'),'entry_sha256':assets[rec['patch']],
                            'assets':assets,'source_range_60hz':[rec['start'],rec['end']+1],
                            'source_config':str(cfg.relative_to(LOOKDEV)/'pass.json'),
                            'render_shim_sha256':sha(cfg/'render_pass.py')}
    files={}
    for name,digest in base['files'].items():
        path=p.OLD/'config'/name
        files['base/'+name]=copy(path,HERE/'base'/name,digest)
    path=p.OLD/'shot-overrides/config/cut_guard.py'
    files['base/cut_guard.py']=copy(path,HERE/'base/cut_guard.py',sha(path))
    configs={'look6':str(p.OLD.relative_to(LOOKDEV)/'config/recipe.json'),
             'look6_override':str(p.OLD.relative_to(LOOKDEV)/'shot-overrides/config/overrides.json')}
    accepted={6:'',7:'4183353cf28c637f',8:'b564a869d04039f6',9:'a2439a3dff6526cd',10:'e9eef7cc96be2e6b',11:final.name}
    lineage={}
    for v,i in accepted.items():
        folder=LOOKDEV/f'look{v}/production/assemblies'/i if v>6 else p.OLD
        r=read(folder/'delivery.json')
        lineage[f'look{v}']={'assembly':i,'media_sha256':r['sha256'],'config_sha256':r['recipe'],'receipt':str((folder/'delivery.json').relative_to(LOOKDEV))}
    scenes=base['scenes']
    out={'frames':13768,'fps':120,'audio_sha256':p.AUDIO_SHA,'master_sha256':receipt['sha256'],
         'source_fps':30,'source_time':'(output_tick + run.offset)/4','scenes':scenes,
         'runtime':{'blender':'/data/r10render/blender-4.5.17-linux-x64/blender',
                    'engine':'BLENDER_EEVEE_NEXT','samples_4k_baseline':base['samples'],'shadow_pool_size':'1024','minimum_shadow_rays':4,
                    'white_limited_10bit':[940,512,512],'external_blend_root':'/data/r10render/proj',
                    'linked_libraries':base['libraries'],'baked_files':files,'source_configs':configs},
         'lineage':lineage,'patches':layer_index,'runs':rules}
    put('map.json',out)
    put('provenance.json',{'format':'output60 -> [look6 chunk, scene60, native.json SHA, optional pass SHA, optional source PNG SHA]','anchors':sources})
    print('ACTIVE',len(rules),'runs',len(layer_index),'layers',len(observed),'60Hz anchors',len(sources),'Blender anchors',
          Counter(x['tag'] for x in observed))
if __name__=='__main__':project()
