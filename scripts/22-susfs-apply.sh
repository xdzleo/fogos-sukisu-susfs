#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
S=$ROOT/susfs4ksu

echo "=== arquivos a copiar ==="
ls "$S/kernel_patches/fs/" "$S/kernel_patches/include/linux/"

echo ""
echo "=== copiando ==="
cp -v "$S/kernel_patches/fs/susfs.c"  "$K/fs/"
cp -v "$S/kernel_patches/fs/sus_su.c" "$K/fs/" 2>/dev/null || true
cp -v "$S/kernel_patches/include/linux/"*.h "$K/include/linux/"

echo ""
echo "=== aplicando 50_add_susfs_in_kernel-5.4.patch (dry-run) ==="
cd "$K"
if patch -p1 --dry-run --force < "$S/kernel_patches/50_add_susfs_in_kernel-5.4.patch" > /tmp/dry.log 2>&1; then
  echo "DRY-RUN LIMPO"
else
  echo "--- problemas no dry-run ---"
  grep -E "FAILED|Hunk #|can't find file" /tmp/dry.log | head -30
fi

echo ""
echo "=== aplicando de verdade ==="
patch -p1 --force --no-backup-if-mismatch < "$S/kernel_patches/50_add_susfs_in_kernel-5.4.patch" > /tmp/apply.log 2>&1 || true
grep -cE "^patching file" /tmp/apply.log | sed 's/^/arquivos patchados: /'
echo "--- falhas ---"
grep -E "FAILED|hunks? failed|saving rejects" /tmp/apply.log | head -20 || echo "  nenhuma"
echo "--- .rej gerados ---"
find "$K" -name "*.rej" -newer "$K/Makefile" 2>/dev/null | head -10 || true
echo "SUSFS-APPLY-DONE"
