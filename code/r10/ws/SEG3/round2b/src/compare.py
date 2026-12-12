"""Top=source, bottom=round2 render. Every 15 frames (+last) and one key frame per shot. Local review only."""
import subprocess,sys
from pathlib import Path
O=Path(__file__).resolve().parents[1];(O/'compare').mkdir(exist_ok=True)
step=list(range(1384,1883,15))+[1882]
for i in range(0,len(step),12):
    subprocess.run([sys.executable,str(O/'src/sheet.py'),str(O/f'compare/step15_p{i//12+1:02d}.jpg'),str(O/'frames')]+[str(f) for f in step[i:i+12]],check=True)
keys={'C0':[1384,1400,1416,1428],'C1':[1437,1452],'C2':[1462,1464,1475,1518,1524,1536,1560,1574,1579],'C3':[1586],'C4':[1610],'C5':[1620,1646,1698,1760,1800,1840,1848,1862,1878]}
for k,fr in keys.items():
    subprocess.run([sys.executable,str(O/'src/gridsrc.py'),str(O/f'compare/key_{k}.jpg')]+[str(f) for f in fr],check=True,env={'CAND':str(O/'frames'),'COLS':'3','PATH':'/usr/bin:/bin'})
