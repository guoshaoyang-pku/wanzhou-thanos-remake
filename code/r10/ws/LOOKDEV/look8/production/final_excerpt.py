"""Make the shared 89 s review clip from the signed full master, including both neighbouring actions."""
from pathlib import Path
import json
import subprocess
import pipeline as p

def extract(delivery,start=5340,end=5628,name='clash',receipt_name='clash-final-context'):
    receipt=p.read(delivery)
    source=Path(receipt['path'])
    assert p.sha(source)==receipt['sha256']
    folder=p.R10/'review/qa/look8'
    dest=folder/(name+'-4K60.mp4')
    tmp=delivery.parent/(receipt_name+'.tmp.mp4')
    p.call(['ffmpeg','-v','error','-xerror','-y','-i',str(source),'-ss',f'{start/60:.9f}',
            '-t',f'{(end-start)/60:.9f}','-map','0:v:0','-map','0:a:0','-c','copy','-tag:v','hvc1',
            '-video_track_timescale','15360','-movflags','+faststart',str(tmp)])
    expected=p.packets(source,'v:0')[start:end];actual=p.packets(tmp,'v:0')
    assert len(expected)==len(actual)==end-start
    for i,(a,b) in enumerate(zip(expected,actual)):
        assert (a['data_hash'],a['flags'],a['duration'])==(b['data_hash'],b['flags'],b['duration'])
        assert b['pts']==b['dts']==i*256
    audio=p.packets(tmp,'a:0')
    all_audio=p.packets(source,'a:0')
    start_packet=next(i for i,v in enumerate(all_audio) if v['data_hash']==audio[0]['data_hash'])
    assert [q['data_hash'] for q in all_audio[start_packet:start_packet+len(audio)]]==[q['data_hash'] for q in audio]
    summary=dict(start_tick=start,last_tick=end-1,frames=len(actual),audio_packets=len(audio),master=receipt['sha256'],
                 path=str(dest),sha256=p.sha(tmp))
    tmp.replace(dest)
    p.write(delivery.parent/(receipt_name+'.json'),summary)
    print('FINAL_CONTEXT',dest,summary['sha256'],flush=True)

if __name__=='__main__':
    import sys
    extract(Path(sys.argv[1]))
