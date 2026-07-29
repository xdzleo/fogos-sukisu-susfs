#!/bin/bash
set -e
ROOT=/root/kbuild
export PATH="$ROOT/clang/bin:$PATH"
MA="ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip HOSTCC=clang"
cd "$ROOT/kernel"

gen () {
  rm -f "$ROOT/out/fs/stat.o" "$ROOT/out/fs/stat.symtypes"
  make -s O="$ROOT/out" $MA KBUILD_SYMTYPES=1 fs/stat.o >/dev/null 2>&1 || true
  cp "$ROOT/out/fs/stat.symtypes" "$1"
}

echo "=== symtypes COM susfs ==="
gen /tmp/with.symtypes
grep -c . /tmp/with.symtypes

echo "=== desligando CONFIG_KSU_SUSFS ==="
./scripts/config --file "$ROOT/out/.config" -d KSU_SUSFS
make -s O="$ROOT/out" $MA olddefconfig >/dev/null 2>&1
grep -E "^CONFIG_KSU_SUSFS" "$ROOT/out/.config" || echo "  (susfs off)"

echo "=== symtypes SEM susfs ==="
gen /tmp/without.symtypes
grep -c . /tmp/without.symtypes

echo ""
echo "=== DIFF (so o que muda) ==="
diff /tmp/without.symtypes /tmp/with.symtypes | head -40 || true

echo ""
echo "=== religando susfs ==="
./scripts/config --file "$ROOT/out/.config" -e KSU_SUSFS
./scripts/config --file "$ROOT/out/.config" -d KSU_SUSFS_SUS_PATH
./scripts/config --file "$ROOT/out/.config" -d KSU_SUSFS_SUS_MAP
make -s O="$ROOT/out" $MA olddefconfig >/dev/null 2>&1
grep -E "^CONFIG_KSU_SUSFS=" "$ROOT/out/.config"
