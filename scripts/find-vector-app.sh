#!/system/bin/sh
echo "=== pacote instalado agora (por data) ==="
for p in $(pm list packages -3 | sed 's/package://'); do
  t=$(dumpsys package "$p" 2>/dev/null | grep -m1 firstInstallTime | sed 's/.*=//')
  echo "$t  $p"
done | sort -r | head -8

echo ""
echo "=== o apk declara qual pacote? ==="
pm dump /data/adb/modules/zygisk_vector/manager.apk 2>/dev/null | grep -m2 -i "package" || true
