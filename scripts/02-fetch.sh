#!/bin/bash
set -e
ROOT=/root/kbuild
mkdir -p "$ROOT"
cd "$ROOT"

TAG=MMI-V1UGS35H.75-14-3-6

if [ ! -f "$ROOT/kernel-src.tar.gz" ]; then
  echo "=== baixando fonte Motorola $TAG ==="
  curl -L --retry 3 -o "$ROOT/kernel-src.tar.gz" \
    "https://codeload.github.com/MotorolaMobilityLLC/kernel-msm/tar.gz/refs/tags/$TAG"
fi
ls -lh "$ROOT/kernel-src.tar.gz"

if [ ! -d "$ROOT/kernel" ]; then
  echo "=== extraindo ==="
  mkdir -p "$ROOT/kernel"
  tar -xzf "$ROOT/kernel-src.tar.gz" -C "$ROOT/kernel" --strip-components=1
fi

echo "=== topo do fonte ==="
head -5 "$ROOT/kernel/Makefile"
echo "=== defconfigs fogos/moto ==="
ls "$ROOT/kernel/arch/arm64/configs/" | head -40
echo "FETCH-OK"
