#!/bin/bash
C=/mnt/c/MotoG34Root/device/config-stock
for s in CONFIG_ARCH_HOLI CONFIG_QGKI CONFIG_ARCH_QCOM CONFIG_MSM_EXT_DISPLAY; do
  printf '%-24s %s\n' "$s" "$(grep -E "^$s=|^# $s " "$C" || echo '(ausente)')"
done
echo "--- o que holidisp.conf liga ---"
head -20 /root/kbuild/kernel/techpack/display/config/holidisp.conf
echo "--- video: qual conf pra holi ---"
grep -n "HOLI" -A4 /root/kbuild/kernel/techpack/video/Makefile | head -20
