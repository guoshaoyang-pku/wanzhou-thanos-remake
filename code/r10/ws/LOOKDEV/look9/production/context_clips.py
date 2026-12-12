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
    folder = p.R10/'review/qa/look9/production'
    for name,start,end in [('clash',5340,5628),('grounded-hold',5596,5788),
                          ('silent-reaction',6066,6174)]:
        proof = extract(source,folder/(name+'-4K60.mp4'),start,end)
        p.write(delivery.parent/(name+'-context.json'),dict(master=receipt['sha256'],**proof))
        print('FINAL_CONTEXT',name,proof['sha256'],flush=True)


if __name__ == '__main__':
    import sys
    deliver_contexts(Path(sys.argv[1]))
