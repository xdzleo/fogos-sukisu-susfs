#!/bin/bash
set -e
K=/root/kbuild/kernel
cd "$K"

if [ ! -d "$K/KernelSU" ]; then
  echo "=== integrando SukiSU Ultra (branch builtin) ==="
  curl -LSs "https://raw.githubusercontent.com/SukiSU-Ultra/SukiSU-Ultra/main/kernel/setup.sh" | bash -s builtin
fi

echo "=== resultado ==="
ls -la "$K/drivers/kernelsu" | head -3
git -C "$K/KernelSU" log -1 --format='%H %ad %s' 2>/dev/null || echo "(sem git log)"
echo "--- versao ---"
grep -R "KSU_VERSION" "$K/KernelSU/kernel/Makefile" | head -5 || true
echo "--- Makefile/Kconfig do drivers ---"
grep -n "kernelsu" "$K/drivers/Makefile" || true
grep -n "kernelsu" "$K/drivers/Kconfig" || true
echo "--- como o hook e escolhido ---"
grep -rn "CONFIG_KPROBES\|MANUAL_HOOK\|ksu_handle_execveat\b" "$K/KernelSU/kernel/core_hook.c" | head -20
echo "SUKISU-OK"
