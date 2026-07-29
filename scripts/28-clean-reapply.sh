#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
S=$ROOT/susfs-sukisu
PATCH="$S/kernel_patches/50_add_susfs_in_kernel-5.4.patch"
PRISTINE=$ROOT/pristine2

# lista vinda do PROPRIO patch do SukiSU (nao do simonpunk)
FILES=$(grep -E "^\+\+\+ b/" "$PATCH" | sed 's|^+++ b/||' | sort -u)
echo "=== arquivos tocados pelo patch do SukiSU ==="
echo "$FILES" | tr '\n' ' '; echo

P=$(tar -tzf "$ROOT/kernel-src.tar.gz" | head -1 | cut -d/ -f1)
mkdir -p "$PRISTINE"
echo ""
echo "=== extraindo originais ==="
for f in $FILES; do
  if [ ! -f "$PRISTINE/$f" ]; then
    tar -xzf "$ROOT/kernel-src.tar.gz" -C "$PRISTINE" --strip-components=1 "$P/$f" 2>/dev/null || echo "  (nao existe no fonte: $f)"
  fi
done

echo "=== restaurando ==="
n=0
for f in $FILES; do
  [ -f "$PRISTINE/$f" ] && { cp "$PRISTINE/$f" "$K/$f"; n=$((n+1)); }
done
echo "restaurados: $n"

echo "=== limpando susfs antigo ==="
rm -f "$K/fs/susfs.c" "$K/fs/sus_su.c" "$K/include/linux/susfs.h" \
      "$K/include/linux/susfs_def.h" "$K/include/linux/sus_su.h"
find "$K" -name "*.rej" -delete
echo "residuo de susfs na arvore:"
grep -rl "susfs" "$K/fs" "$K/include/linux" "$K/kernel" 2>/dev/null | head || echo "  nenhum"

echo ""
echo "=== copiando susfs 1.5.9 e aplicando ==="
cp "$S/kernel_patches/fs/"*.c "$K/fs/"
cp "$S/kernel_patches/include/linux/"*.h "$K/include/linux/"
cd "$K"
patch -p1 --force --no-backup-if-mismatch < "$PATCH" > /tmp/ap3.log 2>&1 || true
grep -c "^patching file" /tmp/ap3.log | sed 's/^/arquivos patchados: /'
echo "--- rejeitos ---"
find "$K" -name "*.rej" | sed 's|.*/kernel/||;s|^|  |' || echo "  nenhum"
