#!/bin/bash
set -e
ROOT=/root/kbuild
mkdir -p "$ROOT/clang"
cd "$ROOT"

# clang-r416183b (12.0.5) - mesmo toolchain que ja compila esta arvore 5.4 msm com sucesso
URL="https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/refs/heads/android12-release/clang-r416183b.tar.gz"

if [ ! -f "$ROOT/clang.tar.gz" ]; then
  echo "=== baixando clang-r416183b ==="
  curl -L --retry 3 -o "$ROOT/clang.tar.gz" "$URL"
fi
ls -lh "$ROOT/clang.tar.gz"

if [ ! -x "$ROOT/clang/bin/clang" ]; then
  echo "=== extraindo clang ==="
  tar -xzf "$ROOT/clang.tar.gz" -C "$ROOT/clang"
fi

"$ROOT/clang/bin/clang" --version | head -2
"$ROOT/clang/bin/ld.lld" --version | head -1
echo "CLANG-OK"
