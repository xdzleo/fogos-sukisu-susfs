#!/bin/bash
set -e
ROOT=/root/kbuild
export PATH="$ROOT/clang/bin:$PATH"
MA="ARCH=arm64 CC=clang CROSS_COMPILE=aarch64-linux-gnu- CLANG_TRIPLE=aarch64-linux-gnu- LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip HOSTCC=clang"

cd "$ROOT/kernel"
rm -f "$ROOT/out/fs/stat.o" "$ROOT/out/fs/stat.symtypes"
make -s O="$ROOT/out" $MA KBUILD_SYMTYPES=1 fs/stat.o >/dev/null 2>&1 || true

F="$ROOT/out/fs/stat.symtypes"
if [ ! -f "$F" ]; then echo "symtypes nao gerado"; exit 1; fi

echo "=== expansao de generic_fillattr ==="
grep -m1 "^generic_fillattr " "$F" | tr ' ' '\n' | head -30

echo ""
echo "=== tipos referenciados que tem cara de susfs ==="
grep -m1 "^generic_fillattr " "$F" | tr ' ' '\n' | grep -inE "susfs|mnt_id|kabi" | head

echo ""
echo "=== definicao de s#kstat no symtypes ==="
grep -m1 "^s#kstat " "$F" | head -c 600
echo ""
echo ""
echo "=== definicao de s#inode (primeiros 400 chars) ==="
grep -m1 "^s#inode " "$F" | head -c 400
