#!/bin/bash
set -e
ROOT=/root/kbuild
OUT=/mnt/c/MotoG34Root/release
AK=$ROOT/AnyKernel3
IMG=$ROOT/out/arch/arm64/boot/Image

mkdir -p "$OUT"

if [ ! -d "$AK" ]; then
  echo "=== baixando AnyKernel3 ==="
  git clone -q --depth 1 https://github.com/osm0sis/AnyKernel3.git "$AK"
  rm -rf "$AK/.git"
fi

echo "=== configurando o anykernel.sh pro fogos ==="
cat > "$AK/anykernel.sh" <<'EOF'
### AnyKernel3 Ramdisk Mod Script
## osm0sis @ xda-developers

### AnyKernel setup
properties() { '
kernel.string=SukiSU Ultra + SUSFS para moto g34 5G (fogos) - stock Android 15
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
device.name1=fogos
device.name2=fogos_gn
device.name3=moto g34 5G
device.name4=
device.name5=
supported.versions=15
supported.patchlevels=
supported.vendorpatchlevels=
'; } # end properties

### AnyKernel install
boot_attributes() {
set_perm_recursive 0 0 755 644 $RAMDISK/*;
set_perm_recursive 0 0 750 750 $RAMDISK/init* $RAMDISK/sbin;
} # end attributes

BLOCK=boot;
IS_SLOT_DEVICE=auto;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

dump_boot;
write_boot;
## end boot install
EOF

cp "$IMG" "$AK/Image"
rm -f "$AK/zImage" "$AK/Image.gz" "$AK/Image.gz-dtb" "$AK/README.md" 2>/dev/null || true

VER=$(cat "$ROOT/out/include/config/kernel.release")
ZIP="$OUT/SukiSU-SUSFS_fogos_${VER}.zip"
rm -f "$ZIP"
cd "$AK"
zip -r9 "$ZIP" . -x '.git*' >/dev/null
echo "=== gerado ==="
ls -lh "$ZIP"

cp "$IMG" "$OUT/Image"
cp /mnt/c/MotoG34Root/out/boot_sukisu.img "$OUT/boot.img" 2>/dev/null || true

cd "$OUT"
sha256sum *.zip Image boot.img 2>/dev/null > SHA256SUMS.txt || sha256sum *.zip Image > SHA256SUMS.txt
cat SHA256SUMS.txt
