#!/usr/bin/env python3
"""Ultimos 2 erros.

1) sulog/event.c (caminho SUSFS) chama strncpy_from_user_nofault() sem o guard
   KSU_HAS_STRNCPY_FROM_USER_NOFAULT que o proprio Makefile do SukiSU define.
   No 5.4 a funcao se chama strncpy_from_unsafe_user() - mesma assinatura,
   renomeada no 5.8. Alias em kernel_includes.h (primeiro include do unity build).

2) dispatch.c chama susfs_get_enabled_features(arg) com 1 argumento; no 1.5.9
   e (buf, bufsize). Como nao da pra saber o tamanho do buffer do userspace,
   escrever nele seria estourar memoria alheia por um dado meramente
   informativo -> shim que devolve -EINVAL.
"""
import io, os, sys

K = "/root/kbuild/kernel"
rc = 0

# ---- 1 ----
P = os.path.join(K, "KernelSU/kernel/kernel_includes.h")
s = io.open(P, encoding="utf-8", errors="surrogateescape").read()
if "strncpy_from_unsafe_user" in s:
    print("[=] alias ja presente")
else:
    add = """
/* 5.4: strncpy_from_user_nofault() ainda se chama strncpy_from_unsafe_user()
 * (renomeada em 5.8). Mesma assinatura. O caminho SUSFS do sulog usa o nome
 * novo sem checar o guard do Makefile. */
#ifndef KSU_HAS_STRNCPY_FROM_USER_NOFAULT
#define strncpy_from_user_nofault strncpy_from_unsafe_user
#endif
"""
    i = s.rstrip().rfind("#endif")
    if i < 0:
        s = s + add
    else:
        s = s[:i] + add + "\n" + s[i:]
    io.open(P, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] alias strncpy_from_user_nofault -> strncpy_from_unsafe_user")

# ---- 2 ----
C = os.path.join(K, "fs/susfs_compat.c")
s = io.open(C, encoding="utf-8").read()
if "susfs_show_enabled_features" in s:
    print("[=] shim de enabled_features ja existe")
else:
    s += """
/*
 * No 1.5.9 e susfs_get_enabled_features(buf, bufsize); o dispatch do SukiSU so
 * passa o ponteiro. Sem o tamanho do buffer do userspace, escrever seria
 * arriscado - e o dado e apenas informativo.
 */
int susfs_show_enabled_features(void __user *arg)
{
	return -EINVAL;
}
"""
    io.open(C, "w", encoding="utf-8", newline="").write(s)
    print("[+] shim susfs_show_enabled_features criado")

H = os.path.join(K, "include/linux/susfs.h")
s = io.open(H, encoding="utf-8", errors="surrogateescape").read()
if "susfs_show_enabled_features" not in s:
    i = s.rstrip().rfind("#endif")
    s = s[:i] + "int susfs_show_enabled_features(void __user *arg);\n" + s[i:]
    io.open(H, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] declaracao adicionada")

D = os.path.join(K, "KernelSU/kernel/supercall/dispatch.c")
s = io.open(D, encoding="utf-8", errors="surrogateescape").read()
if "susfs_get_enabled_features(*arg);" in s:
    s = s.replace("susfs_get_enabled_features(*arg);", "susfs_show_enabled_features(*arg);", 1)
    io.open(D, "w", encoding="utf-8", errors="surrogateescape", newline="").write(s)
    print("[+] dispatch.c usa o shim")
else:
    print("[=] dispatch.c ja ajustado")

print("LAST2-RC=%d" % rc)
sys.exit(rc)
