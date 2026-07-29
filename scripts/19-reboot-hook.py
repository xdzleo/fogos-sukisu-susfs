#!/usr/bin/env python3
"""Sexto hook manual: kernel/reboot.c

O SukiSU 'builtin' entrega o descritor do driver (a via que NeoZygisk/ReZygisk/
Zygisk Next usam pra detectar o root) por dentro do syscall reboot, com os
magics KSU_INSTALL_MAGIC1/2. No branch 'main' isso e feito por kprobe; no
'builtin' e hook manual - e a doc do KernelSU so lista os 5 hooks de fs/.

Sem isto: o app gerenciador funciona (pega o fd pelo hook LSM de setuid) mas
nenhum provedor de Zygisk detecta o root, entao nada e injetado.

O hook entra como PRIMEIRA instrucao: magic1 do KSU (0xDEADBEEF) nao passa pela
validacao LINUX_REBOOT_MAGIC1 do kernel. Depois de enfileirar o task_work o
syscall segue o fluxo normal e devolve -EINVAL, exatamente como no caminho por
kprobe do branch main.
"""
import io, sys

F = "/root/kbuild/kernel/kernel/reboot.c"
MARK = "/* KSU_MANUAL_HOOK: reboot */"

EXTERN = """#ifdef CONFIG_KSU
%s
extern int ksu_handle_sys_reboot(int magic1, int magic2, unsigned int cmd,
                                 void __user **arg);
#endif

""" % MARK

FN_ANCHOR = "SYSCALL_DEFINE4(reboot, int, magic1, int, magic2, unsigned int, cmd,"
IN_ANCHOR = "\tint ret = 0;\n"
HOOK = """
#ifdef CONFIG_KSU
\tksu_handle_sys_reboot(magic1, magic2, cmd, &arg);
#endif
"""

with io.open(F, "r", encoding="utf-8", errors="surrogateescape") as f:
    src = f.read()

if MARK in src:
    print("[=] ja aplicado")
    sys.exit(0)

i = src.find(FN_ANCHOR)
if i < 0:
    print("[!] nao achei SYSCALL_DEFINE4(reboot,...)")
    sys.exit(1)

j = src.find(IN_ANCHOR, i)
if j < 0:
    print("[!] nao achei a ancora interna 'int ret = 0;'")
    sys.exit(1)

j_end = j + len(IN_ANCHOR)
src = src[:j_end] + HOOK + src[j_end:]
src = src[:i] + EXTERN + src[i:]

with io.open(F, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
    f.write(src)

print("[+] hook do reboot aplicado em kernel/reboot.c")
