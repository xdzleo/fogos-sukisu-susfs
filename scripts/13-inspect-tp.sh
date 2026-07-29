#!/bin/bash
K=/root/kbuild/kernel
echo "===== techpack/Kbuild ====="
cat "$K/techpack/Kbuild"
echo ""
echo "===== display/Makefile (topo) ====="
head -30 "$K/techpack/display/Makefile"
echo ""
echo "===== display/config/ ====="
ls "$K/techpack/display/config/"
echo ""
echo "===== configs do stock com cara de display/video ====="
grep -E "DRM|SDE|DSI|VIDC|MSM_EXT_DISPLAY|HDCP" /mnt/c/MotoG34Root/device/config-stock | grep -v "^#" | head -30
echo ""
echo "===== video/Makefile (topo) ====="
head -20 "$K/techpack/video/Makefile"
