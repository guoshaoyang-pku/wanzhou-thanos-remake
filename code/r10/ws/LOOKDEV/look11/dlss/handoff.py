"""Wait for the signed, decoded Look11 native master before opening any GPU job."""
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time
from plan import HERE,OLD,R10,intervals,load_json,sha,packet_rows
from launch import ROOT,ssh,distribute

approved=[[1486,1522],[2770,2866],[2958,3028],[4356,4462],[5072,5092],[5210,5370],[5370,5598]]
def ticks(group):return {i for a,b in group for i in range(a,b)}
expected=ticks(approved)
assert len(expected)==716
def probe(host,source):
    out=ssh(host,'hostname; id -un; pwd; findmnt -T /data/r10render; df -hT /data/r10render /dev/shm; sha256sum /data/r10render/look10/dlss/code/stream; nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits',True).stdout
    print(host,out,flush=True)
    cards=[]
    for line in out.splitlines():
        values=[x.strip() for x in line.split(',')]
        if len(values)==3 and all(x.isdigit() for x in values):
            gpu,mem,util=map(int,values)
            if mem<256 and util<10:cards.append(gpu)
    return cards
def approved_kick(record, assembly_dir):
    for ident, digest in record['passes'].items():
        if not ident.startswith('SEG5-5210-5369-'):
            continue
        config = assembly_dir.parent/'passes'/ident/'config'
        path = config/'pass.json'
        spec = load_json(path)
        if spec['patch'] != 'kick.py':
            continue
        assert digest == sha(path)
        assert (spec['start'],spec['end']) == (5210,5369)
        files = {name:sha(HERE.parent/'pulse'/name) for name in ('kick.py','kick.json','teeth.py')}
        for name, signature in files.items():
            assert spec['assets'][name] == signature == sha(config/'assets'/name)
        return {'pass':ident, 'pass_sha256':digest,'assets':files}
    return None

def main():
    native=R10/'review/R10-full-look11-4K60-HEVC.mp4'
    production=HERE.parent/'production/assemblies'
    while True:
        proofs=sorted(production.glob('*/delivery.json'),key=lambda f:f.stat().st_mtime,reverse=True)
        if native.is_file() and proofs:
            for proof in proofs:
                record = load_json(proof)
                kick = approved_kick(record, production) if Path(record['path']) == native else None
                if kick:
                    break
            if kick:
                break
        time.sleep(8)
    j=record;qa=j['qa']
    assert ticks(qa['native_60hz'])==expected and qa['native_rendered_frames']==716
    assert qa['remote_decode']['frames']==6884 and qa['distribution']['sha256']==j['sha256'] and sha(native)==j['sha256']
    assert qa['audio']=='d107f1cf213ffc3ac2d37ce016a7e479df95647db5e9462a14bdc7f33510fb48'
    assert '5090dv22' in qa['distribution']['hosts']
    remote=qa['distribution']['path']
    cfg=dict(local_source=str(native),remote_source=remote,sha256=j['sha256'],native_delivery_sha256=sha(proof),kick=kick,approved_ranges=approved,native_encoding_ranges=qa['compression_60hz'])
    print('Native delivery verified',j['sha256'],qa['native_60hz'],flush=True)
    source10=R10/'review/R10-full-look10-4K60-HEVC.mp4'
    before,after=map(packet_rows,(source10,native))
    delta={i for i,(p,q) in enumerate(zip(before,after)) if p['data_hash']!=q['data_hash']}
    assert delta==ticks(qa['different_packets_60hz']) and delta<=ticks(qa['compression_60hz'])
    tails=[]
    for _,b in intervals(delta):
        if b<6884 and 'K' not in after[b]['flags']:
            stop=next((i for i in range(b+1,6884) if 'K' in after[i]['flags']),6884)
            tails.append([b,stop])
    if tails:
        old=load_json(OLD/'revision/source.json')
        out=ROOT+'/source-pixels-'+j['sha256'][:12]+'.json'
        cmd=['/data/env/fp4/bin/python',ROOT+'/code/check_source_pixels.py',old['remote_path'],remote,json.dumps(tails),out]
        ssh('5090dv22','OPENBLAS_NUM_THREADS=1 nice -n 17 '+shlex.join(cmd))
        proof=HERE/'source-pixels.json'
        subprocess.run(['rsync','-a','5090dv22:'+out,str(proof)],check=True)
        cfg['decoded_changes']=str(proof)
    src=HERE/'source.json';src.write_text(json.dumps(cfg,indent=1))
    subprocess.run([sys.executable,str(HERE/'plan.py'),str(src)],check=True)
    cards22=probe('5090dv22',remote);cards23=probe('5090dv23',remote)
    assert ssh('5090dv22','sha256sum '+shlex.quote(remote),True).stdout.split()[0]==j['sha256']
    extra=[]
    if len(cards22)<8 and cards23:
        target=ROOT+'/sources/'+j['sha256']+'.mp4'
        ssh('5090dv23','mkdir -p '+ROOT+'/sources')
        distribute('5090dv23',native,target)
        assert ssh('5090dv23','sha256sum '+shlex.quote(target),True).stdout.split()[0]==j['sha256']
        extra=['--dv23',*map(str,cards23[:4]),'--source23',target]
    # Selected devices still pass the project flock and a second idle check.
    picks=list(map(str,cards22 or list(range(8))))
    subprocess.run([sys.executable,'-u',str(HERE/'launch.py'),'--dv22',*picks,*extra],check=True)
if __name__=='__main__':main()
