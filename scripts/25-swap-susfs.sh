#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
TAG=MMI-V1UGS35H.75-14-3-6
PRISTINE=$ROOT/pristine

# ---- 1. fonte original pra restaurar os arquivos tocados pelo patch errado ----
if [ ! -f "$ROOT/kernel-src.tar.gz" ]; then
  echo "=== rebaixando fonte original ==="
  curl -sL --retry 3 -o "$ROOT/kernel-src.tar.gz" \
    "https://codeload.github.com/MotorolaMobilityLLC/kernel-msm/tar.gz/refs/tags/$TAG"
fi

FILES="fs/Makefile fs/dcache.c fs/devpts/inode.c fs/exec.c fs/namei.c fs/namespace.c \
fs/notify/fdinfo.c fs/open.c fs/overlayfs/inode.c fs/overlayfs/readdir.c fs/overlayfs/super.c \
fs/proc/fd.c fs/proc/task_mmu.c fs/proc_namespace.c fs/readdir.c fs/stat.c fs/statfs.c \
include/linux/mount.h include/linux/sched.h kernel/kallsyms.c kernel/sys.c"

if [ ! -d "$PRISTINE" ]; then
  mkdir -p "$PRISTINE"
  echo "=== extraindo so os arquivos necessarios ==="
  P=$(tar -tzf "$ROOT/kernel-src.tar.gz" | head -1 | cut -d/ -f1)
  for f in $FILES; do
    tar -xzf "$ROOT/kernel-src.tar.gz" -C "$PRISTINE" --strip-components=1 "$P/$f" 2>/dev/null || echo "  (ausente no tar: $f)"
  done
fi

echo "=== restaurando ==="
n=0
for f in $FILES; do
  if [ -f "$PRISTINE/$f" ]; then cp "$PRISTINE/$f" "$K/$f"; n=$((n+1)); fi
done
echo "restaurados: $n arquivos"

echo "=== removendo susfs do simonpunk ==="
rm -fv "$K/fs/susfs.c" "$K/fs/sus_su.c" \
       "$K/include/linux/susfs.h" "$K/include/linux/susfs_def.h" "$K/include/linux/sus_su.h"

echo "=== confirmando arvore limpa ==="
grep -rl "susfs" "$K/fs" "$K/include/linux" "$K/kernel" 2>/dev/null | head || echo "  limpo"

# ---- 2. susfs do SukiSU ----
S=$ROOT/susfs-sukisu
if [ ! -d "$S" ]; then
  echo "=== clonando ShirkNeko/susfs4ksu (kernel-5.4) ==="
  git clone -q --depth 1 -b kernel-5.4 https://github.com/ShirkNeko/susfs4ksu.git "$S"
fi
echo "=== versao do susfs do SukiSU ==="
grep -m1 "define SUSFS_VERSION" "$S/kernel_patches/include/linux/susfs.h"
echo "=== tem os simbolos que o dispatch.c exige? ==="
for sym in SUSFS_MAGIC susfs_add_sus_map susfs_set_avc_log_spoofing susfs_get_enabled_features susfs_start_sdcard_monitor_fn susfs_add_sus_path_loop; do
  c=$(grep -rc "$sym" "$S/kernel_patches" 2>/dev/null | awk -F: '{s+=$2} END{print s}')
  printf '  %-38s %s\n' "$sym" "${c:-0}"
done
echo "SWAP-DONE"
