# python3 src/compare_seg.py seg1|seg2   (run in ENVC) -> <seg>/compare/<shot>.jpg + <seg>/logs/compare_stats.json
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
seg=sys.argv[1];D=Path(seg)
SHOTS={'seg1':{'S1A_f332-362':(332,362,[335,345,355,362]),'S1B_f363-404':(363,404,[365,380,395,404]),'S1C_f405-486':(405,486,[410,430,450,470,486])},
 'seg2':{'S20_f730-760':(730,760,[732,745,760]),'S21_f761-778':(761,778,[763,770,777]),'S22_f779-795':(779,795,[781,787,794]),
  'S23_f796-835':(796,835,[800,816,833]),'S24_f836-851':(836,851,[838,844,850]),'S25_f852-954':(852,954,[860,880,920,950]),'B00_f955-989':(955,989,[958,975,988])},
 'seg5':{'S1_f2492-2535':(2492,2535,[2500,2516,2532]),'S2_f2536-2604':(2536,2604,[2540,2556,2580,2600]),'S3_f2605-2684':(2605,2684,[2610,2640,2680]),
  'S4_f2685-2798':(2685,2798,[2690,2744,2790]),'S5_f2799-2887':(2799,2887,[2800,2830,2870]),'S6_f2888-2918':(2888,2918,[2895,2910]),'S7_f2919-2979':(2919,2979,[2925,2950,2975])},
 'seg3':{'C0_f1384-1432':(1384,1432,[1390,1410,1430]),'C1_f1433-1456':(1433,1456,[1436,1445,1453]),'C2_f1457-1583':(1457,1583,[1470,1490,1505,1540,1575]),
  'C3_f1584-1595':(1584,1595,[1586,1592]),'C4_f1596-1616':(1596,1616,[1600,1610]),'C5_f1617-1882':(1617,1882,[1625,1660,1700,1740,1780,1820,1845,1880])},
 'seg4':{'C00-C01_f1883-1928':(1883,1928,[1890,1910,1925]),'C02-C04_f1929-2040_violet':(1929,2040,[1940,1975,2010,2030]),'C05-C07_f2042-2158':(2042,2158,[2060,2100,2110,2140]),
  'C08-C10_f2159-2301':(2159,2301,[2180,2220,2250,2290]),'C11-C12_f2302-2447':(2302,2447,[2330,2380,2420,2440]),'C13-C14_f2448-2491':(2448,2491,[2455,2470,2485])},
 'seg6':{'S1_f2980-3029':(2980,3029,[2990,3010,3025]),'S2_f3030-3089_father':(3030,3089,[3040,3060,3085]),'S3_f3090-3122':(3090,3122,[3095,3110,3120]),
  'S4_f3123-3243':(3123,3243,[3130,3170,3220,3240]),'S5_f3244-3381_father':(3244,3381,[3250,3290,3330,3370])}}[seg]
W,H=480,270;stats={}
def load(p):return Image.open(p).convert('RGB')
def luma(a):return a[...,0]*.2126+a[...,1]*.7152+a[...,2]*.0722
(D/'compare').mkdir(exist_ok=True)
for name,(a,b,fs) in SHOTS.items():
 img=Image.new('RGB',(W*2,H*len(fs)));d=ImageDraw.Draw(img)
 for i,f in enumerate(fs):
  img.paste(load(D/f'reference/src/s_{f:04d}.png').resize((W,H)),(0,i*H));img.paste(load(D/f'render/f_{f:04d}.png').resize((W,H)),(W,i*H))
  d.text((6,i*H+4),f'SOURCE f{f}',fill=(255,255,0));d.text((W+6,i*H+4),f'ENVC f{f}',fill=(255,255,0))
 img.save(D/f'compare/{name}.jpg',quality=88)
 rows=[]
 for f in range(a,b+1):
  s=luma(np.asarray(load(D/f'reference/src/s_{f:04d}.png').resize((160,90)),float));n=luma(np.asarray(load(D/f'render/f_{f:04d}.png').resize((160,90)),float))
  rows.append((s.mean(),n.mean(),s[:30].mean(),n[:30].mean(),s[60:].mean(),n[60:].mean()))
 r=np.array(rows).mean(0);stats[name]=dict(zip(['src_mean','new_mean','src_top','new_top','src_bottom','new_bottom'],[round(float(x),1) for x in r]))
json.dump(stats,open(D/'logs/compare_stats.json','w'),indent=1)
for k,v in stats.items():print(k,v)
