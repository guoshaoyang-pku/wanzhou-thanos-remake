"""Plan Look11 native DLAA history against the actual encoded bases in Look10."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'look10/dlss'
R10=HERE.parents[3]
def load_json(p):
    return json.loads(Path(p).read_text())
def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def intervals(indices):
    groups=[]
    for t in sorted(set(indices)):
        if groups and groups[-1][1]==t:groups[-1][1]+=1
        else:groups.append([t,t+1])
    return groups
def packet_rows(path):
    args=['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts,dts,duration,data_hash,flags','-show_data_hash','sha256','-of','json',str(path)]
    rows=json.loads(subprocess.check_output(args))['packets']
    assert len(rows)==6884
    assert all(p['pts']==p['dts']==i*256 and p['duration']==256 for i,p in enumerate(rows))
    return rows
def write_plan(ranges, parts, cuts):
    changed={t for a,b in ranges for t in range(a,b)}
    segments=[]
    for p in parts:
        lo,start,end=p['guide_start'],p['start'],p['end']
        original={'baseline_start':start,'baseline_end':end,'baseline_guide_start':lo}
        impacted=sorted(t for t in changed if lo<=t<end)
        first=max(start,impacted[0]) if impacted else end
        if first>start:
            segments.append({**original,'start':start,'end':first,'method':'copy' if first==end else 'copy_prefix'})
        if first<end:
            # All history consumed from lo is recomputed, even if its output prefix
            # remains byte-identical by copying the old compressed packets.
            segments.append({**original,'start':first,'end':end,'method':'NGX','guide_start':lo})
    cursor=0
    for s in segments:
        assert s['start']==cursor and s['end']>cursor
        assert not any(s['start']<c<s['end'] for c in cuts)
        cursor=s['end']
    assert cursor==6884
    computed={i for s in segments if s['method']=='NGX' for i in range(s['start'],s['end'])}
    assert changed<=computed
    return {'segments':segments,'changed_native_ticks':len(changed),'compute_native_ticks':len(computed),
            'dlaa_output_intervals':intervals(computed),'temporal_only_ticks':len(computed-changed),
            'reused_packets':cursor-len(computed)}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('spec',type=Path)
    args=ap.parse_args();cfg=load_json(args.spec)
    cuts=load_json(OLD/'cuts.json')
    old=load_json(OLD/'revision/receipts.json')
    native10=R10/'review/R10-full-look10-4K60-HEVC.mp4'
    native11=Path(cfg['local_source'])
    assert sha(native10)==old['input_sha256'] and sha(native11)==cfg['sha256']
    requested=cfg['approved_ranges']
    assert all(0<=a<b<=6884 for a,b in requested)
    authored={i for a,b in requested for i in range(a,b)}
    closed_gop=cfg.get('native_encoding_ranges',requested)
    authorized=authored|{i for a,b in closed_gop for i in range(a,b)}
    before,after=map(packet_rows,(native10,native11))
    delta={i for i,(a,b) in enumerate(zip(before,after)) if a['data_hash']!=b['data_hash']}
    assert delta and delta<=authorized,{'unexpected':intervals(delta-authorized)}
    # Hidden state in the source HEVC decoder only ends at the next closed
    # random-access picture. Detect any unchanged-payload tail that still needs
    # pixel verification instead of presuming an equal coded access unit is enough.
    boundary_risks=[]
    for a,b in intervals(delta):
        if b<6884 and 'K' not in after[b]['flags']:
            stop=next((i for i in range(b+1,6884) if 'K' in after[i]['flags']),6884)
            boundary_risks.append([b,stop])
    proof=cfg.get('decoded_changes')
    if boundary_risks:
        if not proof:raise RuntimeError(f'Run check_source_pixels.py for {boundary_risks} and record decoded_changes')
        decoded=load_json(proof)
        assert decoded['before_sha256']==old['input_sha256'] and decoded['after_sha256']==cfg['sha256']
        verified={i for a,b in decoded['inspected'] for i in range(a,b)}
        assert {i for a,b in boundary_risks for i in range(a,b)}<=verified
        delta.update(i for a,b in decoded['changed'] for i in range(a,b))
        assert delta<=authorized,{'decoded_delta_outside_approval':intervals(delta-authorized)}
    # The native editor may need to re-encode a few unchanged exposures to
    # resume the previous HEVC stream. Preserve prior DLAA there unless those
    # frames are causally downstream of an actual authored edit.
    plan=write_plan(requested,old['parts'],cuts['cuts'])
    plan.update(input_sha256=cfg['sha256'],remote_source=cfg['remote_source'],previous_native_sha256=old['input_sha256'],
                baseline_dlaa_sha256=old['master_sha256'],runner_sha256=old['runner_sha256'],
                approved_ranges=requested,native_encoding_ranges=closed_gop,source_effective_intervals=intervals(delta),native_outside_proven=6884-len(delta),
                actual_cuts=cuts['cuts'],kick=cfg['kick'],native_delivery_sha256=cfg['native_delivery_sha256'])
    (HERE/'plan.json').write_text(json.dumps(plan,indent=1))
    print('Look11 DLAA',len(delta),'changed native,',plan['compute_native_ticks'],'DLAA outputs,',plan['reused_packets'],'packets retained')
if __name__=='__main__':main()
