set -eu
version=$1;shift
h=5090dv24;d=/data/r10render/look11/uhd120/opening/$version
out=../../../../review/qa/look11/opening/$version;mkdir -p "$out"
shasum -a 256 replace.py test.py test.sh > test.sha256
ssh -oBatchMode=yes $h "mkdir -p $d"
rsync -ani replace.py test.py test.sha256 test.sh $h:$d/
rsync -a replace.py test.py test.sha256 test.sh $h:$d/
ssh -oBatchMode=yes $h "bash $d/test.sh $d $*"
rsync -ani "$h:$d/*.png" "$out/"
rsync -a "$h:$d/*.png" "$out/"
