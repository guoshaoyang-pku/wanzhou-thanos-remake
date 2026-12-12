"""Extract closed-GOP review clips with the original sound at exact sample boundaries."""
from pathlib import Path
import os
import pipeline as p


def extract(source, output, start, end):
    frame_count = end - start
    samples = frame_count * 800
    output.parent.mkdir(exist_ok=True, parents=True)
    temp = output.with_name(f'.{output.stem}-{os.getpid()}.tmp.mp4')
    # The first overlapping AAC access unit carries an edit-list priming skip.
    # Trim the final packet's duration to the last video sample, preserving payload bytes.
    p.call(['ffmpeg', '-v', 'error', '-xerror', '-y', '-ss', f'{start/60:.9f}',
            '-i', str(source), '-t', f'{frame_count/60:.9f}', '-map', '0:v:0', '-map', '0:a:0',
            '-c', 'copy', '-bsf:a', f"setts=duration='min(DURATION,{samples}-PTS)'",
            '-tag:v', 'hvc1', '-movie_timescale', '48000', '-video_track_timescale', '15360',
            '-movflags', '+faststart', str(temp)])
    video = p.packets(temp, 'v:0')
    expected = p.packets(source, 'v:0')[start:end]
    assert len(video) == len(expected) == frame_count
    assert 'K' in expected[0]['flags']
    for i, (actual, ref) in enumerate(zip(video, expected)):
        assert all(actual[field] == ref[field] for field in ('data_hash', 'flags', 'duration'))
        assert actual['pts'] == actual['dts'] == i*256

    audio = p.packets(temp, 'a:0')
    original = p.packets(source, 'a:0')
    start_pts = audio[0]['pts'] + start*800
    offset = next(i for i, packet in enumerate(original) if packet['pts'] == start_pts)
    reference = original[offset:offset+len(audio)]
    assert len(audio) == len(reference)
    for actual, ref in zip(audio, reference):
        assert actual['data_hash'] == ref['data_hash']
        assert actual['pts'] == actual['dts'] == ref['pts'] - start*800
    assert audio[-1]['pts'] + audio[-1]['duration'] == samples
    summary = dict(path=str(output), sha256=p.sha(temp), source_ranges_60fps=[[start,end]],
                   frames=frame_count, verified_video_packets=frame_count, audio_packets=len(audio),
                   audio_duration_samples=samples, original_audio_packet_start=offset)
    temp.replace(output)
    return summary


def deliver_contexts(delivery):
    receipt = p.read(delivery)
    source = Path(receipt['path'])
    assert p.sha(source) == receipt['sha256']
    folder = p.R10/'review/qa/look11/production'
    plan=p.read(delivery.parent/'config/assembly.json')
    # Every local shot link uses the final physical carrier, including adjoining edits.
    shot_names={'SEG2-1486':'landing','SEG3-2770':'brace','SEG3-2958':'pivot',
                'SEG4-4356':'recoil','SEG5-5072':'launch','SEG5-5210':'press','SEG5-5370':'fall'}
    contexts=[]
    for ident in plan['passes']:
        name=shot_names['-'.join(ident.split('-')[:2])]
        row_plan=p.read(p.HERE/'passes'/ident/'config/pass.json')
        affected={row['chunk'] for row in row_plan['jobs'].values()}
        rows=[plan['jobs'][key] for key in affected]
        contexts.append((name,min(row['timeline_first'] for row in rows),
                         max(row['timeline_last'] for row in rows)+1))
    for name,start,end in contexts:
        proof = extract(source,folder/(name+'-4K60.mp4'),start,end)
        p.write(delivery.parent/(name+'-context.json'),dict(master=receipt['sha256'],**proof))
        print('FINAL_CONTEXT',name,proof['sha256'],flush=True)


if __name__ == '__main__':
    import sys
    deliver_contexts(Path(sys.argv[1]))
