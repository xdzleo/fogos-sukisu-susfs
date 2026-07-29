#!/bin/bash
K=/root/kbuild/kernel/KernelSU
cd "$K" || exit 1
git fetch -q origin main 2>/dev/null
git worktree remove -f /root/kbuild/ksu-main 2>/dev/null
git worktree add -q -f /root/kbuild/ksu-main origin/main 2>/dev/null || {
  echo "worktree falhou, tentando checkout temporario"; exit 1; }

M=/root/kbuild/ksu-main/kernel
echo "=== main: quem chama ksu_install_fd ==="
grep -rn "ksu_install_fd" "$M" --include=*.c --include=*.h | head

echo ""
echo "=== main: hook do syscall reboot ==="
grep -rn "reboot" "$M" --include=*.c --include=*.h | grep -iv "please\|retry\|comment" | head -12

echo ""
echo "=== main: INSTALL_MAGIC ==="
grep -rn "INSTALL_MAGIC" "$M" --include=*.c --include=*.h | head

echo ""
echo "=== builtin (nosso): quem chama ksu_install_fd ==="
grep -rn "ksu_install_fd" "$K/kernel" --include=*.c | head
