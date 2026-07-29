#!/bin/bash
set -e
ROOT=/root/kbuild
TAG=${TAG:-MMI-V1UGS35H.75-14-9-3-1-2}
DST=$ROOT/kernel2

if [ ! -f "$ROOT/kernel2-src.tar.gz" ]; then
  echo "=== baixando $TAG ==="
  curl -sL --retry 3 -o "$ROOT/kernel2-src.tar.gz" \
    "https://codeload.github.com/MotorolaMobilityLLC/kernel-msm/tar.gz/refs/tags/$TAG"
fi
ls -lh "$ROOT/kernel2-src.tar.gz"

if [ ! -d "$DST" ]; then
  mkdir -p "$DST"
  tar -xzf "$ROOT/kernel2-src.tar.gz" -C "$DST" --strip-components=1
fi

echo "=== versao ==="
sed -n '2,5p' "$DST/Makefile"
echo "=== touch_set_state existe? ==="
grep -rn "touch_set_state" "$DST" --include=*.c --include=*.h | head -5 || echo "AUSENTE TAMBEM"
echo "=== EXPORT_SYMBOL dele ==="
grep -rn "EXPORT_SYMBOL.*touch_set_state" "$DST" --include=*.c | head -3 || true
echo "NEWTAG-OK"
