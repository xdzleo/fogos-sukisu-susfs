#!/bin/bash
set -e
ROOT=/root/kbuild
T=$ROOT/mkbootimg
BKP=/mnt/c/MotoG34Root/backup/bkp/boot_a.img

mkdir -p "$T"
if [ ! -f "$T/mkbootimg.py" ]; then
  echo "=== baixando ferramentas mkbootimg (AOSP) ==="
  curl -L --retry 3 -o "$ROOT/mkbootimg.tar.gz" \
    "https://android.googlesource.com/platform/system/tools/mkbootimg/+archive/refs/heads/main.tar.gz"
  tar -xzf "$ROOT/mkbootimg.tar.gz" -C "$T"
fi
ls "$T" | head

echo ""
echo "=== header do boot_a atual (com APatch) ==="
mkdir -p "$ROOT/bootunpack"
rm -rf "$ROOT/bootunpack"/*
python3 "$T/unpack_bootimg.py" --boot_img "$BKP" --out "$ROOT/bootunpack" --format mkbootimg \
  > "$ROOT/bootunpack/mkbootimg_args.txt" 2> "$ROOT/bootunpack/unpack.log" || true
cat "$ROOT/bootunpack/unpack.log" | head -30
echo "--- args pra remontar ---"
cat "$ROOT/bootunpack/mkbootimg_args.txt"
echo ""
echo "--- conteudo extraido ---"
ls -l "$ROOT/bootunpack"
echo "BOOTIMG-OK"
