#!/bin/bash
# Upload packed blends + their linked libraries + render scripts to every host, mirroring
# ~/Desktop/workdir/... -> <root>/proj/... (root per host from hosts.txt; relative library paths stay valid). No --delete.
# Then runs check_blend.py remotely on each packed blend (libs readable, no missing images/IDs).
# usage: ./sync.sh [host ...]   (default: all in hosts.txt)
cd "$(dirname "$0")"; ROOT=$HOME/Desktop/workdir; C=$PWD; REL=${C#$ROOT/}
LIST=$(mktemp); { for f in pack/*.blend pack/*.range src/*.py; do echo "$REL/$f"; done; cat pack/*.deps | sed "s#^$ROOT/##"; } | sort -u > $LIST
while read h R speed; do
  [[ "$h" == \#* ]] && continue
  [ -z "$h" ] && continue; [ $# -gt 0 ] && [[ " $* " != *" $h "* ]] && continue
  ( for i in 1 2 3; do   # some hosts occasionally reset ssh connections
      ssh -o BatchMode=yes $h "mkdir -p $R/proj $R/out $R/logs $R/tmp" </dev/null && rsync -a --files-from=$LIST $ROOT/ $h:$R/proj/ && break; sleep 10; done
    ssh -o BatchMode=yes $h "export TMPDIR=$R/tmp; cd $R/proj/$REL && for b in pack/*.blend; do echo -n \"\$(hostname) \$b \"; nice -n 19 $R/blender-4.5.17-linux-x64/blender -b \$b --disable-autoexec --python src/check_blend.py 2>&1 | grep -E 'CHECK_(OK|FAIL)'; done" </dev/null | sed "s/^/$h /"
  ) &
done < hosts.txt; wait; rm -f $LIST
