"""Verify the authored sword shot on the host that produced each native image."""
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

def digest(path):
    h = sha256()
    with path.open('rb') as reader:
        for block in iter(lambda: reader.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()

def verify(path):
    with path.open('rb') as f:
        header = f.read(29)
        f.seek(-12, 2)
        tail = f.read()
    assert header[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>IIBB',header[16:26]) == (3840,2160,16,2)
    assert tail[4:8] == b'IEND'
    return digest(path)

def inspect(ledger_row, host):
    shot = Path(__file__).resolve().parent
    src = Path(ledger_row['remote_png']).parent.parent
    native = (src/'native.ok').read_text()
    assert ledger_row['source_evidence'] == 'signed_stage_unchanged_through_first_png'
    assert digest(src/'chunk.mp4') == ledger_row['chunk_sha256']
    log = (src/'blender.log').read_text()
    cfg = json.loads(next(s[18:] for s in native.splitlines() if s.startswith('NATIVE_UHD_CONFIG ')))
    assert cfg['resolution'] == [3840,2160] and cfg['samples'] == 64 and cfg['png_bits'] == 16
    assert cfg['pool_mib'] == 1024 and 'Shadow buffer full' not in log
    assert digest(Path(ledger_row['source_catalog'])) == ledger_row['source_sha256']
    frames = {}
    for frame in range(max(955,ledger_row['first']), min(989,ledger_row['last'])+1):
        tick = 2*frame
        p = shot/'frames'/f'f_{tick:05d}.png'
        assert os.path.samefile(p,src/'frames'/f'f_{frame:04d}.png')
        frames[tick] = dict(host=host,time=frame,camera='B00',sha256=verify(p),source='native 4K archive',chunk_sha256=ledger_row['chunk_sha256'])
    for receipt in shot.glob('odd-*-*.json'):
        a,b=map(int,receipt.stem.split('-')[1:])
        r=json.loads(receipt.read_text())
        assert r['source']==ledger_row['source_sha256'] and r['samples']==64 and r['size']==[3840,2160]
        log=(shot/f'render-{a}-{b}.log').read_text()
        assert 'Shadow buffer full' not in log and 'HERO_SHOT_OK' in log
        for key, item in r['frames'].items():
            tick=int(key)
            assert item['time']==tick/2 and item['camera']=='B00'
            frames[tick]=dict(host=host,**item,sha256=verify(shot/'frames'/f'f_{tick:05d}.png'),source='60 Hz half exposure')
    expected=range(2*max(955,ledger_row['first']),2*min(989,ledger_row['last'])+2)
    assert set(frames)==set(expected)
    return frames
if __name__=='__main__':
    print(json.dumps(inspect(json.loads(sys.argv[1]),sys.argv[2])))
