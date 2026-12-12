"""Score consecutive native EEVEE frames and build a short local source / before / after comparison."""
import json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from motion import HERE, SOURCE, measure, decode

CASES=[('SEG1',436,449,'跟拍'),('CLASH',605,617,'兵器相撞'),('SEG2',838,851,'短剑插镜'),
       ('SHIELD',1089,1100,'格挡'),('SHIELD',1310,1313,'稳定特写'),('SEG3',1519,1527,'推近'),
       ('CLASH',670,681,'格开'),('SEG4',1908,1917,'蓄力'),('SEG4',2434,2445,'落地'),
       ('SEG4',1979,1994,'远处冲击波'),('SEG4',2171,2180,'挥击'),('SEG4',2330,2341,'盾冲'),
       ('SEG5',2633,2647,'双剑角力')]
def decode_color(a,b):
    cmd=['ffmpeg','-nostdin','-loglevel','error','-filter_threads','1','-threads','1','-ss',f'{(a-.4)/30:.8f}',
         '-i',str(SOURCE),'-an','-sn','-vf','scale=384:216:flags=area','-frames:v',str(b-a+1),'-threads','1','-pix_fmt','rgb24','-f','rawvideo','-']
    return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,216,384,3)
def summary(data):
    good={f:m for f,m in data.items() if m and m['good']}
    v={f:np.array([m['dx'],m['dy']]) for f,m in good.items()}
    vabs={f:float(np.linalg.norm(x)) for f,x in v.items()}
    acc=[np.linalg.norm(dx-v[f-1]) for f,dx in v.items() if f-1 in v]
    return dict(valid=len(v),pairs=len(data),speed_med=round(float(np.median(list(vabs.values()))),2) if v else None,
                accel_p90=round(float(np.percentile(acc,90)),2) if acc else None,
                peak=max(vabs,key=vabs.get) if v else None,speeds={k:round(v,2) for k,v in vabs.items()})
def native(tag,version,f):
    root='revision' if tag=='SEG3' and version=='look4' else 'ab'
    return HERE/root/tag/version/f'f_{f:04d}.png'
def main():
    table={}; sheets=[];font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',15)
    vid=None
    try:
        for tag,a,b,label in CASES:
            if not all(native(tag,v,f).exists() for v in ('look3','look4') for f in range(a,b+1)):
                continue
            if vid is None:
                vid=subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1152x246','-framerate','30','-i','-','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-threads','1',str(HERE/'camera-motion.mp4')],stdin=subprocess.PIPE)
            rr=decode_color(a,b); sequences={v:[] for v in ('source','look3','look4')}
            for i,f in enumerate(range(a,b+1)):
                src=Image.fromarray(rr[i]); p3=Image.open(native(tag,'look3',f)).convert('RGB');p4=Image.open(native(tag,'look4',f)).convert('RGB')
                sheet=Image.new('RGB',(1152,246),'#212224');draw=ImageDraw.Draw(sheet)
                for k,(im,name) in enumerate([(src,'原片'),(p3,'调整前'),(p4,'镜头调整后')]):
                    draw.text((k*384+8,5),f'{name}   {label}  ·  f{f}',fill='white',font=font)
                    sheet.paste(im,(k*384,30))
                    sequences[list(sequences)[k]].append(np.asarray(im.convert('L')))
                vid.stdin.write(sheet.tobytes())
                if f in (607,1095,1312,1983,2175,2332):sheets.append(sheet)
            v={}
            for key,frames in sequences.items():
                vals={f:measure(frames[i-1],frames[i]) for i,f in enumerate(range(a,b+1)) if i}
                v[key]=dict(metrics=summary(vals),pairs=vals)
            table[f'{tag}-{a}']=v
    finally:
        if vid is not None:
            vid.stdin.close()
            if vid.wait():raise RuntimeError('Comparison encode failed')
    (HERE/'native-motion.json').write_text(json.dumps(table,indent=1))
    if sheets:
        sheet=Image.new('RGB',(1152,len(sheets)*246));[sheet.paste(s,(0,i*246)) for i,s in enumerate(sheets)]
        sheet.save(HERE/'camera-frames.jpg',quality=90)
    print('WINDOWS',len(table))
if __name__=='__main__':main()
