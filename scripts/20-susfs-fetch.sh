#!/bin/bash
set -e
ROOT=/root/kbuild
S=$ROOT/susfs4ksu

if [ ! -d "$S" ]; then
  echo "=== clonando susfs4ksu branch kernel-5.4 ==="
  git clone -q --depth 1 -b kernel-5.4 https://gitlab.com/simonpunk/susfs4ksu.git "$S"
fi

echo "=== versao ==="
grep -m1 "define SUSFS_VERSION" "$S/kernel_patches/include/linux/susfs.h" 2>/dev/null || \
  grep -rm1 "SUSFS_VERSION" "$S" --include=*.h | head -1

echo ""
echo "=== estrutura ==="
ls "$S"
echo "--- kernel_patches ---"
find "$S/kernel_patches" -maxdepth 2 | head -25

echo ""
echo "=== o patch mexe em quais arquivos? ==="
P=$(ls "$S/kernel_patches"/*.patch 2>/dev/null | head -1)
echo "patch: $P"
grep -E "^\+\+\+ " "$P" | sed 's|^+++ b/||' | sort -u

echo ""
echo "=== quantas linhas o patch adiciona/remove ==="
grep -c "^+" "$P"; grep -c "^-" "$P"

echo ""
echo "=== ele mexe em struct do core? (task_struct/inode/etc) ==="
grep -nE "^\+.*struct (task_struct|inode|super_block|mount|path|kstat)" "$P" | head -15
