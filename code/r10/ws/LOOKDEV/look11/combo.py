"""Compare the initial planted version against the successive impacts at the same 160 ticks."""
from pathlib import Path
import sys
import split

split.NATIVE='ccb3cccd6d83169a4cf117fcfd00404b7329d752700d7d97e05b33bf59683beb'
# Both sources are rendered 192-frame contexts, beginning 30 frames before contact.
split.SETS={'combo':(('初版落脚','连续受力'),[
    (30,160,'2324:1114:1250:0',164,'肩胸与握点')])}
if __name__=='__main__':
    if sys.argv[1]=='prepare':
        split.prepare(Path(sys.argv[2]))
    else:
        split.compare('combo',*sys.argv[1:])
