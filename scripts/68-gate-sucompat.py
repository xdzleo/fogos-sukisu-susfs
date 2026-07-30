#!/usr/bin/env python3
"""Fecha o furo do sucompat: /system/bin/su visivel para QUALQUER app.

No caminho de hook manual do SukiSU builtin, ksu_handle_execveat_sucompat()
checa a allowlist antes de agir:

    if (!(__ksu_is_allow_uid_for_current(current_uid().val)))
        return 0;

mas ksu_handle_faccessat() e ksu_handle_stat() NAO checam nada - redirecionam
su->sh para todo mundo. Como /system/bin/sh existe, qualquer app que faca
access("/system/bin/su") ou stat() recebe sucesso. E o teste de root mais
basico que existe, e e o que o Banco Inter usa ("sistema nao homologado").

O proprio SukiSU faz o certo no outro caminho (__is_su_allowed, linha ~239),
que checa ksu_su_compat_enabled + seccomp + allowlist. Aqui replicamos so a
checagem de allowlist nos dois handlers do caminho manual.

Efeito: app autorizado continua achando o su normalmente; app comum passa a
receber ENOENT, como num aparelho sem root.
"""
import io, sys

P = "/root/kbuild/kernel/KernelSU/kernel/feature/sucompat.c"
MARK = "SUCOMPAT_ALLOWLIST_GATE"

s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if MARK in s:
    print("[=] ja aplicado")
    sys.exit(0)

GATE = (
    "    /* " + MARK + ": so revela o su para quem tem permissao.\n"
    "     * Sem isto qualquer app detecta root com um access()/stat() em\n"
    "     * /system/bin/su - o execve ja fazia essa checagem, estes nao. */\n"
    "    if (!__ksu_is_allow_uid_for_current(current_uid().val))\n"
    "        return 0;\n"
    "\n"
)

# --- faccessat ---
OLD_FA = (
    "int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,\n"
    "             int *__unused_flags)\n"
    "{\n"
    "    char path[sizeof(su_path) + 1] = {0};\n"
)
NEW_FA = (
    "int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,\n"
    "             int *__unused_flags)\n"
    "{\n"
    "    char path[sizeof(su_path) + 1] = {0};\n"
    "\n"
    + GATE
)

# --- stat (variante <6.1, que e a nossa) ---
OLD_ST = (
    "int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags)\n"
    "{\n"
    "    if (unlikely(!filename_user))\n"
    "        return 0;\n"
    "\n"
    "    char path[sizeof(su_path) + 1] = {0};\n"
)
NEW_ST = (
    "int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags)\n"
    "{\n"
    "    if (unlikely(!filename_user))\n"
    "        return 0;\n"
    "\n"
    + GATE +
    "    char path[sizeof(su_path) + 1] = {0};\n"
)

# --- stat (variante >=6.1, nao compila aqui mas fica coerente) ---
OLD_ST61 = (
    "int ksu_handle_stat(int *dfd, struct filename **filename, int *flags) {\n"
    "    if (unlikely(IS_ERR(*filename) || (*filename)->name == NULL))\n"
    "        return 0;\n"
)
NEW_ST61 = (
    "int ksu_handle_stat(int *dfd, struct filename **filename, int *flags) {\n"
    "    if (unlikely(IS_ERR(*filename) || (*filename)->name == NULL))\n"
    "        return 0;\n"
    "\n"
    + GATE
)

rc = 0
for name, old, new in (("faccessat", OLD_FA, NEW_FA),
                       ("stat <6.1", OLD_ST, NEW_ST),
                       ("stat >=6.1", OLD_ST61, NEW_ST61)):
    if old in s:
        s = s.replace(old, new, 1)
        print("[+] %-12s protegido pela allowlist" % name)
    else:
        print("[!] %-12s ancora nao encontrada" % name)
        rc = 1

io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)

t = io.open(P, encoding="utf-8", errors="surrogateescape").read()
print("")
print("gates inseridos:", t.count(MARK))
sys.exit(rc)
