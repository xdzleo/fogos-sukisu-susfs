#!/usr/bin/env python3
"""Aplica os hooks manuais do KernelSU/SukiSU na arvore do kernel (nao-GKI).
Idempotente: se ja aplicado, nao duplica. Falha alto se algum ancora sumir."""
import sys, io

K = "/root/kbuild/kernel"

MARK = "/* KSU_MANUAL_HOOK */"

PATCHES = [
    # (arquivo, ancora_da_funcao, bloco_extern, ancora_interna, bloco_hook)
    (
        "fs/exec.c",
        "static int __do_execve_file(int fd, struct filename *filename,",
        """#ifdef CONFIG_KSU
%s
extern bool ksu_execveat_hook __read_mostly;
extern int ksu_handle_execveat(int *fd, struct filename **filename_ptr, void *argv,
                               void *envp, int *flags);
extern int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr,
                                        void *argv, void *envp, int *flags);
#endif

""" % MARK,
        "\tif (IS_ERR(filename))\n\t\treturn PTR_ERR(filename);\n",
        """
#ifdef CONFIG_KSU
\tif (unlikely(ksu_execveat_hook))
\t\tksu_handle_execveat(&fd, &filename, &argv, &envp, &flags);
\telse
\t\tksu_handle_execveat_sucompat(&fd, &filename, &argv, &envp, &flags);
#endif
""",
    ),
    (
        "fs/open.c",
        "long do_faccessat(int dfd, const char __user *filename, int mode)",
        """#ifdef CONFIG_KSU
%s
extern int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,
                                int *flags);
#endif

""" % MARK,
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW;\n",
        """
#ifdef CONFIG_KSU
\tksu_handle_faccessat(&dfd, &filename, &mode, NULL);
#endif
""",
    ),
    (
        "fs/read_write.c",
        "ssize_t vfs_read(struct file *file, char __user *buf, size_t count, loff_t *pos)",
        """#ifdef CONFIG_KSU
%s
extern bool ksu_vfs_read_hook __read_mostly;
extern int ksu_handle_vfs_read(struct file **file_ptr, char __user **buf_ptr,
                               size_t *count_ptr, loff_t **pos);
#endif

""" % MARK,
        "\tssize_t ret;\n",
        """
#ifdef CONFIG_KSU
\tif (unlikely(ksu_vfs_read_hook))
\t\tksu_handle_vfs_read(&file, &buf, &count, &pos);
#endif
""",
    ),
    (
        "fs/stat.c",
        "int vfs_statx(int dfd, const char __user *filename, int flags,",
        """#ifdef CONFIG_KSU
%s
extern int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
#endif

""" % MARK,
        "\tunsigned int lookup_flags = LOOKUP_FOLLOW | LOOKUP_AUTOMOUNT;\n",
        """
#ifdef CONFIG_KSU
\tksu_handle_stat(&dfd, &filename, &flags);
#endif
""",
    ),
    (
        "drivers/input/input.c",
        "static void input_handle_event(struct input_dev *dev,",
        """#ifdef CONFIG_KSU
%s
extern bool ksu_input_hook __read_mostly;
extern int ksu_handle_input_handle_event(unsigned int *type, unsigned int *code,
                                         int *value);
#endif

""" % MARK,
        "\tint disposition = input_get_disposition(dev, type, code, &value);\n",
        """
#ifdef CONFIG_KSU
\tif (unlikely(ksu_input_hook))
\t\tksu_handle_input_handle_event(&type, &code, &value);
#endif
""",
    ),
]

rc = 0
for rel, fn_anchor, extern_blk, in_anchor, hook_blk in PATCHES:
    path = "%s/%s" % (K, rel)
    with io.open(path, "r", encoding="utf-8", errors="surrogateescape") as f:
        src = f.read()

    if MARK in src and hook_blk.strip() in src:
        print("[=] %-24s ja aplicado" % rel)
        continue

    i = src.find(fn_anchor)
    if i < 0:
        print("[!] %-24s ANCORA DA FUNCAO NAO ENCONTRADA: %r" % (rel, fn_anchor[:50]))
        rc = 1
        continue

    # hook interno: procurar a ancora DEPOIS do inicio da funcao
    j = src.find(in_anchor, i)
    if j < 0:
        print("[!] %-24s ANCORA INTERNA NAO ENCONTRADA: %r" % (rel, in_anchor.strip()[:50]))
        rc = 1
        continue

    j_end = j + len(in_anchor)
    # insere hook primeiro (offsets depois de i nao mudam ao inserir antes de i)
    src = src[:j_end] + hook_blk + src[j_end:]
    src = src[:i] + extern_blk + src[i:]

    with io.open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(src)
    print("[+] %-24s hook aplicado" % rel)

print("HOOKS-RC=%d" % rc)
sys.exit(rc)
