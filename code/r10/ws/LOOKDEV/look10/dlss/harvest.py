"""Transfer verified compressed parts from the second node over existing SSH aliases."""
import json
import subprocess
import sys
from pathlib import Path
root='/data/r10render/look10/dlss'
def files(node):
    cmd=f"cd {root}/parts && find . -mindepth 2 -maxdepth 2 -name done.json -printf '%h\\n'"
    return set(subprocess.check_output(['ssh','-o','ConnectTimeout=8',node,cmd],text=True).split())
def main():
    present=files('5090dv22')
    remote=files('5090dv23')
    missing=sorted(remote-present)
    if not missing:return
    assert all(len(name)==13 and name[:2]=='./' and name[2:7].isdigit() and name[7]=='-' and name[8:].isdigit() for name in missing)
    paths=[k+'/'+f for k in missing for f in ('render.mp4','process.log','done.json')]
    # Keep completion marker last so a transient transfer is safe to retry.
    src=subprocess.Popen(['ssh','5090dv23',f'cd {root}/parts && tar -cf - '+' '.join(paths)],stdout=subprocess.PIPE)
    dst=subprocess.Popen(['ssh','5090dv22',f'cd {root}/parts && tar -xf -'],stdin=src.stdout)
    src.stdout.close()
    assert dst.wait()==0 and src.wait()==0
    print('Copied',len(missing),'verified parts')
if __name__=='__main__':main()
