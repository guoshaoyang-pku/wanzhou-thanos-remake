"""Top=source, bottom=round3 render. Every 15 frames (+last) and one key frame per shot. Local review only."""
import subprocess,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];(O/'compare').mkdir(exist_ok=True)
step=list(range(1883,2492,15))+[2491]
for i in range(0,len(step),12):
    subprocess.run([sys.executable,str(O/'src/sheet.py'),str(O/f'compare/step15_p{i//12+1:02d}.jpg'),str(O/'frames')]+[str(f) for f in step[i:i+12]],check=True)
keys={'C00':[1883,1898,1910,1922],'C01':[1925],'C02':[1932,1945],'C03':[1982],'C04':[2006,2022,2038],'C05':[2047,2060,2080,2104],'C06':[2110,2118],'C07':[2134,2142,2152],'C08':[2165,2192,2210,2228],'C09':[2236,2252,2264],'C10':[2272,2285,2295],'C11':[2310,2330,2345,2380,2398],'C12':[2405,2425,2440],'C13':[2450,2456],'C14':[2465,2476,2485]}
for k,fr in keys.items():
    subprocess.run([sys.executable,str(O/'src/gridsrc.py'),str(O/f'compare/key_{k}.jpg')]+[str(f) for f in fr],check=True,env={'CAND':str(O/'frames'),'COLS':'3','PATH':'/usr/bin:/bin'})
