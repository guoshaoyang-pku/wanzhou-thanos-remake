"""Typeset the ink plate of the reading prop at its physical aspect ratio."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).resolve().parent
fonts = Path.home() / 'Library/Fonts'
page = Image.new('RGB', (1500, 1080), (250, 243, 220))
draw = ImageDraw.Draw(page)
ink = (43, 37, 35)
pencil = (107, 89, 71)
red = (154, 47, 29)


def line(x, y, text, size, color=ink, font='FandolSong-Regular'):
    face = ImageFont.truetype(str(fonts/(font+'.otf')), size)
    draw.text((x, y), text, fill=color, font=face, anchor='lt')


line(120, 94, '外景　　荒原', 39, pencil)
line(1130, 94, '日　　远景', 38, pencil)
draw.line((115, 165, 1380, 165), fill=pencil, width=4)
line(120, 225, '风声渐弱。远处的尘烟还未散去。', 49)
line(120, 321, '灭霸低头，停了片刻。', 49)
line(221, 450, '灭　霸', 60, font='FandolHei-Bold')
line(225, 556, '（压低声音）', 44, pencil, 'FandolKai-Regular')
line(262, 655, '你们阻止不了我的。', 79, font='FandolSong-Bold')
draw.line([(415, 755), (532, 749), (654, 749), (726, 747)], fill=red, width=8)
draw.line([(412, 766), (595, 759), (691, 761)], fill=red, width=3)
draw.line([(168, 655), (135, 722), (105, 690)], fill=red, width=8)
line(120, 862, '他收起稿纸，抬眼。', 49)
draw.line((119, 977, 1381, 977), fill=pencil, width=3)
page.save(here/'dialogue.png', optimize=True)
