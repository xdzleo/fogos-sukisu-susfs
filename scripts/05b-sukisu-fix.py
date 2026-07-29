#!/usr/bin/env python3
"""Corrige 2 bugs do SukiSU-Ultra (branch builtin) que so aparecem com
CONFIG_KSU_SUSFS=n e kernel < 5.10 - exatamente a nossa combinacao.

1) sulog/event.c: com SUSFS=n, ksu_sulog_capture() recebe struct user_arg_ptr
   POR VALOR, mas user_arg_null_ptr() devolve PONTEIRO.
2) runtime/ksud.c: chama ksu_selinux_hide_handle_*() que so existem em >= 5.10.
"""
import io, sys

K = "/root/kbuild/kernel/KernelSU/kernel"
rc = 0

def patch(path, old, new, label):
    global rc
    with io.open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        src = f.read()
    if new in src:
        print("[=] %s ja aplicado" % label)
        return
    if old not in src:
        print("[!] %s ANCORA NAO ENCONTRADA" % label)
        rc = 1
        return
    src = src.replace(old, new, 1)
    with io.open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(src)
    print("[+] %s corrigido" % label)


# --- 1) user_arg_ptr por valor quando SUSFS=n ---
patch(
    "%s/sulog/event.c" % K,
    "    // This is actually stupid fix\n    #define USER_ARG_NULL user_arg_null_ptr()\n",
    "    // This is actually stupid fix\n"
    "#ifdef CONFIG_KSU_SUSFS\n"
    "    #define USER_ARG_NULL user_arg_null_ptr()\n"
    "#else\n"
    "    /* sem susfs ksu_sulog_capture() recebe a struct por valor */\n"
    "    #define USER_ARG_NULL (*user_arg_null_ptr())\n"
    "#endif\n",
    "sulog/event.c (USER_ARG_NULL)",
)

# --- 2) stubs de selinux_hide para kernel < 5.10 ---
patch(
    "%s/ksu.c" % K,
    '#if LINUX_VERSION_CODE >= KERNEL_VERSION(5, 10, 0)\n#include "feature/selinux_hide.h"\n#endif\n',
    '#if LINUX_VERSION_CODE >= KERNEL_VERSION(5, 10, 0)\n'
    '#include "feature/selinux_hide.h"\n'
    '#else\n'
    '/* selinux_hide so existe em >= 5.10; stubs para o unity build fechar */\n'
    'static inline void ksu_selinux_hide_handle_second_stage(void) {}\n'
    'static inline void ksu_selinux_hide_handle_post_fs_data(void) {}\n'
    '#endif\n',
    "ksu.c (stubs selinux_hide)",
)

print("FIX-RC=%d" % rc)
sys.exit(rc)
