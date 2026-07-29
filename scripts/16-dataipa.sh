#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
TAG=MMI-V1UGS35H.75-14-3-6
TGZ=$ROOT/tp-dataipa.tar.gz
DST=$K/techpack/dataipa

echo "=== configs de IPA no aparelho ==="
grep -E "^CONFIG_IPA|^CONFIG_GSI|^CONFIG_RNDIS_IPA|^CONFIG_ECM_IPA|^CONFIG_RMNET_IPA" /mnt/c/MotoG34Root/device/config-stock || echo "(nenhum CONFIG_IPA no .config - vem de .conf do techpack)"

if [ ! -f "$TGZ" ]; then
  echo "=== baixando dataipa @ $TAG ==="
  curl -sL --retry 3 -o "$TGZ" \
    "https://codeload.github.com/MotorolaMobilityLLC/kernel-msm-techpack-dataipa/tar.gz/refs/tags/$TAG"
fi
ls -lh "$TGZ"

if [ ! -d "$DST" ]; then
  mkdir -p "$DST"
  tar -xzf "$TGZ" -C "$DST" --strip-components=1
fi

echo ""
echo "=== estrutura ==="
ls "$DST"
echo ""
echo "=== tem Makefile de techpack? ==="
head -25 "$DST/Makefile" 2>/dev/null || echo "(sem Makefile na raiz)"
echo ""
echo "=== config/ ==="
ls "$DST/config" 2>/dev/null | head
echo ""
echo "=== gsi_register_device esta ai? ==="
grep -rn "EXPORT_SYMBOL.*gsi_register_device" "$DST" | head -2 || echo "NAO"
grep -rln "ipa3_" "$DST" | head -3
echo "DATAIPA-OK"
