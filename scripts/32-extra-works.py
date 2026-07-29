#!/usr/bin/env python3
"""susfs_extra_works: work_struct que o lsm_hook do SukiSU agenda
(ksu_handle_extra_susfs_work) e que so existe no susfs da linha GKI. No 1.5.9
nao ha trabalho diferido - definimos um work vazio, entao agendar vira no-op."""
import io

C = "/root/kbuild/kernel/fs/susfs_compat.c"
s = io.open(C, encoding="utf-8").read()

if "susfs_extra_works" in s:
    print("[=] ja definido")
else:
    s = s.replace("#include <linux/susfs.h>",
                  "#include <linux/susfs.h>\n#include <linux/workqueue.h>", 1)
    s += """
/*
 * O lsm_hook do SukiSU agenda susfs_extra_works apos o umount. Na linha GKI
 * esse work faz limpeza adicional; no 1.5.9 nao existe nada a diferir, entao
 * o handler e vazio de proposito.
 */
static void susfs_extra_works_fn(struct work_struct *work)
{
}

DECLARE_WORK(susfs_extra_works, susfs_extra_works_fn);
"""
    io.open(C, "w", encoding="utf-8", newline="").write(s)
    print("[+] susfs_extra_works definido (work vazio)")
