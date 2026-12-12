"""Collect proof of the GPU feature, frame resets, input scene and output files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import socket
import statistics
import subprocess


def digest(path):
    with path.open('rb') as fp:
        h = hashlib.sha256()
        for block in iter(lambda: fp.read(1024*1024), b''):
            h.update(block)
        return h.hexdigest()


def get_run(root, shot, method):
    name = f'{shot}-{method}'
    log = (root/'runs'/f'{name}.log').read_text()
    plugin = (root/'runs'/name/'nvngx.log').read_text()
    version = re.search(r'feature dlss snippet: .*? version: ([.\d]+)', plugin).group(1)
    n, secs = re.search(r'RUN_DONE frames=(\d+) seconds=([.\d]+)', log).groups()
    frames = [dict(frame=int(f), jx=float(x), jy=float(y), reset=int(r))
              for f, x, y, r in re.findall(r'FRAME_DONE (\d+).*?jitter=([-.\de+]+),([-.\de+]+) reset=(\d+)', log)]
    evaluations = re.findall(r'^Evaluate DLSS SR = 0x1$', log, re.M)
    assert len(frames) == len(evaluations) == int(n) and 'DLSS SR available=1' in log
    assert 'Create DLSS SR = 0x1' in log and 'shutdown = 0x1' in log
    width, height = map(int, re.search(r'NGX dimensions \d+x\d+ -> (\d+)x(\d+)', log).groups())
    files = sorted((root/'runs'/name).glob('*.rgba32f'))
    assert [int(p.stem) for p in files] == [row['frame'] for row in frames]
    assert all(p.stat().st_size == width*height*16 for p in files)
    return dict(sdk_plugin=version, selected_pci=re.search(r'Selected PCI ([\w:.]+)', log).group(1),
                dimensions=re.search(r'NGX dimensions (.*)', log).group(1), evaluated=int(n),
                seconds_with_io=float(secs), successful_gpu_readbacks=len(files), frames=frames)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('root', type=Path)
    p.add_argument('shots', nargs='+')
    args = p.parse_args()
    root = args.root
    records = {tag: {m: get_run(root, tag, m) for m in ('direct','mid','double')} for tag in args.shots}
    for method in ('quality', 'dlaa', 'dlaa64'):
        candidate = root/f'runs/A3-{method}.log'
        if candidate.exists() and 'shutdown = 0x1' in candidate.read_text():
            records['A3'][method] = get_run(root, 'A3', method)
    input_time = {}
    for key, relative in [('native_4k_64', 'A3/reference'), ('720p_1', 'A3/in_sequence'),
                          ('1440p_1', 'A3-quality/in_sequence'), ('4k_1', 'A3-dlaa/in_sequence'),
                          ('4k_64_aux', 'A3-64-dlaa/in_sequence')]:
        log = root/'inputs1024'/f'{relative}.log'
        if log.exists() and log.with_suffix('.ok').exists():
            matches = re.findall(r'^Time: (\d+):([\d.]+) \(Saving:', log.read_text(), re.M)
            times = [60*float(m)+float(s) for m, s in matches]
            if times:
                input_time[key] = dict(frames=len(times), median_seconds=statistics.median(times),
                                       min_seconds=min(times), max_seconds=max(times))
    media = {p.name: dict(size=p.stat().st_size, sha256=digest(p)) for p in (root/'delivery').glob('*.mp4')}
    report = dict(host=socket.gethostname(), sdk_commit=(root/'sdk/upstream-revision').read_text().strip(),
                  driver=subprocess.check_output(['nvidia-smi','--query-gpu=name,driver_version','--format=csv,noheader'],
                                                 text=True).splitlines()[0],
                  sr_binary_sha256=digest(root/'bin/ngx_sr'), sr_source_sha256=digest(root/'code/ngx_sr-prior.cpp'),
                  dlaa_binary_sha256=digest(root/'bin/ngx_sr-dlaa'), dlaa_source_sha256=digest(root/'code/ngx_sr.cpp'),
                  plugin_sha256=digest(root/'sdk/lib/libnvidia-ngx-dlss.so'), runs=records, media=media,
                  blender_export_including_exr_save_seconds=input_time)
    (root/'delivery/ngx-receipt.json').write_text(json.dumps(report, indent=2)+'\n')


if __name__ == '__main__':
    main()
