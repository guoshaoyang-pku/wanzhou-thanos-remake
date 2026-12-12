#!/usr/bin/env python3
"""Distribute EEVEE chunk renders over idle remote GPUs, fetch PNGs back, encode mp4s.

usage:
  dispatch.py --run full1080 SEG3 SEG4 SEG5 SEG6            # whole segments, chunked
  dispatch.py --run check --frames SEG1:332,400,486 ...     # explicit frame lists (spot checks)

Rules enforced (shared cluster): a card is used only if, over 3 samples 1 s apart, utilization < 10 %
and memory.used < 4096 MiB, and it is not already running one of our jobs. One Blender per card,
nice 19. Never touches other processes. Remote work dir: per-host root from hosts.txt only
(TMPDIR is pointed there too).
Re-running with the same --run resumes: frames already fetched locally are not rendered again.
"""
import argparse, json, os, shlex, subprocess, sys, time

C = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.expanduser('~/Desktop/workdir')
REL = os.path.relpath(C, ROOT)                                      # this dir, mirrored under <root>/proj/
HOSTS = {}                                                          # host -> (root, slow)
for line in open(f'{C}/hosts.txt'):
    if line.strip() and not line.startswith('#'):
        h, root, speed = line.split()[:3]
        HOSTS[h] = (root, speed == 'slow')
SSH = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15']
UTIL_MAX, MEM_MAX = 10, 4096


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


def ssh(h, cmd, timeout=60):
    for i in range(3):
        try:
            r = subprocess.run(SSH + [h, cmd], capture_output=True, text=True, timeout=timeout)
            if r.returncode != 255:
                return r
        except subprocess.TimeoutExpired:
            pass
        time.sleep(3 + 5 * i)
    return None


def seg_range(seg):
    a, b = open(f'{C}/pack/{seg}.range').read().split()
    return int(a), int(b)


def frames_of(spec):
    if '-' in spec:
        a, b = map(int, spec.split('-'))
        return list(range(a, b + 1))
    return [int(x) for x in spec.split(',')]


def local_dir(run, seg):
    return f'{C}/out/{run}/{seg}'


def have(run, seg, f):
    p = f'{local_dir(run, seg)}/f_{f:04d}.png'
    if not (os.path.exists(p) and os.path.getsize(p) > 1000):
        return False
    with open(p, 'rb') as fh:                     # complete PNG ends with the IEND chunk
        fh.seek(-12, 2)
        return b'IEND' in fh.read()


def gpu_status(h, mine):
    """-> list of idle GPU indices on host h (excluding cards running our jobs) + raw stats."""
    q = ('for i in 1 2 3; do nvidia-smi --query-gpu=index,utilization.gpu,memory.used '
         '--format=csv,noheader,nounits; sleep 1; done')
    r = ssh(h, q)
    if r is None or r.returncode:
        return None, None
    st = {}
    for line in r.stdout.strip().splitlines():
        i, u, m = [int(x) for x in line.split(',')]
        pu, pm = st.get(i, (0, 0))
        st[i] = (max(pu, u), max(pm, m))
    idle = [i for i, (u, m) in sorted(st.items()) if u < UTIL_MAX and m < MEM_MAX and i not in mine]
    return idle, st


def launch(h, g, run, job):
    seg, spec, jid = job['seg'], job['spec'], job['id']
    R = HOSTS[h][0]
    out = f'{R}/out/{run}/{seg}'
    lg = f'{R}/logs/{run}/{jid}'
    inner = (f'export TMPDIR={R}/tmp; mkdir -p $TMPDIR; cd {R}/proj/{REL} && CUDA_VISIBLE_DEVICES={g} nice -n 19 {R}/blender-4.5.17-linux-x64/blender -b pack/{seg}.blend --disable-autoexec -t 8 '
             f'--python src/render_chunk.py -- {out} 1920 1080 64 {spec} > {lg}.log 2>&1; echo $? > {lg}.exit')
    cmd = (f'mkdir -p {out} {R}/logs/{run}; rm -f {lg}.exit; '
           f'nohup setsid bash -c {shlex.quote(inner)} > /dev/null 2>&1 < /dev/null & echo $!')
    r = ssh(h, cmd)
    return r is not None and r.returncode == 0 and r.stdout.strip().isdigit()


def fetch(h, run, seg):
    os.makedirs(local_dir(run, seg), exist_ok=True)
    for i in range(4):                            # some hosts occasionally reset ssh connections
        r = subprocess.run(['rsync', '-a', '-e', ' '.join(SSH), f'{h}:{HOSTS[h][0]}/out/{run}/{seg}/',
                            local_dir(run, seg) + '/'], capture_output=True, text=True)
        if r.returncode in (0, 23):               # 23: remote dir absent (seg never rendered there)
            return
        time.sleep(5 + 5 * i)


