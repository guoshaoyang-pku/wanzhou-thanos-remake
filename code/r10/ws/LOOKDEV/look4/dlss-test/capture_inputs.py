"""Record the precise source data of each accepted temporal input and native reference."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as fp:
        for data in iter(lambda:fp.read(2**20),b''): h.update(data)
    return h.hexdigest()


def sequence(root, tag, kind, first, last):
    shot=root/tag
    assert (shot/f'{kind}.ok').is_file()
    log=shot/f'{kind}.log'
    with log.open(encoding='utf-8',errors='replace') as fp:
        assert not any('Shadow buffer full' in row for row in fp), tag
    manifest=(shot/'frames.tsv').read_text().splitlines() if kind=='in_sequence' else []
    records=[]
    for n in range(first,last+1):
        p=shot/kind/f'{n:04}'; info=json.loads((p/'info.json').read_text()); w,h=info['dimensions']
        assert int(info['frame'])==n and int(info['shadow_pool_mib'])==1024
        files={'color.f32':16}
        if kind=='in_sequence':files.update({'depth.f32':4,'motion.f32':8})
        checks={}
        for f,bytes_per_pixel in files.items():
            path=p/f;assert path.stat().st_size==w*h*bytes_per_pixel
            checks[f]=digest(path)
        record={'frame':n,'sha256':checks,'metadata_sha256':digest(p/'info.json')}
        if manifest:
            entry=manifest[n-first].split()
            assert int(entry[0])==n
            record.update(jitter=list(map(float,entry[1:3])),reset=int(entry[3]))
        records.append(record)
    return {'kind':kind,'dimensions':[w,h],'samples':info['taa_samples'],'shadow_overflows':0,'frames':records}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('root',type=Path);parser.add_argument('dest',type=Path)
    args=parser.parse_args();root=args.root
    root_scene=Path('/data/r10render/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV')
    blends={'A3':root.parent/'in/A3-look4.blend','CLASH':root_scene/'look4-4k/scenes/CLASH-look4.blend',
            'SEG2-dust':root_scene/'dlss-test/scenes/SEG2-look5-dust.blend'}
    sources={name:digest(path) for name,path in blends.items()}
    report={'frame_rate_hz':30,'source_blends_sha256':sources,'shots':{}}
    for shot,first,last,source in [('A3',35,50,'A3'),('CLASH',598,613,'CLASH'),('SEG2-dust',742,753,'SEG2-dust'),
                                  ('A3-quality',35,42,'A3'),('A3-dlaa',35,42,'A3'),('A3-64-dlaa',35,42,'A3')]:
        out={'source_scene':source,'input':sequence(root,shot,'in_sequence',first,last)}
        if source==shot:out['native_reference']=sequence(root,shot,'reference',first,last)
        else:out['native_reference']={'source_shot':source,'frames':[first,last]}
        report['shots'][shot]=out
    args.dest.write_text(json.dumps(report,indent=1)+'\n')
    print('VERIFIED',[(k,len(v['input']['frames'])) for k,v in report['shots'].items()],flush=True)


if __name__=='__main__':
    main()
