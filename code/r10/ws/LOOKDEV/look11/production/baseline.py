"""Resolve the signed Look10 packet pieces and the ordered Blender layers behind them."""
import fcntl
import hashlib
import importlib.util
import json
import os
from functools import lru_cache
from pathlib import Path
import shlex


HERE = Path(__file__).resolve().parent
LOOKDEV = HERE.parents[1]
ASSEMBLY = 'e9eef7cc96be2e6b'


def pass_config(ident):
    for version in ('look11', 'look10', 'look9', 'look8', 'look7'):
        folder = LOOKDEV / version / 'production/passes' / ident
        cfg = folder / 'config/pass.json'
        if cfg.is_file():
            receipt = json.loads((folder / 'verified.json').read_text())
            assert receipt['ident'] == ident
            assert hashlib.sha256(cfg.read_bytes()).hexdigest() == receipt['recipe']
            return cfg.parent
    raise FileNotFoundError(ident)


@lru_cache(maxsize=None)
def _inherited_at(ident):
    settings = {}
    recipe = json.loads((pass_config(ident) / 'pass.json').read_text())
    for job in recipe['jobs'].values():
        settings.update(job['settings'])
    return settings


def layers_at(ident, tick):
    if not ident:
        return []
    setting = _inherited_at(ident)[str(tick)]
    previous = setting[3] if len(setting) > 3 else None
    if previous and '~' in previous:
        return [*previous.split('~'), ident]
    return [*layers_at(previous, tick), ident]


