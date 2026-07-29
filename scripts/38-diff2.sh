#!/bin/bash
set -e
ROOT=/root/kbuild
export PATH="$ROOT/clang/bin:$PATH"
MA="ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip HOSTCC=clang"
cd "$ROOT/kernel"
ALL="KSU_SUSFS KSU_SUSFS_SUS_PATH KSU_SUSFS_SUS_MOUNT KSU_SUSFS_SUS_KSTAT KSU_SUSFS_SPOOF_UNAME KSU_SUSFS_ENABLE_LOG KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG KSU_SUSFS_OPEN_REDIRECT KSU_SUSFS_SUS_MAP"

gen () {
  rm -f "$ROOT/out/fs/stat.o" "$ROOT/out/fs/stat.symtypes"
  make -s O="$ROOT/out" $MA KBUILD_SYMTYPES=1 fs/stat.o >/dev/null 2>&1 || true
  cp "$ROOT/out/fs/stat.symtypes" "$1" 2>/dev/null || echo "(sem symtypes)"
}

echo "=== TUDO desligado ==="
for c in $ALL; do ./scripts/config --file "$ROOT/out/.config" -d $c; done
grep -cE "^CONFIG_KSU_SUSFS.*=y" "$ROOT/out/.config" || echo "  0 ligados"
gen /tmp/off.symtypes

echo "=== TUDO ligado (menos SUS_PATH e SUS_MAP) ==="
./scripts/config --file "$ROOT/out/.config" -e KSU_SUSFS
make -s O="$ROOT/out" $MA olddefconfig >/dev/null 2>&1
./scripts/config --file "$ROOT/out/.config" -d KSU_SUSFS_SUS_PATH
./scripts/config --file "$ROOT/out/.config" -d KSU_SUSFS_SUS_MAP
grep -cE "^CONFIG_KSU_SUSFS.*=y" "$ROOT/out/.config"
gen /tmp/on.symtypes

echo ""
echo "=== DIFF dos tipos ==="
diff /tmp/off.symtypes /tmp/on.symtypes > /tmp/d.txt 2>&1 || true
if [ -s /tmp/d.txt ]; then
  wc -l < /tmp/d.txt | sed 's/^/linhas de diff: /'
  head -20 /tmp/d.txt
else
  echo "  IDENTICOS"
fi

echo ""
echo "=== generic_fillattr em cada um ==="
grep -m1 "^generic_fillattr " /tmp/off.symtypes | md5sum
grep -m1 "^generic_fillattr " /tmp/on.symtypes  | md5sum
