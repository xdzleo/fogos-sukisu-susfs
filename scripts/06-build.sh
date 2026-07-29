#!/bin/bash
set -e
ROOT=/root/kbuild
K=$ROOT/kernel
OUT=$ROOT/out
CLANG=$ROOT/clang/bin
LOGDIR=/mnt/c/MotoG34Root/logs
mkdir -p "$LOGDIR"

# vermagic EXATO do kernel de fabrica do aparelho
UTS="-moto-17304-ga0de13f1d3b1"

export PATH="$CLANG:$PATH"
export ARCH=arm64
export SUBARCH=arm64
export KBUILD_BUILD_USER=nobody
export KBUILD_BUILD_HOST=android-build

MAKEARGS="ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip HOSTCC=clang"

# fixa a versao do driver SukiSU na mesma do APK do gerenciador (senao ele
# calcula pelo numero de commits do GitHub e nunca bate com o release)
if [ -n "$KSU_VERSION" ]; then
  MAKEARGS="$MAKEARGS KSU_VERSION=$KSU_VERSION"
fi

mkdir -p "$OUT"
cd "$K"
: > "$K/.scmversion"

if [ "$1" != "skipcfg" ]; then
  echo "=== montando .config a partir do /proc/config.gz do aparelho ==="
  cp /mnt/c/MotoG34Root/device/config-stock "$OUT/.config"

  sed -i 's|^CONFIG_LOCALVERSION=.*|CONFIG_LOCALVERSION="'"$UTS"'"|' "$OUT/.config"
  sed -i 's|^CONFIG_LOCALVERSION_AUTO=y|# CONFIG_LOCALVERSION_AUTO is not set|' "$OUT/.config"

  # debug info: nao entra no vermagic nem nos CRCs, mas domina o uso de RAM do clang
  sed -i 's|^CONFIG_DEBUG_INFO=y|# CONFIG_DEBUG_INFO is not set|' "$OUT/.config"

  {
    echo 'CONFIG_KSU=y'
    echo 'CONFIG_KSU_FEATURE_ADBROOT=y'
    echo 'CONFIG_KSU_SUSFS=y'
    echo '# CONFIG_KSU_SUSFS_SUS_PATH is not set'
    echo '# CONFIG_KSU_SUSFS_SUS_MAP is not set'
    echo '# CONFIG_KPM is not set'
    echo '# CONFIG_KSU_DEBUG is not set'
    echo 'CONFIG_KSU_MANUAL_SU=y'
    echo '# CONFIG_KSU_DISABLE_MANAGER is not set'
    echo '# CONFIG_KSU_DISABLE_POLICY is not set'
  } >> "$OUT/.config"

  echo "=== olddefconfig ==="
  make -s O="$OUT" $MAKEARGS olddefconfig

  echo "--- confere ---"
  grep -E '^CONFIG_(KSU|LOCALVERSION|MODVERSIONS|DEBUG_INFO)' "$OUT/.config" || true
  grep -E 'LOCALVERSION_AUTO|DEBUG_INFO is not set' "$OUT/.config" || true
  cat "$OUT/include/config/kernel.release" 2>/dev/null || true

  echo "--- display/video/audio/camera (tem que bater com o stock) ---"
  for s in CONFIG_DRM_MSM CONFIG_DRM_MSM_SDE CONFIG_MSM_VIDC_V4L2 CONFIG_MSM_VIDC_IRIS2 \
           CONFIG_SND_SOC_MSM_QDSP6V2_INTF CONFIG_SPECTRA_CAMERA CONFIG_QCOM_KGSL; do
    printf '%-34s stock=%-8s novo=%s\n' "$s" \
      "$(grep -E "^$s=" /mnt/c/MotoG34Root/device/config-stock | cut -d= -f2)" \
      "$(grep -E "^$s=" "$OUT/.config" | cut -d= -f2)"
  done
fi

if [ "$1" = "cfgonly" ]; then echo "CFG-ONLY-OK"; exit 0; fi

J=${J:-4}
echo "=== compilando Image com -j$J (log completo em $LOGDIR/build.log) ==="
set +e
make -j"$J" O="$OUT" $MAKEARGS Image > "$LOGDIR/build.log" 2>&1
RC=$?
set -e

echo "--- ultimas 25 linhas ---"
tail -25 "$LOGDIR/build.log"
echo "--- erros ---"
grep -nE "error:|Cannot allocate|\*\*\*" "$LOGDIR/build.log" | head -15 || true

if [ $RC -ne 0 ]; then
  echo "BUILD-FALHOU rc=$RC"
  exit $RC
fi

echo "=== resultado ==="
ls -l "$OUT/arch/arm64/boot/Image"
ls -l "$OUT/Module.symvers" 2>/dev/null || echo "(sem Module.symvers)"
echo "BUILD-OK"
