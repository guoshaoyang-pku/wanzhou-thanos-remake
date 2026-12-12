"""Render the Wanzhou material revision from the archived look2 farm packs."""
import argparse
import concurrent.futures as futures
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

TOOLS = Path(__file__).resolve().parent
CLOUD = TOOLS.parent
ROLLOUT = CLOUD.parent
R10 = ROLLOUT.parents[2]
REMOTE = "/data/r10render"
REMOTE_CLOUD = REMOTE + "/proj/Ideas/wanzhou-thanos-remake/r10/ws/LOOKDEV/rollout/cloud"
ORDER = "A1 A2 A3 A4 SEG1 CLASH SEG2 SHIELD SEG3 SEG4 SEG5 SEG6".split()
CHANGED = [t for t in ORDER if t not in {"A1", "A4"}]
HOSTS = [line.split()[0] for line in (CLOUD / 'hosts.txt').read_text().splitlines() if line and not line.startswith('#')]
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=3"]
ENCODER = "e7e7fb30477f717e6f55f9180a70386c62677ef8a4d4d1a5d948f4098aa3eb99"


def call(args, **kw):
    return subprocess.run(args, check=True, text=True, capture_output=True, **kw).stdout.strip()


def remote(host, cmd, timeout=90):
    return call([*SSH, host, cmd], timeout=timeout)


def digest(path):
    with path.open('rb') as f:
        value = hashlib.sha256()
        for block in iter(lambda: f.read(1 << 20), b''):
            value.update(block)
    return value.hexdigest()


