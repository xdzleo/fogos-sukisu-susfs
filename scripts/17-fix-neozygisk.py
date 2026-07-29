#!/usr/bin/env python3
"""Repack do NeoZygisk com um shim no customize.sh.

O ksud do SukiSU devolve KSU_KERNEL_VER_CODE=0 (o app le certo, o ksud nao),
e o customize.sh aborta porque 0 < 10940. O shim so entra em acao quando a
leitura vem zerada/vazia; se vier um numero de verdade, a checagem original
continua valendo.
"""
import zipfile, shutil, sys, hashlib

SRC = "/mnt/c/MotoG34Root/modules/NeoZygisk-v2.3-275-release.zip"
DST = "/mnt/c/MotoG34Root/modules/NeoZygisk-v2.3-275-release-fix.zip"
REAL_VER = "40796"

SHIM = (
    "# --- shim: ksud do SukiSU devolve 0 nesta leitura; app reporta %s ---\n"
    "if [ \"$KSU\" ] && { [ -z \"$KSU_KERNEL_VER_CODE\" ] || [ \"$KSU_KERNEL_VER_CODE\" -eq 0 ]; }; then\n"
    "  KSU_KERNEL_VER_CODE=%s\n"
    "fi\n"
) % (REAL_VER, REAL_VER)

with zipfile.ZipFile(SRC) as zin:
    names = zin.namelist()
    if "customize.sh" not in names:
        print("ERRO: sem customize.sh")
        sys.exit(2)
    data = {n: zin.read(n) for n in names}
    infos = {i.filename: i for i in zin.infolist()}

cust = data["customize.sh"].decode("utf-8", "surrogateescape")
if "shim: ksud do SukiSU" in cust:
    print("[=] ja tem shim")
else:
    lines = cust.split("\n")
    # insere depois do bloco de variaveis MIN_/MAX_, antes do primeiro if
    idx = 0
    for i, l in enumerate(lines):
        if l.startswith("MIN_MAGISK_VERSION"):
            idx = i + 1
            break
    if idx == 0:
        print("ERRO: nao achei onde inserir")
        sys.exit(2)
    lines.insert(idx, "\n" + SHIM)
    cust = "\n".join(lines)
    data["customize.sh"] = cust.encode("utf-8", "surrogateescape")
    print("[+] shim inserido na linha %d" % idx)

    # o proprio zip verifica customize.sh contra customize.sh.sha256
    if "customize.sh.sha256" in data:
        novo = hashlib.sha256(data["customize.sh"]).hexdigest()
        antigo = data["customize.sh.sha256"].decode().strip()
        data["customize.sh.sha256"] = (novo + "\n").encode()
        print("[+] sha256 atualizado: %s -> %s" % (antigo[:16], novo[:16]))

with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zout:
    for n in names:
        zi = zipfile.ZipInfo(n, date_time=infos[n].date_time)
        zi.compress_type = infos[n].compress_type
        zi.external_attr = infos[n].external_attr
        zout.writestr(zi, data[n])

print("gerado: %s" % DST)
print("entradas: %d (original %d)" % (len(names), len(names)))
