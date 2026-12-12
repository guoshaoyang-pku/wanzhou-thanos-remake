"""Show the precise difference between two 4.8-second clash reviews, with the same crop."""
from pathlib import Path
import sys
import comparison_reel as reel

# The 4.8-second review starts at 5340. The shared shot is 5370 through 5597.
reel.CLIPS=[(30,228, '锯盘和握柄', "2976:1426:614:394")]

if __name__=='__main__':
    if sys.argv[1]=='prepare':
        from PIL import Image,ImageDraw,ImageFont
        directory=Path(sys.argv[2])
        reel.prepare(directory)
        p=directory/'bar-0.png'
        bar=Image.open(p)
        draw=ImageDraw.Draw(bar)
        font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',29)
        time=ImageFont.truetype('/System/Library/Fonts/HelveticaNeue.ttc',27)
        for x,label,col in [(0,'上一版','#e4ebf0'),(960,'修正后','#ffda9c')]:
            draw.rectangle((x,0,x+399,79),fill='#10161c')
            draw.text((x+28,40),label,font=font,fill=col,anchor='lm')
            draw.text((x+184,40),'01:29.50',font=time,fill='#b0bbc4',anchor='lm')
        bar.save(p)
        (directory/'alignment_reel.py').write_bytes(Path(__file__).read_bytes())
    elif sys.argv[1]=='render':
        reel.render()
        Path('look7-look8-half-speed.mp4').rename('disc-before-after.mp4')