def frame_count(path):
    return int(call(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=nb_frames', '-of', 'csv=p=0', path]))


def frame_range(tag):
    return list(map(int, (CLOUD / 'pack' / (tag + '.range')).read_text().split()))


def chunk_name(tag, first, last):
    return f'{tag}_{first}_{last}'


def changed_segments(run):
    return ORDER if run.startswith('look4') else CHANGED


def configure(run, work):
    config = work / 'config'
    config.mkdir(exist_ok=True)
    files = [R10 / 'src/wanzhou_highlights.py', TOOLS / 'on_gpu.sh', TOOLS / 'render_job.sh',
             *[ROLLOUT / f'{tag}_look.json' for tag in changed_segments(run)]]
    if run.startswith('look4'):
        files += [R10 / 'src' / name for name in ('wanzhou_revision.py', 'wanzhou_edges.py',
                  'wanzhou_readpaper.py', 'wanzhou_camera.py')]
        files.append(ROLLOUT / 'src/save_review_scene.py')
        files += [CLOUD / 'A1.mp4', CLOUD / 'A4.mp4']
    inputs = {str(f): digest(f) for f in files}
    packs = [f'pack/{tag}.blend' for tag in changed_segments(run)] + ['src/render_chunk.py']
    pack_hashes = {f: digest(CLOUD / f) for f in packs}
    deps = {p for tag in changed_segments(run) for p in (CLOUD / 'pack' / (tag + '.deps')).read_text().splitlines() if p}
    workdir = R10.parents[2]
    linked = {str(Path(p).relative_to(workdir)): digest(Path(p)) for p in deps}
    manifest = {'files': inputs, 'packs': pack_hashes, 'libraries': linked, 'encoder': ENCODER}
    manifest_path = work / 'manifest.json'
    if manifest_path.exists() and json.loads(manifest_path.read_text()) != manifest:
        raise ValueError('Run already holds a different source revision. Use a fresh run name.')
    manifest_path.write_text(json.dumps(manifest, indent=2))
    for f in files:
        shutil.copy2(f, config / f.name)
    checks = [f'{v}  {REMOTE_CLOUD}/{k}' for k, v in pack_hashes.items()]
    checks += [f'{v}  {REMOTE}/proj/{k}' for k, v in linked.items()]
    checks += [f'{ENCODER}  {REMOTE}/look3/tools/ffmpeg']
    checks += [f'{inputs[str(f)]}  {f.name}' for f in files]
    (config / 'hashes.txt').write_text('\n'.join(checks) + '\n')

    def sync(h):
        dest = f'{REMOTE}/look3/{run}/config'
        remote(h, f'mkdir -p {dest}')
        rsync = ['rsync', '-a', '-e', ' '.join(SSH)]
        args = [str(config) + '/', f'{h}:{dest}/']
        call([*rsync, '-ni', *args], timeout=100)
        call([*rsync, *args], timeout=100)
        remote(h, f'cd {dest} && sha256sum -c hashes.txt >/dev/null')
        return h

    with futures.ThreadPoolExecutor(max_workers=len(HOSTS)) as pool:
        return list(pool.map(sync, HOSTS))


def jobs(size, run='look3'):
    by_tag = {}
    for tag in changed_segments(run):
        a, b = frame_range(tag)
        # The linked father closeup in SEG6 is much slower than the battle shots.
        step = min(8, size) if run.startswith('look4') and tag == 'SEG6' else size
        if run.startswith('look4') and tag in {'A1', 'A4'}:
            # Each is a single source clip. The worker verifies that the new camera,
            # cast and material layers made no edits before reusing its packets.
            step = b - a + 1
        by_tag[tag] = [(tag, x, min(x + step - 1, b)) for x in range(a, b + 1, step)]
    # Expensive scenes go first. Interleave to distribute each scene across the available hosts.
    order = 'SEG6 SEG4 SEG3 SEG5 SHIELD CLASH SEG2 SEG1 A3 A2'.split()
    if run.startswith('look4'):
        # Put the expensive tail first so the other segments absorb stragglers.
        tail = by_tag['SEG6']
        return tail[::-1] + [by_tag[t][i] for i in range(max(map(len, by_tag.values())))
                              for t in order[1:] + ['A1','A4'] if i < len(by_tag[t])]
    return [by_tag[t][i] for i in range(max(map(len, by_tag.values()))) for t in order if i < len(by_tag[t])]


def assemble(run, work, size):
    baseline = 'look3' if run.startswith('look4') else 'look2'
    old = R10 / 'review' / f'R10-full-{baseline}-1080p.mp4'
    tail = work / 'white-tail.mp4'
    call(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'color=c=white:s=1920x1080:r=30',
          '-frames:v', '60', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-threads', '2', '-crf', '15', '-video_track_timescale', '15360', tail])
    sequence = []
    for tag in ORDER:
        if tag not in changed_segments(run):
            sequence.append((CLOUD / (tag + '.mp4'), frame_count(CLOUD / (tag + '.mp4'))))
        else:
            for j in sorted((j for j in jobs(size, run) if j[0] == tag), key=lambda j: j[1]):
                sequence.append((work / 'chunks' / (chunk_name(*j) + '.mp4'), j[2] - j[1] + 1))
    sequence.append((tail, 60))
    assert sum(n for _, n in sequence) == frame_count(old)
    index = work / 'concat.txt'
    # concat's clock is integer microseconds. Round cumulative cut times first to avoid
    # accumulating fractions of a microsecond at every 30 fps chunk boundary.
    lines = []
    frames, start_us = 0, 0
    for path, count in sequence:
        frames += count
        end_us = (frames * 1_000_000 + 15) // 30
        duration = end_us - start_us
        lines.append(f"file '{path}'\nduration {duration // 1_000_000}.{duration % 1_000_000:06d}\n")
        start_us = end_us
    index.write_text(''.join(lines))
    out = R10 / 'review' / f'R10-full-{run}-1080p.mp4'
    tmp = work / 'final.tmp.mp4'
    call(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', index, '-i', old,
          '-map', '0:v', '-map', '1:a', '-c', 'copy', '-movflags', '+faststart', '-video_track_timescale', '15360', tmp])
    meta = json.loads(call(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', tmp]))
    v = next(x for x in meta['streams'] if x['codec_type'] == 'video')
    ticks = [int(x) for x in call(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'packet=pts', '-of', 'csv=p=0', tmp]).splitlines()]
    assert int(v['nb_frames']) == 3442 and v['width'] == 1920 and v['height'] == 1080
    assert sorted(ticks) == list(range(0, 3442 * 512, 512))
    def audio_hash(p):
        return call(['ffmpeg', '-v', 'error', '-i', p, '-map', '0:a', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-'])
    def last_frame(p):
        return call(['ffmpeg', '-v', 'error', '-sseof', '-0.09', '-threads', '1', '-i', p, '-map', '0:v', '-an', '-f', 'framemd5', '-']).splitlines()[-1].split(',')[-1].strip()
    assert audio_hash(tmp) == audio_hash(old) and last_frame(tmp) == last_frame(old)
    if out.exists() and digest(out) != digest(tmp):
        raise RuntimeError(f'Output exists with different contents: {out}')
    tmp.replace(out)
    print('FINISHED', out, audio_hash(out), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    parser.add_argument('--chunk', type=int, default=28)
    parser.add_argument('--assemble-only', action='store_true')
    args = parser.parse_args()
    if not re.fullmatch('look[34][a-z0-9-]*', args.run) or args.chunk < 1:
        parser.error('Use a new look3- or look4-prefixed run and positive chunk size')
    work = CLOUD / 'out' / args.run
    work.mkdir(exist_ok=True)
    if not args.assemble_only:
        from supervise import run_farm

        configure(args.run, work)
        run_farm(args.run, work, args.chunk)
    assemble(args.run, work, args.chunk)
