#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
S=$ROOT/susfs-sukisu

echo "=== copiando susfs v1.5.9 (fork do SukiSU) ==="
cp -v "$S/kernel_patches/fs/"*.c "$K/fs/"
cp -v "$S/kernel_patches/include/linux/"*.h "$K/include/linux/"

echo ""
echo "=== aplicando patch ==="
cd "$K"
patch -p1 --force --no-backup-if-mismatch < "$S/kernel_patches/50_add_susfs_in_kernel-5.4.patch" > /tmp/ap2.log 2>&1 || true
grep -c "^patching file" /tmp/ap2.log | sed 's/^/arquivos: /'
echo "--- rejeitos ---"
find "$K" -name "*.rej" | sed 's|^|  |' || echo "  nenhum"
