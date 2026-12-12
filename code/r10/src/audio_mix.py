"""R10 soundtrack = the 4K source's own audio (unchanged, full length of the cut) + extra CC0 impact SFX
synced to our contact frames (4K frame numbers, 30 fps). SFX are mixed under the original (default -9 dB).
usage: python3 audio_mix.py out.wav [end_frame=3382]
Credits: StarNinjas "20 Sword Sound Effects" and "100 CC0 SFX #2" (opengameart.org, CC0 1.0).
"""
import subprocess, sys, os
out = sys.argv[1]; end = int(sys.argv[2]) if len(sys.argv) > 2 else 3382
SRC = os.path.expanduser('~/Downloads/video-replica-BV1cQCMzXET6-4K.mp4')
F = os.path.expanduser('~/Desktop/workdir/video-replica-BV1cQCMzXET6/assets/foley-cc0')
C, S, ST = F + '/sword_clash_-_starninjas_0/sword_clash.%d.ogg', F + '/sword_-_starninjas_1/sword.%d.ogg', F + '/sfx_100_v2/sfx100v2_stones_0%d.ogg'
# (frame, file, gain_dB)  -- contact frames measured in the R10 scenes (see ws/*/REPORT.md)
CUES = [
    (603, S % 2, -10), (607, C % 6, -5), (666, C % 9, -6), (666, ST % 2, -8),        # CLASH: charge, impact, burst
    (999, S % 9, -10), (1020, C % 1, -8), (1095, C % 3, -9), (1130, C % 4, -8),        # SHIELD
    (1165, C % 5, -8), (1204, C % 7, -8), (1232, C % 2, -8), (1262, C % 8, -6), (1264, ST % 1, -8),
    (1393, S % 5, -10), (1407, S % 6, -10), (1464, C % 10, -7),                            # SEG3
    (2244, C % 6, -6), (2261, C % 1, -6), (2332, C % 3, -7), (2394, ST % 3, -6),          # SEG4
    (2412, ST % 1, -10), (2424, ST % 2, -11), (2442, ST % 3, -12),
]
inputs = ['-t', f'{end / 30:.4f}', '-i', SRC]
fl = []
for k, (fr, f, g) in enumerate(CUES, 1):
    if fr >= end: continue
    inputs += ['-i', f]
    ms = int(round(fr / 30 * 1000))
    fl.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={g}dB,adelay={ms}|{ms}[s{k}]')
n = len(fl)
mix = '[0:a]aresample=48000,aformat=channel_layouts=stereo[o];' + ';'.join(fl) + ';[o]' + ''.join(f'[s{k}]' for k in range(1, n + 1)) + \
      f'amix=inputs={n + 1}:duration=first:normalize=0,alimiter=limit=0.97[m]'
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', mix, '-map', '[m]', '-ar', '48000', out], check=True)
print('AUDIO_MIX', out, n, 'cues')
