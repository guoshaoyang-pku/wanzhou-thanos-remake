#!/bin/bash
# Install Blender 4.5.17 + runtime libs on remote hosts under /data/r10render (idempotent).
# usage: ./setup_remote.sh 5090dv23 5090dv24 ...
SHA=b7d09d1aa7c346fed1e56390e815dbf1589d47324734fbad9e2007fe75ca0b8d
URL=https://mirrors.tuna.tsinghua.edu.cn/blender/release/Blender4.5/blender-4.5.17-linux-x64.tar.xz
for h in "$@"; do
ssh -o BatchMode=yes $h "bash -s" <<EOS &
set -e
mkdir -p /data/r10render && cd /data/r10render
if [ ! -x blender-4.5.17-linux-x64/blender ]; then
  [ -f b.tar.xz ] && echo "$SHA  b.tar.xz" | sha256sum -c --quiet || curl -sfL --retry 3 -o b.tar.xz $URL
  echo "$SHA  b.tar.xz" | sha256sum -c
  tar xf b.tar.xz
fi
dpkg -s libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 libglu1-mesa >/dev/null 2>&1 || sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libgl1 libegl1 libglu1-mesa libx11-6 libxext6 >/dev/null
echo "\$(hostname) \$(blender-4.5.17-linux-x64/blender --version 2>/dev/null | head -1)"
EOS
done; wait
