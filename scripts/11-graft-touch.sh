#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
SRC=$ROOT/pkm

if [ ! -f "$ROOT/pkm-src.tar.gz" ]; then
  echo "=== baixando fonte do pkm774 (REL-4) ==="
  curl -sL --retry 3 -o "$ROOT/pkm-src.tar.gz" \
    "https://codeload.github.com/prabhatkrmishra/kernel_motorola_fogos/tar.gz/refs/tags/REL-4"
fi
ls -lh "$ROOT/pkm-src.tar.gz"

if [ ! -d "$SRC" ]; then
  mkdir -p "$SRC"
  tar -xzf "$ROOT/pkm-src.tar.gz" -C "$SRC" --strip-components=1
fi

echo ""
echo "=== onde touch_set_state e definido ==="
grep -rn "touch_set_state" "$SRC/drivers" --include=*.c --include=*.h | head -10

echo ""
echo "=== conteudo do touchscreen_mmi ==="
ls -l "$SRC/drivers/input/touchscreen/touchscreen_mmi/" 2>/dev/null | head -20

echo ""
echo "=== como esta ligado no Kconfig/Makefile ==="
grep -n "touchscreen_mmi\|TOUCHSCREEN_MMI" "$SRC/drivers/input/touchscreen/Makefile" | head
grep -n "touchscreen_mmi\|TOUCHSCREEN_MMI" "$SRC/drivers/input/touchscreen/Kconfig" | head

echo ""
echo "=== o que ele exporta ==="
grep -rn "EXPORT_SYMBOL" "$SRC/drivers/input/touchscreen/touchscreen_mmi/"*.c 2>/dev/null | head -20

echo ""
echo "=== a assinatura exata ==="
grep -rn -B3 -A6 "^int touch_set_state\|void touch_set_state\|touch_set_state(" "$SRC/drivers/input/touchscreen/touchscreen_mmi/"*.c 2>/dev/null | head -30
echo "GRAFT-INSPECT-OK"
