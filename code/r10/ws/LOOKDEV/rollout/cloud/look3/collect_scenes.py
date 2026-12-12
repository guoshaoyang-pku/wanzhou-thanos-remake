"""Fetch native review scenes from their producer and check reopening at the local project path."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import shlex
import subprocess
import time

import produce as farm


def inventory(host, run):
    directory = farm.REMOTE_CLOUD + f'/../../{run}/scenes'
    query = f'cd {directory} 2>/dev/null && for f in *-{run}.blend; do test -f "$f" && echo "$f"; done; true'
    try:
        return set(farm.remote(host, query, timeout=18).splitlines())
    except (OSError, subprocess.SubprocessError):
        return set()


def fetch(scene, remote_dir, host, work, destination):
    remote = f'{remote_dir}/{scene}'
    source_sha = farm.remote(host, 'sha256sum ' + shlex.quote(remote), timeout=60).split()[0]
    target = destination / scene
    if not target.exists():
        tmp = work / (scene + '.partial')
        args = ['rsync', '-a', '-e', ' '.join(farm.SSH)]
        incoming = [f'{host}:{remote}', str(tmp)]
        farm.call([*args, '-ni', *incoming], timeout=90)
        farm.call([*args, *incoming], timeout=180)
        if farm.digest(tmp) != source_sha:
            raise ValueError(f'Scene checksum mismatch: {scene} on {host}')
        tmp.replace(target)
    if farm.digest(target) != source_sha:
        raise ValueError(f'Locally saved {scene} differs from {host}')
    return {'host': host, 'sha256': source_sha, 'bytes': target.stat().st_size}


def collect(run):
    dest = farm.ROLLOUT.parent / run / 'scenes'
    dest.mkdir(parents=True, exist_ok=True)
    work = farm.CLOUD / 'out' / run
    work.mkdir(parents=True, exist_ok=True)
    receipt = work / 'native-scenes.json'
    records = json.loads(receipt.read_text()) if receipt.exists() else {}
    required = {f'{tag}-{run}.blend' for tag in farm.changed_segments(run)}
    remote_dir = farm.REMOTE_CLOUD + f'/../../{run}/scenes'
    while required - records.keys():
        with ThreadPoolExecutor(max_workers=len(farm.HOSTS)) as pool:
            inventories = dict(zip(farm.HOSTS, pool.map(lambda h: inventory(h, run), farm.HOSTS)))
        for filename in sorted(required - records.keys()):
            for host, files in inventories.items():
                if filename not in files:
                    continue
                try:
                    records[filename] = fetch(filename, remote_dir, host, work, dest)
                except (OSError, subprocess.SubprocessError) as exc:
                    print('SCENE_FETCH_RETRY', host, filename, repr(exc), flush=True)
                    continue
                receipt.write_text(json.dumps(records, indent=2) + '\n')
                print('RECEIVED', filename, host, flush=True)
                break
        if required - records.keys():
            time.sleep(15)
    check = farm.CLOUD / 'src/check_blend.py'
    blender = (Path.home() / 'Desktop/workdir/video-replica-BV1cQCMzXET6/toolchain/'
               'Blender.app/Contents/MacOS/Blender')
    probe = """import bpy, json
s = bpy.context.scene
assert (s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage, s.eevee.taa_render_samples) == (1920,1080,100,64)
libs = {l.name: bpy.path.abspath(l.filepath,library=l.parent) for l in bpy.data.libraries}
print('NATIVE_OK', json.dumps({'libs': libs, 'range': [s.frame_start,s.frame_end], 'frame': s.frame_current, 'camera': s.camera.name},ensure_ascii=False))
"""
    for tag in farm.changed_segments(run):
        filename = f'{tag}-{run}.blend'
        native = farm.call([blender, '-b', str(dest / filename), '-t', '2', '--disable-autoexec',
                            '--python-exit-code', '1', '--python', check, '--python-expr', probe], timeout=100)
        if 'CHECK_OK []' not in native:
            raise ValueError(f'Asset validation failed for {filename}: {native[-1400:]}')
        detail = next(json.loads(line[10:]) for line in native.splitlines() if line.startswith('NATIVE_OK '))
        records[filename]['reopened'] = detail
        receipt.write_text(json.dumps(records, indent=2) + '\n')
        print('REOPENED', filename, flush=True)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    run = parser.parse_args().run
    if not re.fullmatch('look4[a-z0-9-]*', run):
        parser.error('Invalid look4 run name')
    print('SCENES_OK', collect(run))