def catalog(p):
    def load(name, path):
        loader = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(module)
        return module

    previous = load('source_look10_catalog', p.PREVIOUS / 'baseline.py')
    prev = load('source_look10_pipeline', p.PREVIOUS / 'pipeline.py')
    scenes, rows = previous.catalog(prev)
    signed = p.PREVIOUS_DELIVERY
    manifest = signed / 'config/assembly.json'
    receipt = p.read(signed / 'delivery.json')
    assert signed.name == ASSEMBLY
    assert p.sha(p.MASTER) == receipt['sha256'] == p.MASTER_SHA
    assert p.sha(manifest) == receipt['recipe']
    plan = p.read(manifest)
    origins = {p.sha(cfg): cfg.parents[1].name for cfg in
               (p.PREVIOUS / 'assemblies').glob('*/config/assembly.json')}
    passes = {digest: ident for ident, digest in plan['passes'].items()}
    stitches = receipt['qa']['adjacent_preview_packets']
    for key, context in plan['jobs'].items():
        row = rows[key]
        assert row['prior'] == context['prior']
        folder = signed / 'chunks' / key
        native = p.read(folder / 'verified.json')
        path = prev.output_part(signed, key)
        source = f"{p.PREVIOUS_CLUSTER}/assemblies/{origins[native['recipe']]}/chunks/{key}"
        raw = folder / 'chunk.mp4'
        assert p.sha(raw) == native['sha256']
        expected = stitches[key]['sha256'] if key in stitches else native['sha256']
        assert p.sha(path) == expected
        prior = row['prior']
        for field in ('native_frames','donor_host','donor_frames'):
            prior.pop(field, None)
        prior.update(path=str(path), remote=source, sha256=expected)
        if path != raw:
            # The approved join uses two independently encoded closed GOPs.
            # Their exact signed compressed packets and original scene frames
            # live in distinct locations on the encoder node.
            prior['native_frames'] = source + '/frames'
            prior['remote'] = f"{p.CLUSTER}/baseline/{ASSEMBLY}/{key}"
        guards = set(row['inherited_guards'])
        row.setdefault('source_exposure', {})
        for tick, proof in context['replacements'].items():
            layers = layers_at(passes[proof['recipe']], tick)
            row['inherited'][tick] = '~'.join(layers)
            row['source_exposure'][tick] = {k:proof[k] for k in ('lighting', 'shadow_factor', 'sha256')}
            if proof['cut_guard']:
                guards.add(int(tick))
            else:
                guards.discard(int(tick))
        row['inherited_guards'] = sorted(guards)
    keyframes = [item['pts'] // 256 for item in p.packets(p.MASTER, 'v:0') if 'K' in item['flags']]
    for row in rows.values():
        row['intra'] = [tick-row['timeline_first']+row['first'] for tick in keyframes
                        if row['timeline_first'] <= tick <= row['timeline_last']]
        assert row['intra'][0] == row['first']
    for key,row in rows.items():
        prior=row['prior']
        relocation={'5090dv22':'5090dv24','5090dv23':'5090dv25'}
        if row['tag'] in {'SEG2','SEG3','SEG5'} and prior['host'] in relocation:
            prior['donor_host']=prior['host']
            prior['donor_frames']=prior.pop('native_frames',prior['remote']+'/frames')
            prior['host']=relocation[prior['host']]
            prior['remote']=f'{p.CLUSTER}/baseline/{ASSEMBLY}/{key}'
            prior['native_frames']=prior['remote']+'/frames'
    return scenes, rows


def stage_frames(p,row):
    folder=p.HERE/'donors'
    folder.mkdir(exist_ok=True)
    token=folder/f"{row['tag']}_{row['first']}_{row['last']}.lock"
    with token.open('a+') as file:
        fcntl.flock(file,fcntl.LOCK_EX)
        _stage_frames(p,row)


def _stage_frames(p, row):
    prior=row['prior']
    dest=prior['native_frames']
    src=prior['donor_frames']
    shared=f"/cfs/guoshaoyang/wanzhou-thanos-remake/r10/look11-transfer/baseline/{ASSEMBLY}"
    assert prior['host'] in ('5090dv24','5090dv25')
    files=[f'f_{tick:05d}.png' for tick in range(row['first'],row['last']+1)]
    name=f"{row['tag']}_{row['first']}_{row['last']}"
    folder=p.HERE/'donors';folder.mkdir(exist_ok=True)
    receipt=folder/(name+'.json')
    if receipt.is_file():
        frozen=p.read(receipt)
        assert (frozen['packet_sha'],frozen['donor_host'],frozen['donor_frames'])==(prior['sha256'],prior['donor_host'],src)
        digests=frozen['sha256']
    else:
        raw=p.remote(prior['donor_host'],shlex.join(['sha256sum',*[str(Path(src)/f) for f in files]]),capture_output=True,timeout=120).stdout
        digests={Path(line.split(maxsplit=1)[1]).name:line.split()[0] for line in raw.splitlines()}
        assert set(digests)==set(files)
        for tick,f in zip(range(row['first'],row['last']+1),files):
            signed=row.get('source_exposure',{}).get(str(tick),{})
            if signed.get('sha256'):assert signed['sha256']==digests[f]
        tmp=receipt.with_suffix(f'.{os.getpid()}.tmp')
        p.write(tmp,dict(packet_sha=prior['sha256'],donor_host=prior['donor_host'],donor_frames=src,sha256=digests))
        tmp.replace(receipt)
    fingerprints=[digests[name]+'  '+str(Path(dest)/name) for name in files]
    check=shlex.join(['printf','%s\n',*fingerprints])+' | sha256sum --check --quiet'
    if p.remote(prior['host'],'if '+check+' >/dev/null 2>&1; then echo ready; fi',capture_output=True).stdout.strip()=='ready':
        return
    archive=shared+f"/{row['tag']}_{row['first']}_{row['last']}-{os.getpid()}.tar"
    root=str(Path(shared).parents[2])
    for host in (prior['donor_host'],prior['host']):
        assert p.remote(host,shlex.join(['findmnt','-T',root,'-n','-o','FSTYPE']),
                        capture_output=True).stdout.strip() in ('nfs','nfs4')
    command=' && '.join([shlex.join(['mkdir','-p',shared]),
                         shlex.join(['tar','-chf',archive+'.part','-C',src,*files]),
                         shlex.join(['mv','-f',archive+'.part',archive])])
    p.remote(prior['donor_host'],command,timeout=600)
    populate='if ! '+check+' >/dev/null 2>&1; then '+shlex.join(['tar','-xf',archive,'-C',dest])+'; fi'
    p.remote(prior['host'],' && '.join([shlex.join(['mkdir','-p',dest]),
                    shlex.join(['flock',dest+'/.stage.lock','sh','-ec',populate]),check]),timeout=600)
    p.remote(prior['host'],shlex.join(['rm','-f',archive]))


def ensure_donors(p, edits):
    for row in edits.values():
        prior = row['prior']
        if 'native_frames' not in prior:
            continue
        host = prior['host']
        folder = prior['remote']
        if not folder.startswith(f'{p.CLUSTER}/baseline/{ASSEMBLY}/'):
            # Earlier signed packet donors were staged for the previous revision.
            # Only read them when the new sequence actually references one.
            assert p.remote(host, shlex.join(['sha256sum', folder+'/chunk.mp4']),
                            capture_output=True).stdout.split()[0] == prior['sha256']
            continue
        if 'donor_host' in prior:
            stage_frames(p,row)
        output = folder + '/chunk.mp4'
        p.remote(host, shlex.join(['test', '-d', prior['native_frames']]) + ' && ' +
                 shlex.join(['mkdir', '-p', folder]))
        p.sync(prior['path'], f'{host}:{output}')
        assert p.remote(host, shlex.join(['sha256sum', output]),
                        capture_output=True).stdout.split()[0] == prior['sha256']
