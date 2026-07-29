#!/bin/bash
set -e
ROOT=/root/kbuild
T=$ROOT/mkbootimg
U=$ROOT/bootunpack
IMG=$ROOT/out/arch/arm64/boot/Image
OUTIMG=${OUTIMG:-/mnt/c/MotoG34Root/out/boot_sukisu.img}
CMDLINE=${CMDLINE:-}

mkdir -p /mnt/c/MotoG34Root/out

if [ ! -f "$IMG" ]; then
  echo "ERRO: Image nao existe ainda"; exit 2
fi

echo "=== kernel novo ==="
ls -l "$IMG"
head -c 64 "$IMG" | od -A d -t x1 -j 56 -N 8

echo ""
echo "=== remontando boot.img (header v3, ramdisk original preservado) ==="
python3 "$T/mkbootimg.py" \
  --header_version 3 \
  --os_version 11.0.0 \
  --os_patch_level 2026-05 \
  --kernel "$IMG" \
  --ramdisk "$U/ramdisk" \
  --cmdline "$CMDLINE" \
  -o "$OUTIMG"
echo "cmdline gravada: '$CMDLINE'"

ls -l "$OUTIMG"

echo ""
echo "=== conferindo o que foi gerado ==="
rm -rf "$ROOT/verify"; mkdir -p "$ROOT/verify"
python3 "$T/unpack_bootimg.py" --boot_img "$OUTIMG" --out "$ROOT/verify" >/dev/null 2>&1
cmp "$ROOT/verify/kernel" "$IMG" && echo "kernel: identico ao Image compilado"
cmp "$ROOT/verify/ramdisk" "$U/ramdisk" && echo "ramdisk: identico ao original do aparelho"
echo "REPACK-OK"
