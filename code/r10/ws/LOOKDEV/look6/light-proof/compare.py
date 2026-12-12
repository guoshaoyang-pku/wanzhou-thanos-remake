"""Compare the matched Look6 lighting frames in display-referred 8-bit luma units."""
from pathlib import Path
import json
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont

cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)
root=Path(__file__).resolve().parents[4]/'review/qa/look6-light'
shots={
 'SEG5-f2513':('挽昼正面',{'sun':[805,41,934,156],'face':[406,254,530,328],'hair':[354,65,491,166]}),
 'SEG6-f3003':('举手回望',{'sun':[709,38,877,150],'face':[361,75,443,126],'gold_collar':[368,183,434,226]}),
 'SEG4-f2073':('攻击前的侧脸',{'sun':[709,34,879,140],'face':[533,142,599,205],'purple_fx':[25,58,128,145]}),
 'SEG2-f0930':('灭霸读稿',{'sword_glint':[468,12,545,177],'gold_shoulder':[712,60,799,146],'gold_gauntlet':[704,159,840,234],'gold_knee':[567,379,711,454],'titan_face':[573,28,615,93],'wanzhou_face':[265,222,297,252],'paper':[489,188,558,231]}),
 'SEG2-f0960':('常规持剑',{'blade_left':[222,386,320,443],'blade_tip':[617,246,679,287],'titan_face':[445,195,490,257]}),
 'A3-f0038':('开场三人镜头',{'sun':[729,15,924,97],'right_mist':[723,126,907,200],'front_face':[159,174,226,244],'distant_face':[645,213,682,251]})}
def load(path):
 im=cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
 assert im.shape==(540,960,3) and im.dtype==np.uint16
 rgb=im[:,:,::-1].astype(np.float32)/257
 return rgb,rgb@np.array([.2126,.7152,.0722],np.float32)
def rounded(a):return round(float(a),3)
def measure(a,b,box):
 x0,y0,x1,y1=box;a=a[y0:y1,x0:x1];b=b[y0:y1,x0:x1]
 f=a>=np.percentile(a,95)
 return dict(box_xyxy=box,median=[rounded(np.median(a)),rounded(np.median(b))],
             p95=[rounded(np.percentile(a,95)),rounded(np.percentile(b,95))],
             brightest_5pct_of_before_same_pixels=[rounded(a[f].mean()),rounded(b[f].mean())],
             fraction_above_220=[rounded((a>220).mean()),rounded((b>220).mean())],
             pixels_above_240=[int((a>240).sum()),int((b>240).sum())],
             mean_on_before_above240=([rounded(a[a>240].mean()),rounded(b[a>240].mean())] if np.any(a>240) else None),
             mae=rounded(np.mean(abs(b-a))))
font='/System/Library/Fonts/STHeiti Medium.ttc'
def ff(n):return ImageFont.truetype(font,n)
def display(a):return Image.fromarray(np.uint8(np.clip(np.rint(a),0,255)))
pictures={};report={}
for key,(title,regions) in shots.items():
 pa=root/'before'/f'{key}.png';pb=root/'after'/f'{key}.png'
 ra=json.loads(pa.with_suffix('.json').read_text());rb=json.loads(pb.with_suffix('.json').read_text())
 assert ra['scene_sha256']==rb['scene_sha256'] and ra['spp']==rb['spp']==64 and ra['raster']==rb['raster']==[960,540] and ra['shadow_scale']==rb['shadow_scale']
 a,ya=load(pa);b,yb=load(pb)
 pictures[key]=[display(a),display(b)]
 report[key]={'scene_sha256':ra['scene_sha256'],'patch_sha256':rb['patch_sha256'],'whole':measure(ya,yb,[0,0,960,540]),
              'regions':{n:measure(ya,yb,r) for n,r in regions.items()}}
result=dict(method='Matched 960x540 native EEVEE renders, 64 samples, production scene and shadow settings. Identical view transform and 16-bit RGB PNGs. Display luma is Rec.709 weighted RGB, in 8-bit code units. Fixed screen rectangles specified in upper-left coordinates. Percentiles and brightest 5% are measured on the same registered pixels.',shots=report)
(root/'measurements.json').write_text(json.dumps(result,indent=1,ensure_ascii=False)+'\n')
bg=(19,22,26);fg=(239,240,240);mut=(180,186,190);g=13;w=552;h=311;left=18;mw=2*w+3*left;mh=76+len(shots)*(h+35+g)
sheet=Image.new('RGB',(mw,mh),bg);dd=ImageDraw.Draw(sheet)
dd.text((left,8),'太阳光斑与人物反光',font=ff(27),fill=fg)
dd.text((left,48),'调整前',font=ff(17),fill=mut);dd.text((left*2+w,48),'调整后',font=ff(17),fill=mut)
y=76
for key,(title,_) in shots.items():
 for k,im in enumerate(pictures[key]):sheet.paste(im.resize((w,h),Image.Resampling.LANCZOS),(left+k*(w+left),y))
 dd.text((left,y+h+5),title+'   '+key.replace('-f',' · f'),font=ff(18),fill=fg)
 y+=h+35+g
sheet.save(root/'before-after.jpg',quality=92,subsampling=0)
# Enlarge the same source pixels in both columns for diagnostic features.
details=[('SEG5-f2513','脸部与背景光球',[360,52,934,310]),('SEG6-f3003','头发与地面暖斑',[298,26,898,279]),
         ('SEG2-f0930','剑刃、肩甲与护腕',[479,5,892,252]),('SEG2-f0960','常规持剑',[211,190,693,465]),('SEG4-f2073','侧脸与紫色光斑',[346,10,900,267])]
w=520;h=238;sheet=Image.new('RGB',(w*2+54,60+len(details)*(h+36)),bg);dr=ImageDraw.Draw(sheet)
dr.text((18,12),'调整前',font=ff(21),fill=fg);dr.text((w+36,12),'调整后',font=ff(21),fill=fg)
for i,(key,title,box) in enumerate(details):
 y=53+i*(h+36)
 for j,im in enumerate(pictures[key]):
  cut=im.crop(box);cut.thumbnail((w,h),Image.Resampling.LANCZOS)
  sheet.paste(cut,(18+j*(w+18)+(w-cut.width)//2,y+(h-cut.height)//2))
 dr.text((18,y+h+4),title+'   '+key.replace('-f',' · f'),font=ff(16),fill=mut)
sheet.save(root/'details.jpg',quality=94,subsampling=0)
for key,v in report.items():
 print(key,' '.join(f"{n} {r['median'][0]:.1f}/{r['median'][1]:.1f} p95 {r['p95'][0]:.1f}/{r['p95'][1]:.1f}" for n,r in v['regions'].items()))
