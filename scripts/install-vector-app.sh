#!/system/bin/sh
APK=/data/adb/modules/zygisk_vector/manager.apk
ls -l "$APK"
echo "--- instalando ---"
pm install -r "$APK" 2>&1 | tail -3
echo "--- pacotes ---"
pm list packages | grep -iE "vector|xposed"
