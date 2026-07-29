#!/usr/bin/env python3
"""Rejeitos do patch susfs do SukiSU (v1.5.9) na arvore da Motorola.

readdir.c: TODOS os hunks rejeitados sao #ifdef CONFIG_KSU_SUSFS_SUS_PATH e
foram escritos contra um 5.4 mais antigo (access_ok de 3 args, campo
'previous'). Com SUS_PATH desligado eles nao compilam, entao nao ha o que
portar - e evitamos editar getdents/filldir a mao.

namei.c e namespace.c: so includes e externs.
"""
import io, os, sys

K = "/root/kbuild/kernel"
rc = 0


def edit(rel, marker, old, new, label):
    global rc
    p = os.path.join(K, rel)
    s = io.open(p, encoding="utf-8", errors="surrogateescape").read()
    if marker in s:
        print("[=] %-26s ja aplicado" % label)
        return
    if old not in s:
        print("[!] %-26s ANCORA NAO ENCONTRADA" % label)
        rc = 1
        return
    io.open(p, "w", encoding="utf-8", errors="surrogateescape", newline="").write(
        s.replace(old, new, 1))
    print("[+] %-26s aplicado" % label)


# ---- fs/namei.c ----
edit(
    "fs/namei.c",
    "susfs_def.h",
    '#include "internal.h"\n',
    "#if defined(CONFIG_KSU_SUSFS_SUS_PATH) || defined(CONFIG_KSU_SUSFS_OPEN_REDIRECT)\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n"
    '\n#include "internal.h"\n',
    "namei.c include",
)

edit(
    "fs/namei.c",
    "susfs_is_inode_sus_path",
    "#define CREATE_TRACE_POINTS\n",
    "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "extern bool susfs_is_sus_android_data_d_name_found(const char *d_name);\n"
    "extern bool susfs_is_sus_sdcard_d_name_found(const char *d_name);\n"
    "extern bool susfs_is_inode_sus_path(struct inode *inode);\n"
    "extern bool susfs_is_base_dentry_android_data_dir(struct dentry* base);\n"
    "extern bool susfs_is_base_dentry_sdcard_dir(struct dentry* base);\n"
    "extern const struct qstr susfs_fake_qstr_name;\n"
    "#endif\n"
    "\n#define CREATE_TRACE_POINTS\n",
    "namei.c externs",
)

# ---- fs/namespace.c ----
edit(
    "fs/namespace.c",
    "susfs_def.h",
    "#include <linux/sched/task.h>\n",
    "#include <linux/sched/task.h>\n"
    "#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_TRY_UMOUNT)\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "namespace.c include",
)

edit(
    "fs/namespace.c",
    "extern bool susfs_is_current_ksu_domain",
    "/* Maximum number of mounts in a mount namespace */\n",
    "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
    "extern bool susfs_is_current_ksu_domain(void);\n"
    "extern bool susfs_is_current_zygote_domain(void);\n"
    "\n"
    "static DEFINE_IDA(susfs_mnt_id_ida);\n"
    "static DEFINE_IDA(susfs_mnt_group_ida);\n"
    "\n"
    "#define CL_COPY_MNT_NS BIT(25) /* used by copy_mnt_ns() */\n"
    "#endif\n"
    "\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_KSU_DEFAULT_MOUNT\n"
    "extern void susfs_auto_add_sus_ksu_default_mount(const char __user *to_pathname);\n"
    "bool susfs_is_auto_add_sus_ksu_default_mount_enabled = true;\n"
    "#endif\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_SUS_BIND_MOUNT\n"
    "extern int susfs_auto_add_sus_bind_mount(const char *pathname, struct path *path_target);\n"
    "bool susfs_is_auto_add_sus_bind_mount_enabled = true;\n"
    "#endif\n"
    "#ifdef CONFIG_KSU_SUSFS_AUTO_ADD_TRY_UMOUNT_FOR_BIND_MOUNT\n"
    "extern void susfs_auto_add_try_umount_for_bind_mount(struct path *path);\n"
    "bool susfs_is_auto_add_try_umount_for_bind_mount_enabled = true;\n"
    "#endif\n"
    "\n"
    "/* Maximum number of mounts in a mount namespace */\n",
    "namespace.c externs",
)

for f in ("fs/namei.c.rej", "fs/namespace.c.rej", "fs/readdir.c.rej"):
    p = os.path.join(K, f)
    if os.path.exists(p):
        os.remove(p)
print("rejeitos removidos")
print("FIXREJ3-RC=%d" % rc)
sys.exit(rc)
