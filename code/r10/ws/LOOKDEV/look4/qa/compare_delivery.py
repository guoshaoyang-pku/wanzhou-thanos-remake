"""Create the real-time review montage from the two delivered 30 fps R10 editions."""
from argparse import ArgumentParser
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory

FPS = 30
# Source movie frame ranges, zero-based and end-exclusive.
CUTS = [
    (172, 220, '衣领与发丝'),
    (597, 630, '枪剑接触'),
    (830, 955, '换角与转剑'),
    (1008, 1050, '盾牌受击'),
    (1501, 1555, '面部近景运镜'),
    (2312, 2359, '重击与回弹'),
    (2983, 3027, '袖口轮廓'),
]
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'


def run(args):
    subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-y',
                    '-filter_complex_threads', '1', *args], check=True)


def stream_data(path):
    output = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_type,avg_frame_rate,nb_frames,sample_rate,start_time', '-of', 'json', str(path)])
    return {s['codec_type']: s for s in json.loads(output)['streams']}


def clip(previous, current, out, start, end, label):
    seconds, offset = divmod(start, FPS)
    count = end-start
    duration = count/FPS
    inputs = []
    for source in [previous,current]:
        inputs += ['-ss', str(seconds), '-threads', '1', '-i', str(source)]
    picture = (f'trim=start_frame={offset}:end_frame={offset+count},setpts=PTS-STARTPTS,'
               'scale=960:540:flags=lanczos,setsar=1,pad=960:588:0:48:color=0x15171c')
    text = f'drawtext=fontfile={FONT}:fontsize=23:fontcolor=white:y=12'
    branches = [f"[{i}:v]{picture},{text}:x=18:text='{name}'[v{i}]"
                for i,name in enumerate(('look3   修复前','look4   修复后'))]
    branches.append(f"[v0][v1]hstack,{text}:x=w-tw-18:text='{start/FPS:.1f}–{(end-1)/FPS:.1f} 秒   {label}'[v]")
    # Both sources start at timestamp zero, 48 kHz / 30 fps = 1600 samples per frame.
    # Encode AAC only once, after sample-exact PCM clips are joined.
    branches.append(
        f'[1:a]atrim=start_sample={offset*1600}:end_sample={(offset+count)*1600},'
        f'asetpts=PTS-STARTPTS,afade=t=in:d=0.006,afade=t=out:st={duration-0.006:.8f}:d=0.006[a]')
    run([*inputs, '-filter_complex',';'.join(branches), '-map','[v]', '-map','[a]',
         '-threads','1', '-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',
         '-bf','0', '-g','30', '-r','30','-fps_mode','cfr','-video_track_timescale','30000','-movie_timescale','30000',
         '-c:a','pcm_s16le', str(out)])


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('look3', type=Path)
    parser.add_argument('look4', type=Path)
    parser.add_argument('output', type=Path)
    args=parser.parse_args()
    for source in [args.look3,args.look4]:
        streams=stream_data(source)
        assert streams['video']['avg_frame_rate']=='30/1' and streams['video']['nb_frames']=='3442', source
        assert streams['audio']['sample_rate']=='48000' and float(streams['audio']['start_time'])==0, source
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as temp:
        temp=Path(temp)
        parts=[]
        for i,(a,b,title) in enumerate(CUTS):
            path=temp/f'cut{i}.mov'
            clip(args.look3,args.look4,path,a,b,title)
            assert int(stream_data(path)['video']['nb_frames'])==b-a, path
            parts.append(path)
        playlist=temp/'clips.txt'
        playlist.write_text(''.join(f"file '{p.name}'\nduration {(b-a)/FPS:.9f}\n" for p,(a,b,_) in zip(parts,CUTS)))
        merged=temp/'montage.mp4'
        run(['-f','concat','-safe','1','-i',str(playlist),'-c:v','copy','-c:a','aac',
             '-b:a','192k','-threads','1','-video_track_timescale','30000','-movflags','+faststart',str(merged)])
        video=stream_data(merged)['video']
        assert int(video['nb_frames'])==sum(b-a for a,b,_ in CUTS) and video['avg_frame_rate']=='30/1', video
        merged.replace(args.output)


if __name__=='__main__':
    main()
