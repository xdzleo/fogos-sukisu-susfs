#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
PRISTINE=$ROOT/pristine2
S=$ROOT/susfs-sukisu
PATCH="$S/kernel_patches/50_add_susfs_in_kernel-5.4.patch"

echo "=== restaurando arquivos do kernel tocados pelo susfs ==="
FILES=$(grep -E "^\+\+\+ b/" "$PATCH" | sed 's|^+++ b/||' | sort -u)
n=0
for f in $FILES; do
  [ -f "$PRISTINE/$f" ] && { cp "$PRISTINE/$f" "$K/$f"; n=$((n+1)); }
done
echo "restaurados: $n"

echo "=== removendo susfs e a camada de compat ==="
rm -f "$K/fs/susfs.c" "$K/fs/sus_su.c" "$K/fs/susfs_compat.c" \
      "$K/include/linux/susfs.h" "$K/include/linux/susfs_def.h" "$K/include/linux/sus_su.h"
find "$K" -name "*.rej" -delete

echo "=== revertendo o KernelSU e reaplicando so os fixes necessarios ==="
git -C "$K/KernelSU" checkout -- . 2>/dev/null
python3 /mnt/c/MotoG34Root/scripts/05b-sukisu-fix.py

echo "=== reaplicando os 6 hooks manuais ==="
python3 /mnt/c/MotoG34Root/scripts/05-hooks.py
python3 /mnt/c/MotoG34Root/scripts/19-reboot-hook.py

echo ""
echo "=== estado final da arvore ==="
echo "susfs presente: $(ls $K/fs/susfs.c 2>/dev/null || echo nao)"
echo "hooks: $(grep -l KSU_MANUAL_HOOK $K/fs/exec.c $K/fs/open.c $K/fs/stat.c $K/fs/read_write.c $K/drivers/input/input.c $K/kernel/reboot.c 2>/dev/null | wc -l)/6"
grep -c "susfs" "$K/fs/namespace.c" 2>/dev/null | sed 's/^/residuo susfs em namespace.c: /'