def encode(run, seg):
    a, b = seg_range(seg)
    d = local_dir(run, seg)
    miss = [f for f in range(a, b + 1) if not have(run, seg, f)]
    if miss:
        log(f'ENCODE SKIP {seg}: {len(miss)} frames missing, e.g. {miss[:5]}')
        return False
    mp4 = f'{C}/{seg}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-start_number', str(a), '-i', f'{d}/f_%04d.png',
                    '-frames:v', str(b - a + 1), '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', mp4], check=True)
    log(f'ENCODED {mp4} ({b - a + 1} frames)')
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('segs', nargs='*')
    ap.add_argument('--run', default='full1080')
    ap.add_argument('--frames', action='append', default=[], help='SEG:f1,f2,... explicit frame list')
    ap.add_argument('--chunk', type=int, default=80)
    ap.add_argument('--hosts', default=' '.join(HOSTS))
    ap.add_argument('--slow-min', type=int, default=3, help='slow hosts only start a chunk while >= this many are pending')
    ap.add_argument('--poll', type=int, default=20)
    ap.add_argument('--no-encode', action='store_true')
    a = ap.parse_args()
    hosts = a.hosts.split()
    os.makedirs(f'{C}/out/{a.run}', exist_ok=True)
    jl = open(f'{C}/out/{a.run}/jobs.jsonl', 'a')

    allsegs = set(a.segs) | {fs.split(':')[0] for fs in a.frames}
    for h in hosts:                                   # resume: pull whatever is already rendered remotely
        for seg in allsegs:
            fetch(h, a.run, seg)
    jobs = []
    for seg in a.segs:
        s, e = seg_range(seg)
        todo = [f for f in range(s, e + 1) if not have(a.run, seg, f)]
        # contiguous runs of missing frames, cut into chunks
        i = 0
        while i < len(todo):
            j = i
            while j + 1 < len(todo) and todo[j + 1] == todo[j] + 1 and j + 1 - i < a.chunk:
                j += 1
            jobs.append(dict(seg=seg, spec=f'{todo[i]}-{todo[j]}'))
            i = j + 1
    for fs in a.frames:
        seg, lst = fs.split(':')
        todo = [f for f in map(int, lst.split(',')) if not have(a.run, seg, f)]
        for k in range(0, len(todo), a.chunk):
            jobs.append(dict(seg=seg, spec=','.join(map(str, todo[k:k + a.chunk]))))
    for k, j in enumerate(jobs):
        j.update(id=f"{j['seg']}_{k:03d}_{int(time.time())}", tries=0)
    segs_all = sorted({j['seg'] for j in jobs} | set(a.segs))
    log(f'{len(jobs)} jobs, {sum(len(frames_of(j["spec"])) for j in jobs)} frames, hosts={hosts}')

    pending, running, done, failed = list(jobs), {}, [], []   # running: (host,gpu) -> job
    t0 = time.time()
    while pending or running:
        for h in hosts:
            mine = {g for (hh, g) in running if hh == h}
            # completion check
            if mine:
                lgs = ' '.join(f"{HOSTS[h][0]}/logs/{a.run}/{running[(h, g)]['id']}.exit" for g in mine)
                r = ssh(h, f'for f in {lgs}; do [ -f $f ] && echo $f $(cat $f); done; true')
                if r is not None:
                    ex = {os.path.basename(l.split()[0])[:-5]: int(l.split()[1]) for l in r.stdout.split('\n') if l.strip()}
                    for g in list(mine):
                        j = running[(h, g)]
                        if j['id'] in ex:
                            del running[(h, g)]
                            j['end'] = time.time(); j['exit'] = ex[j['id']]
                            fetch(h, a.run, j['seg'])
                            miss = [f for f in frames_of(j['spec']) if not have(a.run, j['seg'], f)]
                            dt = j['end'] - j['start']
                            jl.write(json.dumps(dict(j, missing=len(miss), seconds=round(dt, 1))) + '\n'); jl.flush()
                            if j['exit'] == 0 and not miss:
                                done.append(j)
                                log(f"DONE {j['seg']} {j['spec']} on {h}:{g} {dt:.0f}s ({dt / len(frames_of(j['spec'])):.2f}s/f)  [{len(done)}/{len(jobs)}]")
                            else:
                                log(f"FAIL {j['seg']} {j['spec']} on {h}:{g} exit={j['exit']} missing={len(miss)}")
                                j['tries'] += 1
                                if j['tries'] < 3:
                                    j['id'] = j['id'].split('_r')[0] + f"_r{j['tries']}"
                                    pending.insert(0, j)
                                else:
                                    failed.append(j)
            if not pending or (HOSTS[h][1] and len(pending) < a.slow_min):
                continue
            mine = {g for (hh, g) in running if hh == h}
            idle, st = gpu_status(h, mine)
            if idle is None:
                log(f'{h}: unreachable, skip'); continue
            for g in idle:
                if not pending or (HOSTS[h][1] and len(pending) < a.slow_min):
                    break
                j = pending.pop(0)
                j['host'], j['gpu'], j['start'] = h, g, time.time()
                if launch(h, g, a.run, j):
                    running[(h, g)] = j
                    log(f"START {j['seg']} {j['spec']} on {h}:{g} (util/mem {st[g]})")
                else:
                    pending.insert(0, j); log(f'{h}:{g} launch failed')
        if pending or running:
            time.sleep(a.poll)
    log(f'all jobs finished in {time.time() - t0:.0f}s; done={len(done)} failed={len(failed)}')
    for h in hosts:                                   # final sweep
        for seg in segs_all:
            fetch(h, a.run, seg)
    if not a.no_encode:
        for seg in a.segs:
            encode(a.run, seg)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
