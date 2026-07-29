#!/usr/bin/env python3
"""App do SukiSU mostra "Sem suporte" com CONFIG_KSU_SUSFS=y.

No modo SUSFS o fd do driver e instalado por ksu_handle_setresuid(), cuja
primeira linha exige que o processo case com susfs_zygote_sid - preenchido
so quando o userspace do susfs configura o kernel. Sem isso a funcao retorna
antes do ramo do gerenciador, e o app nunca recebe o fd (o root em si continua
funcionando: zygisk injeta e o PIF roda).

Aqui o shim passa a tratar o gerenciador antes de delegar.
"""
import io, sys

P = "/root/kbuild/kernel/KernelSU/kernel/hook/lsm_hook.c"
MARK = "MANAGER_FD_SHIM"

s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if MARK in s:
    print("[=] ja aplicado")
    sys.exit(0)

OLD = (
    "    if (unlikely(!new || !old))\n"
    "        return 0;\n"
    "\n"
    "    return ksu_handle_setresuid(new->uid.val, new->euid.val, new->suid.val);\n"
    "}"
)

NEW = (
    "    if (unlikely(!new || !old))\n"
    "        return 0;\n"
    "\n"
    "    /* " + MARK + ": o gerenciador precisa do fd independentemente do gate\n"
    "     * de zygote-sid do susfs (susfs_zygote_sid so e preenchido pelo\n"
    "     * userspace do susfs, que pode nunca rodar). Mesmo tratamento da\n"
    "     * variante sem SUSFS. */\n"
    "    if (unlikely(is_uid_manager(new->uid.val))) {\n"
    "        disable_seccomp();\n"
    "        ksu_install_fd();\n"
    "        return 0;\n"
    "    }\n"
    "\n"
    "    return ksu_handle_setresuid(new->uid.val, new->euid.val, new->suid.val);\n"
    "}"
)

if OLD not in s:
    print("[!] ancora nao encontrada")
    sys.exit(1)

s = s.replace(OLD, NEW, 1)
io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
print("[+] aplicado")

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("conferencia:", MARK in t and "is_uid_manager(new->uid.val)" in t)
