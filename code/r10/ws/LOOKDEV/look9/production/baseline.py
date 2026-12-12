"""Resolve the signed Look8 packet pieces and the ordered Blender layers behind them."""
import hashlib
import importlib.util
import json
from functools import lru_cache
from pathlib import Path
import shlex


HERE = Path(__file__).resolve().parent
LOOKDEV = HERE.parents[1]
ASSEMBLY = 'b564a869d04039f6'


def pass_config(ident):
    for version in ('look9', 'look8', 'look7'):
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
    return [*layers_at(previous, tick), ident]


def catalog(p):
    loader = importlib.util.spec_from_file_location('frozen_look8', p.PREVIOUS / 'pipeline.py')
    prev = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(prev)
    scenes, rows = prev.catalog()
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
        prior.update(path=str(path), remote=source, sha256=expected)
        if path != raw:
            # The approved join uses two independently encoded closed GOPs.
            # Their exact signed compressed packets and original scene frames
            # live in distinct locations on the encoder node.
            prior['native_frames'] = source + '/frames'
            prior['remote'] = f"{p.CLUSTER}/baseline/{ASSEMBLY}/{key}"
        guards = set(row['inherited_guards'])
        row['source_exposure'] = {}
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
    return scenes, rows


def ensure_donors(p, edits):
    for row in edits.values():
        prior = row['prior']
        if 'native_frames' not in prior:
            continue
        host = prior['host']
        folder = prior['remote']
        assert folder.startswith(f'{p.CLUSTER}/baseline/{ASSEMBLY}/')
        output = folder + '/chunk.mp4'
        p.remote(host, shlex.join(['test', '-d', prior['native_frames']]) + ' && ' +
                 shlex.join(['mkdir', '-p', folder]))
        p.sync(prior['path'], f'{host}:{output}')
        assert p.remote(host, shlex.join(['sha256sum', output]),
                        capture_output=True).stdout.split()[0] == prior['sha256']
