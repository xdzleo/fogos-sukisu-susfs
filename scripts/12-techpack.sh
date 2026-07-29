#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
TAG=MMI-V1UGS35H.75-14-3-6

echo "=== como a arvore espera o techpack ==="
cat "$K/techpack/Kbuild"
echo "--- stub atual ---"
ls -R "$K/techpack/stub" | head -20
echo ""

for tp in display video audio camera; do
  REPO="kernel-msm-5.4-techpack-$tp"
  TGZ="$ROOT/tp-$tp.tar.gz"
  DST="$K/techpack/$tp"
  if [ ! -f "$TGZ" ]; then
    echo "=== baixando $REPO @ $TAG ==="
    curl -sL --retry 3 -o "$TGZ" "https://codeload.github.com/MotorolaMobilityLLC/$REPO/tar.gz/refs/tags/$TAG"
  fi
  if [ ! -d "$DST" ]; then
    mkdir -p "$DST"
    tar -xzf "$TGZ" -C "$DST" --strip-components=1
  fi
  echo "$tp: $(du -sh "$DST" | cut -f1)  $(find "$DST" -name '*.c' | wc -l) arquivos .c"
done

echo ""
echo "=== touch_set_state chegou? ==="
grep -rn "EXPORT_SYMBOL.*touch_set_state" "$K/techpack" | head -3 || echo "NAO ACHOU"
echo ""
echo "=== Kbuild/Makefile de cada techpack ==="
for tp in display video audio camera; do
  echo "--- $tp ---"; ls "$K/techpack/$tp" | head -8
done
echo "TECHPACK-OK"
