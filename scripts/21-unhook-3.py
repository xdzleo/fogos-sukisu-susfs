#!/usr/bin/env python3
"""Remove MEUS hooks manuais de fs/exec.c, fs/open.c e fs/stat.c.

O patch do susfs4ksu insere hooks equivalentes nesses mesmos 3 arquivos.
Manter os dois = chamada dupla + patch nao aplica (contexto deslocado).

Os hooks de fs/read_write.c, drivers/input/input.c e kernel/reboot.c FICAM:
o patch do susfs nao mexe neles.
"""
import io, sys

K = "/root/kbuild/kernel"

# blocos exatamente como 05-hooks.py inseriu
BLOCKS = {
    "fs/exec.c": [
        """#ifdef CONFIG_KSU
/* KSU_MANUAL_HOOK */
extern bool ksu_execveat_hook __read_mostly;
extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr, void *argv,
                               void *envp, int *flags);
extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr,
                                        void *argv, void *envp, int *flags);
#endif

""",
        """
#ifdef CONFIG_KSU
\tif (unlikely(ksu_execveat_hook))
\t\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);
\telse
\t\tksu_handle_execveat_sucompat(&fd, &filename, &argv, &envp, &flags);
#endif
""",
    ],
    "fs/open.c": [
        """#ifdef CONFIG_KSU
/* KSU_MANUAL_HOOK */
extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,
                                int *flags);
#endif

""",
        """
#ifdef CONFIG_KSU
\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);
#endif
""",
    ],
    "fs/stat.c": [
        """#ifdef CONFIG_KSU
/* KSU_MANUAL_HOOK */
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
#endif

""",
        """
#ifdef CONFIG_KSU
\tksu_handle_stat(&dfd, &filename, &flags);
#endif
""",
    ],
}

rc = 0
for rel, blocks in BLOCKS.items():
    path = "%s/%s" % (K, rel)
    with io.open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        src = f.read()
    orig = src
    for b in blocks:
        if b in src:
            src = src.replace(b, "", 1)
        else:
            print("[!] %-16s bloco nao encontrado (ja removido?)" % rel)
    if src != orig:
        with io.open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
            f.write(src)
        print("[+] %-16s hooks removidos" % rel)
    else:
        print("[=] %-16s sem mudanca" % rel)

    if "KSU_MANUAL_HOOK" in src:
        print("[!] %-16s AINDA tem marcador KSU_MANUAL_HOOK" % rel)
        rc = 1

print("UNHOOK-RC=%d" % rc)
sys.exit(rc)
