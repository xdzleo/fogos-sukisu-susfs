#!/bin/bash
set -e
cd /mnt/c/MotoG34Root/scripts

echo "########## 1. restaurar + aplicar patch susfs ##########"
bash ./28-clean-reapply.sh | tail -6

echo ""
echo "########## 2. rejeitos ##########"
python3 ./27-fix-rej2.py

echo ""
echo "########## 3. hooks manuais ##########"
python3 ./05-hooks.py
python3 ./19-reboot-hook.py

echo ""
echo "########## 4. fixes do SukiSU ##########"
python3 ./05b-sukisu-fix.py
python3 ./24-susfs-lsm-shim.py

echo ""
echo "########## 5. camada de compat ##########"
python3 ./29-susfs-compat.py
python3 ./31-last-two.py
python3 ./32-extra-works.py

echo ""
echo "########## 6. port do SUS_MOUNT ##########"
python3 ./30-port-susmount.py
python3 ./30b-port-clonemnt.py

echo ""
echo "SUSFS-FULL-DONE"
